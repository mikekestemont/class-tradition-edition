# Rebuild everything from the raw data. Needs Python 3.10+, lxml, ImageMagick and cwebp for the first three steps.
# The deployed site only needs `make site` (standard library).
.PHONY: all data images site serve
all: data images site
data:
	python3 -I scripts/01_import_apparatus.py
	python3 -I scripts/02_build_stemma.py
images:
	python3 -I scripts/03_prepare_images.py
site:
	python3 -I scripts/04_build_site_data.py
	python3 -I scripts/05_build_site.py
serve: site
	cd dist && python3 -m http.server 8000
