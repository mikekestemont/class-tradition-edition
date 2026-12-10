# The Class Tradition: a digital edition

Eighteen hand copies of Richard de Bury's *Philobiblon*, chapter XVII (E. C. Thomas's translation, 1888), made by the students of *Text as Data* (MA Digital Text Analysis, University of Antwerp, 2026–27), and the stemma that can be drawn from their errors.

**Edition:** https://mikekestemont.github.io/class-tradition-edition/

The argument: a stemma is a claim about copying, made from errors alone. The edition makes that claim inspectable: for each reconstructed ancestor, which readings were assumed; for each reading, which copies carry it; for each copy, which readings it adds to its exemplar's.

## What is in the repository

| Path | Content |
|---|---|
| `data/raw/scans/` | 35 original scans (recto and verso of each copy), identified by siglum only |
| `data/raw/joey/` | Joey McCollum's TEI apparatus and stemmatic analysis (CC BY 4.0), unchanged |
| `data/derived/` | JSON produced by the scripts: `apparatus.json`, `stemma.json`, `scans.json` |
| `data/transcription/` | Line-by-line readings of each side, made by a language model (not yet proofread by a person) |
| `scripts/` | Numbered pipeline: 01 import apparatus, 02 stemma, 03 images, 04 site data, 05 pages, 06 line bands, 07 check readings, 08 place copy W |
| `site/` | Stylesheet, JavaScript modules, vendored libraries, fonts, generated corpus JSON |
| `.github/workflows/pages.yml` | Builds `dist/` and deploys to GitHub Pages |
| `DATA_README.md` | Data description and provenance |
| `ai-use.md` | Dated record of AI use |
| `implementation_plan.md` | The plan this edition was built from |

## Rebuild

```bash
make all      # raw data → derived JSON → images → site (needs lxml, ImageMagick, cwebp)
make site     # only the last step, standard library only
make serve    # http://localhost:8000
```

## Licence

Text and data of this edition: CC BY 4.0. Code: MIT. Third-party material keeps its own licence (`THIRD_PARTY.md`).
