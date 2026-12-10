#!/usr/bin/env python3
"""Detect text-line bands on each scan (horizontal ink projection) and write
data/derived/bands/{side}.json plus numbered overlay images for reading (data/work/overlays/).

The bands are candidates: a model or a person must confirm each one carries a line of text
(see 07_check_transcription.py). Ruled paper and page edges can produce spurious bands."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter1d, uniform_filter
from scipy.signal import find_peaks

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/derived/bands"; OV = ROOT / "data/work/overlays"
OUT.mkdir(parents=True, exist_ok=True); OV.mkdir(parents=True, exist_ok=True)

def detect(path):
    im = Image.open(path).convert("RGB"); a = np.asarray(im).astype(float)
    lum = a.mean(2)
    # ignore the outer 4% (scanner background, page edges)
    H, W = lum.shape; mx, my = int(W * .04), int(H * .02)
    bg = uniform_filter(lum, size=61)
    ink = (bg - lum > 45)
    ink[:, :mx] = False; ink[:, W - mx:] = False; ink[:my] = False; ink[H - my:] = False
    prof = gaussian_filter1d(ink.sum(1).astype(float), 5)
    if prof.max() == 0: return im, []
    pk, _ = find_peaks(prof, distance=20, prominence=prof.max() * .06)
    bands = []
    gaps = np.diff(pk)
    cap = int(np.median(gaps) * .6) if len(gaps) else 25     # a band is never taller than about 1.2 line spacings
    for i, y in enumerate(pk):
        lo = (pk[i - 1] + y) // 2 if i else max(0, y - 25)
        hi = (y + pk[i + 1]) // 2 if i < len(pk) - 1 else min(H, y + 25)
        lo, hi = max(lo, y - cap), min(hi, y + cap)
        cols = np.where(ink[lo:hi].sum(0) > 1)[0]
        if len(cols) < 20: continue
        x0, x1 = int(np.percentile(cols, 1)), int(np.percentile(cols, 99))
        bands.append({"id": len(bands) + 1, "y": int(y), "y0": int(lo), "y1": int(hi), "x0": x0, "x1": x1, "ink": int(ink[lo:hi].sum())})
    return im, bands

if __name__ == "__main__":
    only = sys.argv[1:]
    meta = {}
    for f in sorted((ROOT / "data/raw/scans").glob("*.jpg")):
        if only and f.stem not in only: continue
        im, bands = detect(f)
        json.dump({"side": f.stem, "width": im.size[0], "height": im.size[1], "bands": bands}, open(OUT / f"{f.stem}.json", "w"), indent=1)
        d = ImageDraw.Draw(im)
        try: font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 22)
        except Exception: font = ImageFont.load_default()
        for b in bands:
            d.line([(b["x0"], b["y"]), (b["x1"], b["y"])], fill=(255, 0, 0), width=2)
            d.rectangle([2, b["y"] - 13, 44, b["y"] + 11], fill=(255, 255, 255)); d.text((5, b["y"] - 13), str(b["id"]), fill=(220, 0, 0), font=font)
        im.save(OV / f"{f.stem}.jpg", quality=85)
        meta[f.stem] = len(bands)
    print(meta)
