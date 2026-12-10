# Implementation plan: *The Class Tradition*, a digital edition

**Status, 10 December 2026: signed off; Phases 0–2 (revised below) built and deployed.** The plan text below is kept as approved, with these corrections made while building:

- **No real tree.** The scribe cards are unavailable, so every mention of a "real" or "true" copying tree, the Robinson–Foulds comparison, Phase 3 and `raw/scribe-cards/` is withdrawn. REAL / RECON on the blackboard is read as extant witnesses versus reconstructed ancestors.
- **Two texts per witness.** Joey McCollum's TEI apparatus yields the normalised text of all 18 witnesses (first hand and corrected). A model-made line-by-line reading of each scan (Phase 2, done with sub-agents instead of Kraken) is linked to the scan; its agreement with the collation is reported as CER. No human ground truth exists yet.
- **W is not in the collation.** No scans of W are in the project yet, so the blind-test claim is not on the site and will be added once W is transcribed and collated.
- **URLs are relative** (the site is served under `/class-tradition-edition/`). No tiling: the scans are 1137×1600 px.
- **Ancestor readings come from McCollum's software output where it matches the current apparatus, otherwise by majority.** Units where the two main branches disagree are marked † at ω.

---

Status: **draft v1, awaiting sign-off.** No code is written until this is approved.
Course: Text as Data, MA Digital Text Analysis, University of Antwerp, 2026–27 (Kestemont & Moors).
Deadline: Sunday 17 January 2027, 23:59 Brussels time. Today is 10 December 2026, so there are 38 days.

---

## 1. What the object is

"The Class Tradition" is the copying experiment we ran on 15 October 2026. Each student copied a short text by hand, following a scribe card that named a source copy, a recipient and a few prescribed mutations. A second round copied the copies. The result is an **artificial manuscript tradition**: a text that has been transmitted the way medieval texts were, but under conditions we can document.

| Item | Detail |
|---|---|
| Base text | Richard de Bury, *Philobiblon* (1345), chapter XVII, in E. C. Thomas's 1888 English translation. The sheets are headed "O. Richard de Bury, Philobiblon, ch. XVII (Trans. E. C. Thomas, 1888)". The subject is a student who ruins library books, which suits a class about preserving texts. |
| Witnesses | 18 sigla: A B C E F J K L M N P Q R T U V Y Z (no D, G, H, I, O, S, W, X). 35 scans, recto and verso (Z has recto only). |
| Hands inside a witness | First hand and corrector, e.g. `K*` and `KC`, `V*` and `VC`. A single line through a word marks a correction. |
| Existing scholarship in the class repo | Joey McCollum's TEI critical apparatus (131 variation units, 13 sentences, error-weight typology), a weighted and an unweighted tree, and the stemmatic analysis output (`stemma/`). |
| Licence of that material | CC BY 4.0, so we may reuse it with attribution. |

The sources I read: the assignment PDF, the slides for class 1, your blackboard photo, and Joey's repository `jjmccollum/text-as-data-2026-lecture` (cloned for reading, not copied into the project yet).

**Your note says "class tradition" and the slides confirm it.** My reading of the blackboard is in §3.

## 2. The argument (the part the graders weigh most)

The assignment says an edition "is an argument about a text" and that a technically perfect edition with no claim will score badly. So the edition needs a thesis before it needs features.

**Revision after your reply (v2).** The scribe cards are off limits, so the true copying tree is not available to us, and I have dropped the "known versus inferred" claim from v1. I also re-read the blackboard toggle: REAL / RECON most likely means the **extant witnesses** (what survives on paper) versus the **reconstructed ancestors** (the hypothetical nodes the stemma software infers), as in Joey's slides on extant witnesses and hypothetical ancestors. Neither reading needs the cards. The strongest new asset is that **you are witness W, and W is not in Joey's collation or tree.** Your copy is a blind test: we transcribe it, collate it against the reconstructed text, and let the method place it, without knowing where it belongs.

**Proposed thesis.** *A stemma is a claim about copying made from errors alone. This edition lets a reader see, error by error, how that claim is built from the surviving copies, how firm each node is, and what happens when a new witness (W) is added to it.*

