# UX Click Study: Heatmaps and AI Judges

Turns the clicks from an unmoderated prototype test into heatmaps and a task funnel, then checks whether AI models
can predict the same usability problems before anyone runs the test.

I built it for a usability study of a redesign that moves an app's settings from a dialog into a tab (76 participants,
851 clicks). That study's data and screens are not mine to share, so this repo runs on a made-up demo: a notes app
where 40 simulated people try to turn on dark mode and go back to their notes.

![Heatmap of the demo settings page](docs/demo_heatmap_settings.png)

## Quick start

```
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

python demo/make_demo.py        # demo screens, simulated clicks, config, judge prompt
python heatmaps.py --responses demo/responses.json --config demo/config.json --out out
python saliency.py --responses demo/responses.json --config demo/config.json --out out
python judge/score.py --outputs demo/judge_outputs --responses demo/responses.json --config demo/config.json --out out
```

Everything lands in `out/`: three images per screen, `all_heatmaps.png`, `summary.json`, `nss_by_screen.json` and
`judge_scores.json`.

## How it works

**Heatmaps and funnel** (`heatmaps.py`)
- For each screen it draws a heatmap, every click as a dot (blue = hit a working hotspot, orange = did nothing) and
  each person's first click.
- Each person counts once, so a few people clicking many times do not dominate. The blur is 40 px, about one degree
  of vision at desk distance.
- Clicks that did nothing are labelled by named areas from the config ("theme dropdown", "settings menu"), which
  turns dots into findings.
- The funnel shows the share of people who reached each step, with 95% Wilson intervals. A step can require an order,
  for example "back in notes *after* saving".

![Every click on the demo Saved screen](docs/demo_clicks_saved.png)

**Classic attention models** (`saliency.py`)
- Spectral residual and a simplified Itti–Koch model predict where the eye goes from pixels alone. A centre-of-screen
  guess serves as the baseline.
- Each is scored against the real clicks with NSS (0 = chance, higher = better).

**AI judges** (`judge/`)
- `prompt_template.md` asks a model to review the screens with Nielsen's 10 heuristics, adapted to the users. It
  returns ranked problems, 5 predicted clicks on one screen, and the share of people it expects to reach each funnel
  step.
- `run_gemini.py` runs the prompt through the Gemini API. Any model that returns the same JSON works.
- `score.py` measures:
  - **click coverage:** the share of real clicks within 60 px of a predicted click, against 5 random points and the
    best possible 5 points;
  - **outcome error:** predicted minus real share for each funnel step.
- Whether a judge named the right problems is graded by hand. Write the answer key from the click data before any
  judge runs, then store each grade in a `grading.json` that `score.py` merges in.

**Input format.** `responses.json` follows the usual click-test export: per person, the screen path, the result, and
every click (`frame_click_x`, `frame_click_y`, `ms_since_start`, `is_hotspot_click`) per screen id.
`config.json` names the screens, points to their images, lists the click areas and defines the funnel. See
`demo/config.json`.

## What the original study found

- **The testing tool's own success rate was misleading.** It counted only one of the two ways back to work, so it
  marked 19 of 76 people as done, while 43 had saved the change and returned.
- **Getting back to work after saving was the main problem.** Nothing confirmed the save and the old OK button was
  gone, so more than a quarter of the people who saved never got back.
- **The setting was hard to find.** About 4 in 5 clicks on the settings page did nothing, mostly in the side menu and
  the search box.
- **AI judges found the biggest problems but were confidently wrong once.** In 10 blind runs (Claude Haiku, Sonnet and
  Opus, Gemini Flash):
  - every run named the two biggest problems;
  - every run also predicted that the new save popup would fail, while almost everyone used it correctly;
  - their predicted clicks covered 56–72% of real clicks, against about 6% for random points and 86% for the best
    possible 5 points.
- **Classic attention models only worked on visually loud targets.** On the settings page they scored below the
  simple centre guess.

Takeaway: AI judges are a useful first pass before a study, not a replacement for one.

## Layout

```
heatmaps.py              heatmaps, click maps, first clicks, funnel, summary.json
saliency.py              classic attention models vs. real clicks (NSS)
judge/                   prompt template, Gemini runner, scoring
demo/                    make_demo.py and what it generates: screens, responses, config, judge prompt,
                         an example judge answer (made up, to show the format)
docs/                    figures for this README (from the demo)
```

The demo's screens, people and judge answer are simulated, so its numbers say nothing about real users.
