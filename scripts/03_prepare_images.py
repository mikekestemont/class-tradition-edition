#!/usr/bin/env python3
"""Make web derivatives of the scans: full-size WebP (the originals stay in data/raw/scans) and thumbnails.
The scans are 1137x1600 px, so no tiling is needed; OpenSeadragon zooms the single image."""
import json, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
src = ROOT / "data/raw/scans"; out = ROOT / "site/img/scans"; out.mkdir(parents=True, exist_ok=True)
meta = {}
for f in sorted(src.glob("*.jpg")):
    w = f.stem
    subprocess.run(["cwebp", "-quiet", "-q", "80", "-m", "6", str(f), "-o", str(out / f"{w}.webp")], check=True)
    subprocess.run(["magick", str(f), "-resize", "260x", "-quality", "70", str(out / f"{w}_thumb.webp")], check=True)
    dims = subprocess.check_output(["magick", "identify", "-format", "%w %h", str(f)]).split()
    meta[w] = {"w": int(dims[0]), "h": int(dims[1])}
json.dump(meta, open(ROOT / "data/derived/scans.json", "w"), indent=1)
print(len(meta), "scans;", sum(p.stat().st_size for p in out.iterdir()) // 1024, "KB")
