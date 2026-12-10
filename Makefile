# Rebuild everything from the raw data. Needs Python 3.10+, lxml, ImageMagick and cwebp for the first three steps.
# The deployed site only needs `make site` (standard library).
.PHONY: all data images lines place-w site serve
all: data images site
data:
	python3 -I scripts/01_import_apparatus.py
	python3 -I scripts/02_build_stemma.py
images:
	python3 -I scripts/03_prepare_images.py
# Lines: 06 needs numpy, scipy, Pillow; 07 needs rapidfuzz. Do not rerun 06 after the line readings exist
# without checking band numbering: the readings in data/transcription/ refer to the band ids it writes.
# 08 places W (needs rapidfuzz); it reads site/data/corpus.json made by 04 and patches it, so run 04, then 08, then 05.
lines:
	python3 -I scripts/06_detect_lines.py
	python3 -I scripts/07_check_transcription.py
place-w:
	python3 -I scripts/06_detect_lines.py W_r W_v
	python3 -I scripts/07_check_transcription.py
	python3 -I scripts/04_build_site_data.py
	python3 -I scripts/08_place_w.py
site:
	python3 -I scripts/04_build_site_data.py
	python3 -I scripts/08_place_w.py
	python3 -I scripts/05_build_site.py
serve: site
	cd dist && python3 -m http.server 8000