Four claims support that, and each one maps to a feature the reader can use:

1. **Extant versus reconstructed.** The landing page tree toggles between the surviving witnesses and the reconstructed ancestors. Each hypothetical ancestor has a page: its reconstructed text, derived from its children by the majority principle, with the variants that justify it. Feature: ancestor pages and a per-node support measure (bootstrap values from Joey's `.BOOT` output).
1b. **A new witness.** W is collated and placed on the tree by a transparent method (see §5). The reader sees which variants point to which parent, and where the evidence is thin.
2. **Errors are evidence, and some are better evidence than others.** Joey classed variation units as common (sound and letter confusion, weight 1), medium (pragmatic, weight 5) and rare (semantic, weight 10). The edition makes that typology explorable: pick a variant and see which witnesses share it, where it appears on the tree, and whether it is *indicative* (it marks a branch) or a one-off slip.
3. **Copying is a material act.** Witnesses show eye-skips (K* skips from one "cold" to the next), misreadings of a predecessor's hand (N and Q misread L in different ways, which Joey's comments note), and corrections. The facsimile beside the transcription lets a reader see *why* a copyist wrote "mere swimming" for "nose running". This ties to Sofie Moors's research on how form shapes material transmission, and to Mike Kestemont's work on how cultural information survives or disappears.

A fourth, optional claim fits the survivorship interest of Moors's "Less is More?" project: **what if only some witnesses survived?** A slider removes witnesses and recomputes how much of the reconstructed text remains secure. This is the most ambitious feature (see tier C) and the one I would drop first.

The reflection (deliverable C) must be written and owned by you. I will draft the technical sections of it only if you ask, and the AI statement will be accurate (§10).

## 3. How I read your blackboard

| Blackboard | My reading | Where it lands |
|---|---|---|
| Landing page with a tree, leaves labelled A–E, "clickable" | Stemma as the entry point; each leaf opens a witness | Landing page |
| Real / Recon toggle under the tree, double arrow | Switch between extant witnesses and reconstructed ancestors (revised reading) | Landing page |
| Page B, "Philobiblon" with a fan to A B C D E | Work-level page: the text and its witnesses fanning out from it | Work page |
| "child, parent, move" | Navigation from a witness to its source and its copies | Witness page |
| About (and "typology") | Project introduction and the error typology | About / Method |
| Image on the left, transcription on the right, highlight arrows both ways | Facsimile and transcription linked line by line; hovering one highlights the other | Witness page |
| "line members" | Line numbers or members of a line (the words in it) | Witness page |
| Export | Download the witness as TEI-XML, JSON or plain text | Witness page |
| Credit line | Citation and credit statement at the foot | Footer of every page |
| Filters: recto/verso, sigla, sentences | Facet filters across the corpus | Browse / search |
| (notes) vs reconstruct | Toggle between editorial notes and the reconstructed text | Witness and text views |
| Synoptic, grid | Witnesses × sentences or variation units | Synopsis page |
| License (CC-BY) | CC BY 4.0 for our data and text | Footer and README |

Two items I could not read with confidence (top left of the witness page, and a word after "abstract"). I list them under questions.

## 4. Constraints and how I meet them

**GitHub Pages limits.** Published sites should stay under about 1 GB, the repository under about 1 GB, a single file under 100 MB, and soft bandwidth is 100 GB/month. A build must finish in 10 minutes. There is no server, so no database and no server-side search.

My budget is far below those limits:

| Asset | Size |
|---|---|
| Original scans (35 JPEG, 1137×1600) | 8.4 MB |
| Derived deep-zoom tiles or high-resolution WebP | about 25 MB |
| Text data as JSON (18 witnesses, apparatus, stemmata) | under 2 MB |
| JS and CSS (vendored, no framework) | under 400 KB |
| Self-hosted fonts (woff2, subsetted) | under 600 KB |
| **Target total** | **under 40 MB; hard ceiling 100 MB** |

