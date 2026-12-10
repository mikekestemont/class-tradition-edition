# Record of AI use

Tool: Claude Code (Anthropic), model Claude Sonnet 5.5, run inside this repository on the editor's computer. Dates are 2026.

| Date | What the model did | What the editor did / what has been checked |
|---|---|---|
| 10 Dec | Read the assignment, the class-1 slides, the blackboard photo and Joey McCollum's lecture repository; searched the web for the teachers' research interests and the Van Gogh Letters edition. | Supplied the materials; decided what to prioritise. |
| 10 Dec | **Proposed the argument** (a stemma as a claim built from errors; extant versus reconstructed witnesses; a blind test for the editor's own copy W) and wrote `implementation_plan.md`. The thesis in the first draft was the model's proposal, revised after the editor said the scribe cards were unavailable. | Approved the plan after reading it. The argument still has to be the editor's own; the reflection will say how far it is. |
| 10 Dec | Wrote the scripts in `scripts/`, the generated site (HTML, CSS, JavaScript), the workflow, and the data and documentation files. | Not yet reviewed line by line by the editor. |
| 10 Dec | Rebuilt per-witness texts from Joey McCollum's apparatus and checked by script that each witness resolves to one reading per unit. | The script's checks passed except for the cases the Method page lists. No manual comparison against the scans has been done yet. |

## Not yet checked by a human
- That each witness's text, rebuilt from the apparatus, matches what is written on its scan.
- The reconstructed node readings (derived by majority where the software output could not be matched).
- The Method and About prose.

| 10 Dec | **Read the handwriting.** Six Claude Sonnet 5.5 sub-agents transcribed all 35 sides line by line from numbered overlay images (`data/work/overlays/`, made by `scripts/06_detect_lines.py`), each instructed not to read any collation or derived data (I checked their tool logs: they read only the overlays, the scans and their own crops). Output: `data/transcription/*.json`. `scripts/07_check_transcription.py` compared each witness's reading with the collation text: figures in `data/derived/transcription_report.json` (mean about 2%). | **Not yet proofread by a person.** The editor has not typed a ground-truth sample, so there is no human-measured error rate. |

## Not yet checked by a human (continued)
- The line-by-line readings (struck and inserted words especially: the agents report several of them as guesses; see the `notes` field in each file).
- That each line sits in the right box on the scan (checked by eye on eight sides, numerically on all).

## Limits of the CER reported
It is agreement with the collation, which was made from the same scans. A reading that matches the collation can share its mistake, and a reading that differs may be the better one.

| 10 Dec | **Copy W.** The editor's own sheet (W) is not in Joey McCollum's collation. One Claude Sonnet 5.5 sub-agent read both sides line by line from the overlay image and the scan (`data/transcription/W_r.json`, `W_v.json`); it was told not to read anything else in the project. Its logs show it opened only the W files, the overlays and its own crops, and listed the folder data/transcription (file names only). I (the main model) then wrote `scripts/08_place_w.py`, which aligns W's words to ω, reads off W's reading at each variation unit and compares it with each copy and each reconstructed ancestor (2,000 resamplings). | **Not proofread by a person.** A misread letter can move a unit from one reading to another. No character error rate exists for W, because there is no collation to compare with. The editor then stated (10 Dec) that W was copied directly from the original model: the placement (β branch, 86%) missed, and the site says so. |
