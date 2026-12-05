"""Click heatmaps and task funnel from an unmoderated prototype test.

Usage:
    python heatmaps.py --responses demo/responses.json --config demo/config.json --out out/

For every screen in the config it draws:
  * heatmap_*.png    - where people clicked (each person counts equally, see --weighting)
  * clicks_*.png     - every click as a dot: blue = hit a working hotspot, orange = did nothing
  * firstclick_*.png - each person's first click on that screen
plus all_heatmaps.png (every screen on one page) and summary.json (every number, including the task funnel).

The responses file follows the click-test export format: one entry per person, with the screen path and every click
(frame_click_x, frame_click_y, ms_since_start, is_hotspot_click) per screen id. The config names the screens, points
to their images, lists the areas used to put words on clicks, and defines the funnel steps.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image
from scipy import ndimage

# Single-hue heat colours: transparent at zero, darker and more opaque where more people clicked.
HEAT = LinearSegmentedColormap.from_list(
    "heat", [(0.0, (0.92, 0.41, 0.20, 0.0)), (0.25, (0.92, 0.41, 0.20, 0.35)),
             (0.6, (0.85, 0.30, 0.12, 0.65)), (1.0, (0.55, 0.13, 0.03, 0.85))])
BLUE, ORANGE = "#2a78d6", "#eb6834"


# ---------------------------------------------------------------- loading
def load_config(path: Path) -> dict:
    """Screens with absolute image paths; 'order' defaults to the order in the file."""
    cfg = json.loads(path.read_text(encoding="utf-8"))
    for s in cfg["screens"].values():
        s["path"] = (path.parent / s["image"]).resolve()
        s["areas"] = [(name, tuple(box)) for name, box in s.get("areas", [])]
    cfg.setdefault("order", list(cfg["screens"]))
    cfg.setdefault("funnel", [])
    return cfg


def load_clicks(responses: dict) -> list[dict]:
    rows = []
    for rid, resp in responses.items():
        for answer in resp["answers"].values():
            for sid, lst in answer["clicks"].items():
                for c in lst:
                    rows.append({"person": rid, "screen": sid, "x": c["frame_click_x"], "y": c["frame_click_y"],
                                 "t": c["ms_since_start"], "hit": bool(c["is_hotspot_click"])})
    rows.sort(key=lambda r: (r["person"], r["t"]))  # time order inside each person
    return rows


def area_of(areas, x: float, y: float) -> str:
    """The first area that contains the click; this turns dots into words like 'settings menu'."""
    for name, (x0, y0, x1, y1) in areas:
        if x0 <= x <= x1 and y0 <= y <= y1:
            return name
    return "other"


# ---------------------------------------------------------------- statistics
def wilson(k: int, n: int, z: float = 1.96) -> dict:
    """Share k/n with a 95% Wilson confidence interval (works well for small samples)."""
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return {"count": k, "of": n, "share": round(p, 3), "ci95": [round(centre - half, 3), round(centre + half, 3)]}


def funnel(responses: dict, steps: list[dict]) -> dict:
    """Share of people who reached each step. A step is a screen in the person's path; with "after", the screen
    must come after the first visit to that other screen (for example: back in the editor *after* saving)."""
    n = len(responses)
    counts = Counter()
    durations = defaultdict(list)
    paths = Counter()
    for resp in responses.values():
        a = next(iter(resp["answers"].values()))
        path = a["path"].split(",")
        paths[" > ".join(path)] += 1
        durations[a["result"]].append(a["duration"] / 1000)
        counts["tool_reported_completed"] += a["result"] == "completed"
        for st in steps:
            if st.get("after"):
                if st["after"] in path:
                    counts[st["label"]] += st["screen"] in path[path.index(st["after"]) + 1:]
            else:
                counts[st["label"]] += st["screen"] in path
    out = {"steps": [dict(label=st["label"], **wilson(counts[st["label"]], n)) for st in steps],
           "tool_reported_completed": wilson(counts["tool_reported_completed"], n),
           "median_duration_s": {k: round(float(np.median(v)), 1) for k, v in durations.items()},
           "n_people": n, "n_distinct_paths": len(paths),
           "top_paths": [{"people": k, "path": p} for p, k in paths.most_common(8)]}
    return out


# ---------------------------------------------------------------- drawing
def density(clicks: list[dict], shape, sigma: float, per_person: bool) -> np.ndarray:
    h, w = shape
    grid = np.zeros((h, w))
    per = Counter(c["person"] for c in clicks)
    for c in clicks:
        x, y = int(min(max(c["x"], 0), w - 1)), int(min(max(c["y"], 0), h - 1))
        grid[y, x] += 1 / per[c["person"]] if per_person else 1
    d = ndimage.gaussian_filter(grid, sigma)
    return d / d.max() if d.max() > 0 else d


def figure(img, title, w_inches=12):
    h, w = img.shape[:2]
    fig, ax = plt.subplots(figsize=(w_inches, w_inches * h / w + 0.6))
    ax.imshow(img)
    ax.set_title(title, fontsize=11, loc="left")
    ax.axis("off")
    return fig, ax


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def file_stem(sid: str, info: dict) -> str:
    return f"{slug(sid)}_{slug(info['name'])}"


def draw_screen(sid, info, clicks, out: Path, sigma, per_person) -> dict:
    img = np.asarray(Image.open(info["path"]).convert("RGB"))
    h, w = img.shape[:2]
    for c in clicks:  # sanity check: every click must fall inside its screen
        assert -1 <= c["x"] <= w + 1 and -1 <= c["y"] <= h + 1, f"click outside screen {sid}: {c}"
    people = {c["person"] for c in clicks}
    hits = sum(c["hit"] for c in clicks)
    small = w < 600
    wi = 6 if small else 12
    name = file_stem(sid, info)
    header = f"{info['name']}: {len(clicks)} clicks by {len(people)} people"
    if clicks:
        header += f", {hits / len(clicks):.0%} hit a working hotspot"

    # 1. heatmap
    fig, ax = figure(img, header, wi)
    if len(clicks) >= 3:
        s = sigma * (0.5 if small else 1)
        d = density(clicks, (h, w), s, per_person)
        im = ax.imshow(np.ma.masked_less(d, 0.03), cmap=HEAT, vmin=0, vmax=1)
        cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
        cb.set_label("relative click density" + (" (each person counts once)" if per_person else ""), fontsize=8)
    else:
        for c in clicks:
            ax.plot(c["x"], c["y"], "o", ms=10, mfc="none", mec=ORANGE, mew=2.5)
        ax.text(w / 2, h / 2, "too few clicks to draw a heatmap", ha="center", va="center", fontsize=16,
                color="#52514e", bbox=dict(fc="white", ec="#c3c2b7", boxstyle="round"))
    fig.savefig(out / f"heatmap_{name}.png", dpi=100, bbox_inches="tight")
    plt.close(fig)

    # 2. every click, hit vs miss
    fig, ax = figure(img, header, wi)
    for hit, colour, label in [(True, BLUE, "hit a working hotspot"), (False, ORANGE, "did nothing")]:
        pts = [(c["x"], c["y"]) for c in clicks if c["hit"] == hit]
        if pts:
            ax.scatter(*zip(*pts), s=22 if not small else 30, c=colour, edgecolors="white", linewidths=1,
                       label=f"{label} ({len(pts)})")
    if clicks:
        ax.legend(loc="lower right", fontsize=9, frameon=True, facecolor="white")
    fig.savefig(out / f"clicks_{name}.png", dpi=100, bbox_inches="tight")
    plt.close(fig)

    # 3. first click of each person on this screen
    first = {}
    for c in clicks:  # clicks are already in time order per person
        first.setdefault(c["person"], c)
    fig, ax = figure(img, f"{info['name']}: first click of each person ({len(first)} people)", wi)
    for c in first.values():
        ax.plot(c["x"], c["y"], "o", ms=8, mfc=BLUE if c["hit"] else ORANGE, mec="white", mew=1)
    fig.savefig(out / f"firstclick_{name}.png", dpi=100, bbox_inches="tight")
    plt.close(fig)

    areas = info["areas"]
    misses = Counter(area_of(areas, c["x"], c["y"]) for c in clicks if not c["hit"])
    firsts = Counter(area_of(areas, c["x"], c["y"]) for c in first.values())
    return {"name": info["name"], "clicks": len(clicks), "people": len(people), "hotspot_hits": hits,
            "hit_rate": round(hits / len(clicks), 3) if clicks else None,
            "clicks_that_did_nothing_by_area": dict(misses.most_common()) if areas else None,
            "first_click_by_area": dict(firsts.most_common()) if areas else None,
            "first_click_hit_rate": round(sum(c["hit"] for c in first.values()) / len(first), 3) if first else None}


def overview(cfg, out: Path):
    """All heatmaps on one page, in task order."""
    order = cfg["order"]
    files = [out / f"heatmap_{file_stem(sid, cfg['screens'][sid])}.png" for sid in order]
    rows = math.ceil(len(files) / 2)
    fig, axes = plt.subplots(rows, 2, figsize=(14, 4.5 * rows))
    for ax in np.atleast_1d(axes).ravel():
        ax.axis("off")
    for ax, f in zip(np.atleast_1d(axes).ravel(), files):
        ax.imshow(Image.open(f))
    fig.tight_layout()
    fig.savefig(out / "all_heatmaps.png", dpi=90)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--responses", type=Path, required=True)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("out"))
    ap.add_argument("--sigma", type=float, default=40, help="blur in pixels (~1 degree of vision at desk distance)")
    ap.add_argument("--weighting", choices=["person", "click"], default="person",
                    help="person: each person's clicks on a screen add up to 1; click: every click counts 1")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    responses = json.loads(args.responses.read_text(encoding="utf-8"))
    cfg = load_config(args.config)
    clicks = load_clicks(responses)
    used = {c["screen"] for c in clicks} | {s for r in responses.values() for a in r["answers"].values()
                                            for s in a["path"].split(",")}
    missing = used - set(cfg["screens"])
    assert not missing, f"screens missing from the config: {missing}"

    by_screen = defaultdict(list)
    for c in clicks:
        by_screen[c["screen"]].append(c)
    per_screen = {sid: draw_screen(sid, cfg["screens"][sid], by_screen.get(sid, []), args.out, args.sigma,
                                   args.weighting == "person") for sid in cfg["order"]}
    overview(cfg, args.out)

    rates = [a["misclick_rate"] for r in responses.values() for a in r["answers"].values() if "misclick_rate" in a]
    summary = {
        "settings": {"sigma_px": args.sigma, "weighting": args.weighting},
        "screens": per_screen,
        "funnel": funnel(responses, cfg["funnel"]),
        "data_notes": {"total_clicks": len(clicks),
                       "median_misclick_rate": float(np.median(rates)) if rates else None},
    }
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"done: {len(cfg['order'])} screens, {len(clicks)} clicks -> {args.out.resolve()}")


if __name__ == "__main__":
    main()