Consequences for the design: everything is static, search runs in the browser over a precomputed index, and the stemma, synopsis and variant views are drawn client-side from JSON. Originals stay in the repo for Zenodo; the site serves the derivatives.

**Print test.** Something essential must disappear on paper. Mine: image-to-line linking and zoom, the real/reconstructed toggle, the evidence overlay on the stemma, the synopsis filters, witness removal, search and export. §9 checks this explicitly and §10 describes the paper comparison I will include in the reflection.

**Browser support.** Current desktop browsers; phones need not be perfect, though I will keep the layout usable.

**"Built by your own code."** A Python build pipeline generates the site from the encoded data. No site generator I did not write, apart from small vendored libraries (§6).

## 5. Data model and pipeline (deliverable A)

```
data/
  raw/scans/            original JPEGs, one per side (A_r.jpg ...)
  raw/joey/             Joey's apparatus XML and stemma files, with their licence and provenance
  raw/scribe-cards/     real copying relations (see questions)
  transcription/        line-level transcription per witness (PAGE-XML or ALTO from HTR, corrected)
  tei/                  one TEI file per witness + a master apparatus file
  derived/              JSON for the site, tiles, indices (generated, reproducible)
scripts/
  01_prepare_images.py  crop, normalise, make tiles and WebP
  02_import_htr.py      HTR output to line records with coordinates
  03_measure_cer.py     character error rate before/after correction
  04_encode_tei.py      lines + corrections + variants to TEI
  05_collate.py         align witnesses, validate against Joey's apparatus
  06_stemma.py          load real and inferred trees, compute distances
  07_build_site.py      JSON and HTML out
site/                   templates, CSS, JS (source)
docs/                   built output deployed to Pages (or built by Actions)
reflection/             LaTeX (DTA template) + PDF
ai-use.md  README.md  DATA_README.md  LICENSE  CITATION.cff  .zenodo.json
```

**Encoding choices.** TEI P5. Each witness gets `<surface>` per side with `<zone>` per line (coordinates), `<line>` or `<lb>`, `<del>` for the single-line strike-throughs, `<add>` and `<unclear>` as needed, and `@hand` for first hand and corrector. The master apparatus uses `<app>`/`<rdg>`/`<witDetail>` as in Joey's file, which keeps it interoperable with his tools and the stemma software. I will validate against his apparatus: the variants I derive from the transcriptions should agree with his 131 units, and any difference goes in a visible "discrepancy" log. That is a result in itself, since it measures his collation against fresh transcriptions.

**Where the line-level text comes from.** This is the largest open dependency (question 3). Joey's apparatus has variants but no line breaks, so the image-to-line linking needs line transcriptions with coordinates. Options, best first:
1. Your class-4 HTR output and class-5 encoding, if you have them.
2. A shared class HTR output on Blackboard or in the class repositories.
3. I run a model for line segmentation and recognition (Kraken or a vision model) on the 35 scans. You said HTR is boring, so I keep your hand work small: **you type out two or three pages as ground truth** (the one thing the assignment says the graders want measured), I report CER before and after correction, and pages nobody has proofread are marked as unchecked in the edition. Joey's apparatus gives a second, independent check, because every transcribed word can be compared with his readings. W, your own copy, you transcribe yourself: it is the witness the argument rests on.

**Placing W.** Collate W's text against the reconstructed archetype to get its variants. Rerun Joey's stemma procedure (his `run_analysis` script and the stemma software, if it can be obtained) with W added, and also run a transparent fallback in Python: for each W variant, list which witnesses share it, then score candidate positions by shared and conflicting variants. Report both, and show where they agree.

## 6. Site architecture (deliverable B)

**Stack.** Static HTML, CSS and vanilla JavaScript (ES modules). Vendored: OpenSeadragon (zoom), D3 modules (tree and synopsis drawing), MiniSearch or Lunr (search), a small diff routine. No framework and no runtime fetches from third-party servers. Deployed by a GitHub Actions workflow that runs the Python build and publishes to Pages.

**Pages and routes (hash-free, plain files):**

