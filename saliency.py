"""Classic bottom-up attention ("saliency") models vs. where people actually clicked.

Usage:  python saliency.py --responses demo/responses.json --config demo/config.json --out out/

Models (they only look at the pixels and know nothing about the task):
  * Spectral residual (Hou & Zhang, CVPR 2007).
  * A simplified Itti-Koch model (after Itti, Koch & Niebur, 1998): intensity, colour-opponent and orientation features,
    centre-surround differences at several scales, peak normalisation, sum. No winner-take-all dynamics.
  * Centre bias: a Gaussian in the middle of the screen (a common "dumb" baseline).
Score: NSS (normalised scanpath saliency) = the average z-scored model value at the clicked pixels, with each person
weighted equally. 0 = chance, higher = people clicked where the model says "salient".
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

import heatmaps as hm

WORK_W = 400


def resize(img: np.ndarray, w: int) -> np.ndarray:
    h = round(img.shape[0] * w / img.shape[1])
    if img.ndim == 2:
        return np.asarray(Image.fromarray(img.astype(np.float32)).resize((w, h), Image.BILINEAR)).astype(float)
    if img.dtype != np.uint8:
        img = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    return np.asarray(Image.fromarray(img).resize((w, h), Image.BILINEAR)).astype(float) / 255


def norm01(m):
    m = m - m.min()
    return m / m.max() if m.max() > 0 else m


def spectral_residual(rgb, out_w):
    small = resize(rgb, 64).mean(axis=2)
    f = np.fft.fft2(small)
    log_amp, phase = np.log(np.abs(f) + 1e-8), np.angle(f)
    residual = log_amp - ndimage.uniform_filter(log_amp, 3)
    sal = ndimage.gaussian_filter(np.abs(np.fft.ifft2(np.exp(residual + 1j * phase))) ** 2, 2.5)
    return norm01(resize(sal, out_w))


def gabor(theta, sigma=2.0, lam=5.0, size=11):
    r = size // 2
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    xr = x * np.cos(theta) + y * np.sin(theta)
    k = np.exp(-(xr ** 2 + (-x * np.sin(theta) + y * np.cos(theta)) ** 2) / (2 * sigma ** 2)) * np.cos(2 * np.pi * xr / lam)
    return k - k.mean()


def peak_normalise(m):
    m = norm01(m)
    peaks = (m == ndimage.maximum_filter(m, size=15)) & (m > 0.1)
    return m * (1 - (m[peaks].mean() if peaks.any() else 0)) ** 2


def centre_surround(feature):
    out = np.zeros_like(feature)
    for c in (1, 2, 3):
        for d in (2, 3):
            out += peak_normalise(np.abs(ndimage.gaussian_filter(feature, 2 ** c) - ndimage.gaussian_filter(feature, 2 ** (c + d) / 2)))
    return out


def itti_koch_lite(rgb, out_w):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    intensity = (r + g + b) / 3
    orient = [np.abs(ndimage.convolve(intensity, gabor(t))) for t in np.radians([0, 45, 90, 135])]
    maps = [peak_normalise(centre_surround(intensity)),
            peak_normalise(centre_surround(r - g) + centre_surround(b - (r + g) / 2)),
            peak_normalise(sum(centre_surround(o) for o in orient))]
    return norm01(ndimage.gaussian_filter(sum(maps), 3))


def centre_bias(rgb, out_w):
    h, w = rgb.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    return np.exp(-(((x - w / 2) / (w / 4)) ** 2 + ((y - h / 2) / (h / 4)) ** 2) / 2)


def nss(sal, pts):
    z = (sal - sal.mean()) / (sal.std() + 1e-12)
    return float(np.average([z[y, x] for y, x, _ in pts], weights=[w for *_, w in pts]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--responses", type=Path, required=True)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("out"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    cfg = hm.load_config(a.config)
    clicks = hm.load_clicks(json.loads(a.responses.read_text(encoding="utf-8")))
    models = {"spectral_residual": spectral_residual, "itti_koch_lite": itti_koch_lite, "centre_bias": centre_bias}
    table = {}
    for sid in cfg.get("saliency_screens", cfg["order"]):
        cl = [c for c in clicks if c["screen"] == sid]
        if not cl:
            continue
        full = np.asarray(Image.open(cfg["screens"][sid]["path"]).convert("RGB"))
        w = min(WORK_W, full.shape[1])
        small = resize(full, w)
        sy, sx = small.shape[0] / full.shape[0], small.shape[1] / full.shape[1]
        per = Counter(c["person"] for c in cl)
        pts = [(min(int(c["y"] * sy), small.shape[0] - 1), min(int(c["x"] * sx), small.shape[1] - 1), 1 / per[c["person"]])
               for c in cl]
        table[cfg["screens"][sid]["name"]] = {name: round(nss(fn(small, w), pts), 2) for name, fn in models.items()}
    (a.out / "nss_by_screen.json").write_text(json.dumps(table, indent=2), encoding="utf-8")
    print(f"{'screen':22s} " + " ".join(f"{m:>18s}" for m in models))
    for s, row in table.items():
        print(f"{s:22s} " + " ".join(f"{row[m]:18.2f}" for m in models))


if __name__ == "__main__":
    main()
