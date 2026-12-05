"""Run the judge prompt on Gemini models. The API key is read from the GEMINI_API_KEY environment variable.

Usage:  python judge/run_gemini.py --prompt demo/judge_prompt.md --screens demo/screens/1-100_main.png ... \
            --models gemini-flash-latest --runs 2 --out demo/judge_outputs
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def call(model: str, key: str, prompt: str, images: list[Path]) -> dict:
    parts = [{"text": prompt}]
    for i, p in enumerate(images, 1):
        parts.append({"text": f"Screen {i}:"})
        mime = mimetypes.guess_type(p.name)[0] or "image/png"
        parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(p.read_bytes()).decode()}})
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"responseMimeType": "application/json"}}
    req = urllib.request.Request(API.format(model=model), data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "X-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.load(r)
    text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
    return json.loads(text)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", type=Path, required=True)
    ap.add_argument("--screens", type=Path, nargs="+", required=True, help="screen images, in the prompt's order")
    ap.add_argument("--models", nargs="+", default=["gemini-flash-latest"])
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--out", type=Path, default=Path("judge_outputs"))
    a = ap.parse_args()
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise SystemExit("set GEMINI_API_KEY first")
    prompt = a.prompt.read_text(encoding="utf-8")
    a.out.mkdir(parents=True, exist_ok=True)
    for model in a.models:
        for run in range(1, a.runs + 1):
            dest = a.out / f"gemini_{model}_run{run}.json"
            if dest.exists():
                print("skip (exists)", dest.name)
                continue
            for _ in range(3):
                try:
                    t0 = time.time()
                    dest.write_text(json.dumps(call(model, key, prompt, a.screens), indent=2), encoding="utf-8")
                    print(f"ok {dest.name} ({time.time() - t0:.0f}s)")
                    break
                except urllib.error.HTTPError as e:
                    print(f"{model} run {run}: HTTP {e.code} {e.read()[:300]!r}")
                    time.sleep(20)
                except (json.JSONDecodeError, KeyError) as e:
                    print(f"{model} run {run}: bad reply ({e}); retrying")
                    time.sleep(5)


if __name__ == "__main__":
    main()