| Route | Content |
|---|---|
| `/` | Landing: illustrated stemma, REAL / RECONSTRUCTED toggle, a one-paragraph statement of the argument, entry points |
| `/text/` | The work: base text, reconstructed text, notes vs reconstruction toggle, sentence filter |
| `/witness/K/` | Facsimile (recto/verso tabs) beside transcription; line-linked highlighting; first-hand/corrector switch; parent and children links; export; per-witness facts |
| `/synopsis/` | Grid of witnesses × sentences (or units), colour by agreement with the reconstructed text, filters by type, hand and weight |
| `/variants/` | Variant explorer: choose a unit, see readings, carriers, tree overlay |
| `/compare/` | Two witnesses side by side with word-level diff |
| `/method/` | Pipeline, encoding, typology, CER numbers, how to read the stemma |
| `/about/` | The project, the teachers' course, credits, rights, AI statement |
| `/search/` | Full-text and facet search |
| `/cite/` | How to cite; DOI from Zenodo |

**Interactions at the centre of the design:**
- *Line linking.* Hover or select a line in the transcription and its zone is outlined on the image; hover the image and the text responds. Keyboard accessible.
- *Evidence overlay.* Select a variant and the stemma lights up the witnesses that carry it; select a branch and the page lists the variants that support it.
- *Parent / child.* On a witness page, "copied from" and "copied by" links follow the real tree, with the inferred relation shown beside them when it differs.
- *Honest uncertainty.* Anything produced by a model and not checked carries a visible mark.

**Accessibility.** Semantic landmarks, visible focus, text alternatives for scans (the transcription), colour never the only carrier of meaning, contrast of at least AA, reduced-motion respected.

## 7. Visual design

The audience is scholars and future students: older, serious, reading for long stretches. The design follows the Huygens *Vincent van Gogh: The Letters* edition in structure, and does not copy its look.

What I take from the Van Gogh edition (to be checked once more by opening the live site in the built-in browser before I build): a reading page that sets a facsimile, a text and notes in parallel; clear choices between versions of the text; annotations anchored to the passage they explain; and an apparatus-like sobriety. Its newer interface is built on Textannoviz, an open tool from the same Dutch institute, and its source files are published for reuse, which agrees with this project's open-data stance.

- **Type.** EB Garamond (SIL OFL, self-hosted, subsetted) for text, with true small caps for headings, sigla and navigation (`font-variant-caps: all-small-caps`). A monospace face only for XML snippets. Old-style figures in running prose. Joey's own slides use an EB Garamond small-caps set, so it also fits his teaching materials.
- **Colour.** Paper `#F6F1E7`, ink `#1E1B16`, one accent of oxblood `#7B2D26` for links and the selected state, a muted blue-grey `#4A5A6A` for secondary information, and a single ochre `#B08A3E` for highlight. The scans are blue ink on white; the page frames them without competing.
- **Layout.** A reading column at about 68 characters, hairline rules, generous margins, running heads, folio-style page labels, restrained shadows. No gradients, no rounded-card dashboards.
- **Landing page.** A line-drawn tree (SVG) with sigla as leaves, in the manner of a stemma codicum, not a software diagram. A short, direct statement of what the edition claims. Under it, the real/reconstructed toggle.
- **Dark mode.** Optional, only after everything else works.

## 8. Phases, with commit points

Each numbered item ends in a commit and a push. I will name commits in the imperative and keep them small.

| Phase | Work | Output |
|---|---|---|
| 0 | Repository, licence, README skeleton, CI for Pages, `ai-use.md` started | Empty site live on Pages |
| 1 | Ingest Joey's apparatus and stemmata; image derivatives; parse trees; data README | `derived/` JSON, reproducible with one command |
| 2 | Line-level transcription (route per §5), ground-truth sample, CER | TEI per witness, `03_measure_cer` report |
| 3 | Real tree from scribe cards; comparison with inferred trees | Stemma data, distance metrics |
| 4 | Design system: fonts, tokens, layout shell, About, Method | Static shell with real content |
| 5 | Witness page with linked facsimile and transcription | The core reading experience |
| 6 | Landing stemma, toggle, parent/child navigation | The entry point from your blackboard |
| 7 | Synopsis, variant explorer, compare, search, filters | The analytical views |
| 8 | Export, citation, credit line, licence, cite page | Reuse and credit |
| 9 | Print-test audit, accessibility pass, performance and size audit, cross-browser check | Verified edition |
| 10 | Zenodo release (after 17 Dec class), `CITATION.cff`, `.zenodo.json`, v1.0 tag | DOI |
| 11 | Reflection scaffold in LaTeX (DTA template): outline, figures, method numbers | Draft for you to write |

