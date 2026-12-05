"""Score AI judges against what the participants actually did.

Usage: python judge/score.py --outputs demo/judge_outputs --responses demo/responses.json --config demo/config.json
       [--grading grading.json] --out out/

Mechanical scores (from each judge's JSON answer):
  * click coverage: share of real clicks on the judged screen (config "judge_screen") that fall within --radius px of
    one of the judge's 5 predicted clicks, each person weighted equally. Two reference points come with it:
    random (5 uniformly random points on the screen, averaged) and best possible (5 points placed greedily on a
    10-px grid after seeing the clicks);
  * outcome error: the judge's predicted % for each funnel step minus the real %.
Issue matching (did the judge name the problems the data shows?) needs a person: write the answer key from the
click data before any judge runs, then grade each answer against it in grading.json; it is copied into the scores.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import heatmaps as hm  # noqa: E402


def predicted_points(name: str, j: dict, w: int, h: int) -> list[tuple[float, float]]:
    """The judge's 5 predicted clicks, in pixels. Gemini models tend to answer on their usual 0-1000 scale instead
    of pixels (despite the prompt), so those points are rescaled one by one."""
    pts = [(float(p["x"]), float(p["y"])) for p in j.get("predicted_clicks", [])][:5]
    if name.startswith("gemini"):
        pts = [(x * w / 1000, y * h / 1000) if x <= 1000 and y <= 1000 else (x, y) for x, y in pts]
    return pts


def coverage(xy, wt, pts, radius) -> float:
    P = np.asarray(pts, dtype=float)
    d = np.min(np.hypot(xy[:, None, 0] - P[None, :, 0], xy[:, None, 1] - P[None, :, 1]), axis=1)
    return float(wt[d <= radius].sum() / wt.sum())


def random_coverage(xy, wt, w, h, radius, draws=2000, seed=0) -> float:
    rng = np.random.default_rng(seed)
    return float(np.mean([coverage(xy, wt, rng.uniform((0, 0), (w, h), size=(5, 2)), radius) for _ in range(draws)]))


def best_coverage(xy, wt, w, h, radius, step=10) -> float:
    """Upper reference, picked after seeing the clicks: 5 points chosen greedily on a step-px grid, each one where
    it covers the most real-click weight not yet covered."""
    gx, gy = np.meshgrid(np.arange(0, w, step), np.arange(0, h, step))
    grid = np.column_stack([gx.ravel(), gy.ravel()])
    near = np.hypot(grid[:, None, 0] - xy[None, :, 0], grid[:, None, 1] - xy[None, :, 1]) <= radius
    covered = np.zeros(len(xy), bool)
    for _ in range(5):
        covered |= near[int(np.argmax((near & ~covered).astype(float) @ wt))]
    return float(wt[covered].sum() / wt.sum())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outputs", type=Path, required=True)
    ap.add_argument("--responses", type=Path, required=True)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--grading", type=Path)
    ap.add_argument("--radius", type=float, default=60)
    ap.add_argument("--out", type=Path, default=Path("out"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    cfg = hm.load_config(a.config)
    responses = json.loads(a.responses.read_text(encoding="utf-8"))
    sid = cfg["judge_screen"]
    w, h = Image.open(cfg["screens"][sid]["path"]).size

    clicks = [c for c in hm.load_clicks(responses) if c["screen"] == sid]
    per = Counter(c["person"] for c in clicks)
    xy = np.array([(c["x"], c["y"]) for c in clicks], dtype=float)
    wt = np.array([1 / per[c["person"]] for c in clicks])
    actual = {s["label"]: s["share"] for s in hm.funnel(responses, cfg["funnel"])["steps"]}
    grading = json.loads(a.grading.read_text(encoding="utf-8")) if a.grading and a.grading.exists() else {}

    rows = []
    for f in sorted(a.outputs.glob("*.json")):
        try:
            j = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            rows.append({"judge": f.stem, "valid_json": False})
            continue
        preds = predicted_points(f.stem, j, w, h)
        pred = j.get("predicted_outcomes", {})
        err = {k: (None if pred.get(k) is None else round(pred[k] - 100 * v, 1)) for k, v in actual.items()}
        rows.append({"judge": f.stem, "valid_json": True,
                     "click_coverage": round(coverage(xy, wt, preds, a.radius), 3) if preds else None,
                     "predicted_outcomes": pred, "outcome_error_points": err,
                     "severities": {hh["id"]: hh["severity"] for hh in j.get("heuristics", [])},
                     "n_top_problems": len(j.get("top_problems", [])),
                     **grading.get(f.stem, {})})
    result = {"screen": cfg["screens"][sid]["name"], "radius_px": a.radius,
              "reference": {"random_5_points": round(random_coverage(xy, wt, w, h, a.radius), 3),
                            "best_possible_5_points": round(best_coverage(xy, wt, w, h, a.radius), 3)},
              "actual_funnel_percent": {k: round(100 * v, 1) for k, v in actual.items()},
              "judges": rows}
    (a.out / "judge_scores.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"click coverage on '{result['screen']}' (within {a.radius:.0f} px):")
    print(f"  random 5 points        {result['reference']['random_5_points']:.0%}")
    print(f"  best possible 5 points {result['reference']['best_possible_5_points']:.0%}")
    for r in rows:
        if r.get("valid_json"):
            print(f"  {r['judge']:22s} {r['click_coverage']:.0%}   outcome error (points): {r['outcome_error_points']}")


if __name__ == "__main__":
    main()
