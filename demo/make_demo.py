"""Build the demo study: wireframe screens of a made-up notes app, simulated clicks from 40 made-up people,
the config, and the filled-in judge prompt. Nothing here comes from a real study.

Usage:  python demo/make_demo.py
Task the simulated people were given: "Turn on dark mode, then go back to your notes."
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
W, H = 1200, 760
FONT = font_manager.findfont("DejaVu Sans")
FONT_B = font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold"))
INK, MUTED, LINE, PANEL, ACCENT = "#1f2328", "#8a8f98", "#d8dbe0", "#f6f7f9", "#2a78d6"

MAIN, SETTINGS, CHANGED, SAVED, NOTES_DARK = "1:100", "1:200", "1:300", "1:400", "1:500"
NAMES = {MAIN: "Main window", SETTINGS: "Settings", CHANGED: "Changed (unsaved)", SAVED: "Saved",
         NOTES_DARK: "Notes in dark mode"}

# Boxes (x0, y0, x1, y1) shared by the drawing, the click simulation and the config areas.
GEAR, OTHER_ICONS, TITLE, TOP = (1134, 8, 1166, 40), (1040, 8, 1125, 40), (12, 8, 100, 40), (0, 0, 1200, 48)
SIDEBAR, EDITOR = (0, 48, 260, 760), (260, 48, 1200, 760)
SEARCH, MENU = (16, 62, 244, 96), (0, 108, 260, 360)
THEME, TOGGLE, SLIDER = (700, 128, 900, 160), (840, 196, 900, 224), (700, 268, 900, 296)
DISCARD, SAVE, BACK = (920, 700, 1030, 740), (1040, 700, 1170, 740), (290, 690, 460, 716)


def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def top_bar(d, dark=False):
    bg, fg = ("#22262c", "#e6e8eb") if dark else (PANEL, INK)
    d.rectangle(TOP, fill=bg)
    d.line((0, 48, W, 48), fill="#30353c" if dark else LINE)
    d.text((20, 13), "Notes", font=font(18, True), fill=fg)
    for cx in (1060, 1105):
        d.ellipse((cx - 10, 14, cx + 10, 34), outline=MUTED, width=2)
    cx, cy = 1150, 24  # gear: a ring with eight teeth
    for k in range(8):
        a = k * np.pi / 4
        d.line((cx + 9 * np.cos(a), cy + 9 * np.sin(a), cx + 14 * np.cos(a), cy + 14 * np.sin(a)), fill=fg, width=4)
    d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), outline=fg, width=3)


def main_window(dark=False):
    img = Image.new("RGB", (W, H), "#16191d" if dark else "white")
    d = ImageDraw.Draw(img)
    top_bar(d, dark)
    d.rectangle(SIDEBAR, fill="#1d2025" if dark else "#fafbfc")
    d.line((260, 48, 260, H), fill="#30353c" if dark else LINE)
    d.text((20, 64), "All notes", font=font(13, True), fill="#e6e8eb" if dark else INK)
    for i, t in enumerate(["Shopping list", "Meeting notes", "Ideas", "Books to read", "Travel plan",
                           "Recipes", "Workout", "Gift ideas"]):
        y = 96 + i * 58
        d.text((20, y), t, font=font(13), fill="#e6e8eb" if dark else INK)
        d.rounded_rectangle((20, y + 22, 200 - i * 9, y + 30), 3, fill="#3a3f47" if dark else "#e7e9ec")
    d.text((300, 76), "Shopping list", font=font(24, True), fill="#e6e8eb" if dark else INK)
    for i in range(12):
        d.rounded_rectangle((300, 130 + i * 30, 300 + [760, 700, 820, 540, 780, 610][i % 6], 140 + i * 30), 4,
                            fill="#2c3036" if dark else "#eceef1")
    return img


def settings(state):
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    top_bar(d)
    d.rectangle(SIDEBAR, fill="#fafbfc")
    d.line((260, 48, 260, H), fill=LINE)
    d.rounded_rectangle(SEARCH, 6, outline=LINE, width=2, fill="white")
    d.text((28, 70), "Search settings", font=font(13), fill=MUTED)
    for i, t in enumerate(["General", "Appearance", "Editor", "Sync", "Shortcuts", "About"]):
        y = 116 + i * 40
        if t == "Appearance":
            d.rounded_rectangle((8, y - 6, 252, y + 26), 6, fill="#e8f0fb")
        d.text((24, y), t, font=font(14, t == "Appearance"), fill=INK)
    d.text((300, 66), "Appearance", font=font(24, True), fill=INK)
    d.text((300, 136), "Theme", font=font(15), fill=INK)
    d.rounded_rectangle(THEME, 6, outline=LINE, width=2)
    d.text((714, 136), "Light", font=font(14), fill=INK)
    d.polygon([(876, 140), (888, 140), (882, 148)], fill=MUTED)
    on = state != "default"
    d.text((300, 194), "Dark mode", font=font(15), fill=INK)
    d.text((300, 216), "Use a dark background everywhere", font=font(12), fill=MUTED)
    d.rounded_rectangle(TOGGLE, 14, fill=ACCENT if on else "#c9cdd3")
    kx = 886 if on else 854
    d.ellipse((kx - 11, 199, kx + 11, 221), fill="white")
    d.text((300, 272), "Font size", font=font(15), fill=INK)
    d.line((700, 282, 900, 282), fill="#c9cdd3", width=4)
    d.ellipse((772, 272, 792, 292), fill="white", outline=ACCENT, width=3)
    d.text((300, 336), "Compact note list", font=font(15), fill=INK)
    d.rounded_rectangle((840, 332, 900, 360), 14, fill="#c9cdd3")
    d.ellipse((843, 335, 865, 357), fill="white")
    if state == "changed":
        d.rectangle((261, 684, W, H), fill=PANEL)
        d.line((261, 684, W, 684), fill=LINE)
        d.text((300, 710), "You have unsaved changes", font=font(14), fill=INK)
        d.rounded_rectangle(DISCARD, 6, outline=LINE, width=2, fill="white")
        d.text((947, 711), "Discard", font=font(14), fill=INK)
        d.rounded_rectangle(SAVE, 6, fill=ACCENT)
        d.text((1083, 711), "Save", font=font(14, True), fill="white")
    if state == "saved":
        d.text((300, 694), "<  Back to notes", font=font(12), fill=MUTED)
    return img


def simulate(n=40, seed=7):
    """Made-up people doing the task. Hit clicks land inside a hotspot; misses land in an area that does nothing."""
    rng = np.random.default_rng(seed)

    def inside(box, avoid=()):
        while True:
            x0, y0, x1, y1 = box
            x = round(float(rng.normal((x0 + x1) / 2, (x1 - x0) / 5)), 1)
            y = round(float(rng.normal((y0 + y1) / 2, (y1 - y0) / 5)), 1)
            if x0 <= x <= x1 and y0 <= y <= y1 and not any(a[0] <= x <= a[2] and a[1] <= y <= a[3] for a in avoid):
                return x, y

    responses = {}
    for i in range(n):
        t, clicks, path = 0, {}, [MAIN]

        def click(screen, box, hit, avoid=()):
            nonlocal t
            t += int(rng.integers(700, 3500))
            x, y = inside(box, avoid)
            clicks.setdefault(screen, []).append({"frame_click_x": x, "frame_click_y": y, "ms_since_start": t,
                                                  "is_hotspot_click": hit})

        # Main window: find the gear.
        for box, p in [(OTHER_ICONS, 0.15), (SIDEBAR, 0.08), (EDITOR, 0.05)]:
            if rng.random() < p:
                click(MAIN, box, False)
        if rng.random() < 0.92:
            click(MAIN, GEAR, True)
            path.append(SETTINGS)
            # Settings: the theme dropdown pulls people away from the dark mode toggle.
            for box, p in [(THEME, 0.4), (MENU, 0.2), (SEARCH, 0.1)]:
                if rng.random() < p:
                    click(SETTINGS, box, False)
            if rng.random() < 0.9:
                click(SETTINGS, TOGGLE, True)
                path.append(CHANGED)
                r = rng.random()
                if r < 0.86:
                    click(CHANGED, SAVE, True)
                    path.append(SAVED)
                    # Saved: no confirmation, and the way back is small.
                    for box, p in [(GEAR, 0.2), ((300, 100, 1180, 660), 0.3)]:
                        if rng.random() < p:
                            click(SAVED, box, False)
                    r = rng.random()
                    if r < 0.45:
                        click(SAVED, BACK, True)
                        path.append(NOTES_DARK)
                    elif r < 0.7:
                        click(SAVED, TITLE, True)
                        path.append(NOTES_DARK)
                elif r < 0.92:
                    click(CHANGED, DISCARD, True)
                    path.append(SETTINGS)
        n_clicks = sum(len(v) for v in clicks.values())
        misses = sum(not c["is_hotspot_click"] for v in clicks.values() for c in v)
        responses[f"demo-{i + 1:02d}"] = {"answers": {"task": {
            "path": ",".join(path), "result": "completed" if path[-1] == NOTES_DARK else "gave_up",
            "duration": t, "misclick_rate": round(misses / n_clicks, 3) if n_clicks else 0.0, "clicks": clicks}}}
    return responses


def area(name, box):
    return [name, list(box)]


def main():
    (HERE / "screens").mkdir(exist_ok=True)
    images = {MAIN: main_window(), SETTINGS: settings("default"), CHANGED: settings("changed"),
              SAVED: settings("saved"), NOTES_DARK: main_window(dark=True)}
    files = {}
    for sid, img in images.items():
        files[sid] = f"screens/{sid.replace(':', '-')}_{NAMES[sid].split(' (')[0].lower().replace(' ', '_')}.png"
        img.save(HERE / files[sid])

    top = [area("gear icon", GEAR), area("other top-bar icons", OTHER_ICONS), area("app title", TITLE),
           area("top bar", TOP)]
    page = [area("search box", SEARCH), area("settings menu", MENU), area("theme dropdown", THEME),
            area("dark mode toggle", TOGGLE), area("font size slider", SLIDER)]
    config = {
        "screens": {
            MAIN: {"name": NAMES[MAIN], "image": files[MAIN],
                   "areas": top + [area("note list", SIDEBAR), area("editor", EDITOR)]},
            SETTINGS: {"name": NAMES[SETTINGS], "image": files[SETTINGS], "areas": top + page},
            CHANGED: {"name": NAMES[CHANGED], "image": files[CHANGED],
                      "areas": top + page + [area("discard button", DISCARD), area("save button", SAVE)]},
            SAVED: {"name": NAMES[SAVED], "image": files[SAVED],
                    "areas": top + page + [area("back to notes link", BACK)]},
            NOTES_DARK: {"name": NAMES[NOTES_DARK], "image": files[NOTES_DARK]},
        },
        "order": [MAIN, SETTINGS, CHANGED, SAVED, NOTES_DARK],
        "funnel": [{"label": "opened settings", "screen": SETTINGS},
                   {"label": "turned on dark mode", "screen": CHANGED},
                   {"label": "saved", "screen": SAVED},
                   {"label": "back in notes after saving", "screen": NOTES_DARK, "after": SAVED}],
        "saliency_screens": [MAIN, SETTINGS, SAVED],
        "judge_screen": SETTINGS,
    }
    (HERE / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    responses = simulate()
    (HERE / "responses.json").write_text(json.dumps(responses, indent=1), encoding="utf-8")

    fill = {
        "PRODUCT": "a redesigned settings page in a note-taking app",
        "USERS": "People who write notes in the app every day. In the old design, every change applied at once.",
        "CHANGES": "1. Changes no longer apply at once: a bar with **Save** and **Discard** appears at the bottom.\n"
                   "2. After saving, the way back to the notes is a small link at the bottom left, or the app name "
                   "at the top left.",
        "TASK": "Turn on dark mode, then go back to your notes.",
        "SCREENS": "\n".join(f"- Screen {k}: {NAMES[s]} ({W} x {H} px)."
                             for k, s in enumerate(config["order"], 1)),
        "JUDGE_SCREEN": "Screen 2",
        "OUTCOMES": ",\n".join(f'    "{st["label"]}": 0' for st in config["funnel"]),
        "N": str(len(responses)),
    }
    prompt = (HERE.parent / "judge" / "prompt_template.md").read_text(encoding="utf-8")
    for k, v in fill.items():
        prompt = prompt.replace("{{" + k + "}}", v)
    (HERE / "judge_prompt.md").write_text(prompt, encoding="utf-8")
    done = sum(r["answers"]["task"]["result"] == "completed" for r in responses.values())
    print(f"demo: {len(images)} screens, {len(responses)} people, {done} completed")


if __name__ == "__main__":
    main()
