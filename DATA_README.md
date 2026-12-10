# Data README

## Object
Eighteen hand copies (sigla A B C E F J K L M N P Q R T U V Y Z), each on one A4 sheet or smaller, recto and verso, of one passage: Richard de Bury, *Philobiblon*, ch. XVII, in E. C. Thomas's 1888 translation (about 600 words). Made on 15 October 2026 in the course *Text as Data*, scanned in the University Library on 22 October 2026. Copyists are anonymous. Z has a recto only (35 sides in all).

## Files
- `data/raw/scans/{siglum}_{r|v}.jpg`: original scans, 1137×1600 px.
- `data/raw/joey/xml/class_tradition_apparatus_jjmccollum.xml`: TEI critical apparatus by Joey McCollum: 131 `<app>` elements (127 are read directly, 4 are umbrella units that point to finer ones), 13 `<s>` sentences, 18 witnesses and correctors (`X*` first hand, `XC` corrector). CC BY 4.0. One tag mismatch in the source (line 409, a `<witDetail>` closed by `</rdg>`) is repaired in memory by `scripts/01_import_apparatus.py`; the raw file is unchanged.
- `data/raw/joey/stemma/`: the stemma software's rooted solution (`.STEM`, `.VARS`), bootstrap clade support (`.BOOT`, 10,000 replicates), Newick trees, and the TikZ source of the final stemma (`class-tradition-final-stemma.tex`).
- `data/derived/apparatus.json`: each unit flattened (readings, witness lists, class, editor's notes) and the text of every witness, in two layers (first hand, corrected), rebuilt from the apparatus.
- `data/derived/stemma.json`: the final stemma (26 nodes, 26 edges), clade support, readings at each reconstructed node, and the units where the two main branches disagree.
- `data/derived/scans.json`: pixel dimensions of each scan.
- `site/data/corpus.json`: everything the browser views read.

## Known limits
- Witness texts are the *normalised collation text*: lower case, no punctuation (possessives are restored for display only). They are not diplomatic transcriptions of the scans, and no line-level coordinates exist yet.
- The software's output files predate some edits to the apparatus. Readings with no counterpart in the current apparatus are not used; node readings for those units are derived (see `software_spelling_mismatches` in `stemma.json`).
- The apparatus lists V under no reading for six units in the head (title) section; they appear as "not recorded".
- At the root ω, the reading is not fixed by the tree in the units listed under `contested_at_omega`.
- The true copying relations (the scribe cards) were not available to the editor; no claim about them is made.

## Provenance and licence
Joey McCollum's material: CC BY 4.0, https://github.com/jjmccollum/text-as-data-2026-lecture. All other text and data of this edition: CC BY 4.0.