**Priority tiers.** If time runs short I cut from the bottom.

- **A, required:** phases 0–6, 8, 9 and the pieces of 7 that carry the thesis (synopsis, variant explorer).
- **B, strong:** compare view, search, witness-level filters, typology explorer.
- **C, ambitious:** witness-removal survivorship simulation, animated copying chain, dark mode.

## 9. Verification

- Build is reproducible from a clean clone with `make all`.
- Every figure shown in the edition (CER, counts, distances) comes from a script, not typed by hand.
- Variant data derived from transcriptions is checked against Joey's apparatus and discrepancies are listed.
- Link checker and HTML validator in CI. Size check fails the build above 100 MB.
- Manual browser checks in the in-app browser, at desktop sizes and a narrow width.
- Print test, run for real: print each page type to PDF and list what disappears.

## 10. Rights, ethics and AI

- **Text.** Richard de Bury died in 1345 and Thomas's translation is from 1888, both public domain. I will confirm the exact edition and its source text.
- **Images.** The scans are of students' own handwriting, made for a class exercise. The slides say the copies appear in the edition *without names* and that a student who objects should write to the teachers. I will publish sigla only, never names, and ask you to confirm that classmates have been given the chance to opt out. Handwriting can be personal data, so the plan keeps names out of file names, metadata and commit history.
- **Joey's data.** CC BY 4.0, credited on every page that uses it and in `DATA_README.md`. I will also ask whether he is content to be named as a contributor, since I am extending his analysis.
- **Our licence.** CC BY 4.0 for text and data (as your blackboard says), and MIT for code. Fonts and libraries keep their own licences, listed in a `THIRD_PARTY.md`.
- **AI use.** I keep a dated log in `ai-use.md`: what a model did (code, structure, drafts, any HTR), what you checked, and what remains unchecked. The assignment asks for this to be specific. The site and reflection will say so, and the argument will be written by you.

## 11. Risks

| Risk | Mitigation |
|---|---|
| No line-level HTR available | Route 3 in §5; scope CER measurement to a sample |
| Scribe cards unavailable (confirmed) | Thesis does not depend on a true tree; no claim in the edition says which copy came from which person |
| Stemma software cannot be run | Use Joey's published outputs for the 18 witnesses and my Python scoring for W, labelled as a different method |
| W's scans not yet in the project | Need both sides of W as images, plus a note on its prescribed mutations, if you may share those |
| Over-building features, thin argument | Tiers in §8; the thesis in §2 is reviewed before phase 5 |
| Classmates object to publication | Remove their witness; the pipeline rebuilds without it |
| Page weight | Budget in §4, enforced in CI |

---

## Questions for you (round 2)

Answered so far: scribe cards are not available; HTR is not something you want to do by hand; the repository goes under the account `mikekestemont`; you are witness W.

1. **W's scans.** Please put both sides of W (recto and verso) into the project folder. May the edition show W as "W" next to the others, since it is the blind-test witness?
2. **Sign-off on the revised thesis (v2).** Extant versus reconstructed, and W placed blind. Yes, or a different emphasis?
3. **Ground truth.** Are you willing to type two or three pages by hand, plus W? It is about an hour and it gives the CER the assignment asks for.
4. **Blackboard.** The top-left box on the witness page and the word after "abstract" (it looks like "rel / ndo"), still unread.
5. **Proposal.** Did the 26 November proposal name this object?
6. **Scaffolding.** Shall I prepare the LaTeX reflection outline and Zenodo metadata, with the argument itself left to you?
7. **Repository name.** I propose `class-tradition-edition`, public (Pages needs it).
