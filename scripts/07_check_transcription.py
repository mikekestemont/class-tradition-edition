#!/usr/bin/env python3
"""Check the model-read line transcriptions against the collation and prepare them for the site.

Input : data/transcription/{side}.json   (line texts read from the scans; markup [-struck-], [+inserted+], [?])
        data/derived/bands/{side}.json   (line bands found by 06_detect_lines.py)
        data/derived/apparatus.json      (text of each witness rebuilt from McCollum's apparatus)
Output: data/derived/transcription_report.json   per-witness and per-side character error rates
        site/data/lines.json                      lines and band coordinates for the viewer

The character error rate (CER) is the edit distance between the model's reading and the collation's text of the
same witness, over the length of the collation text, after lower-casing and removing punctuation. It measures
agreement with the collation, not correctness against the scan: the collation was made by hand from the same
scans, but it may contain its own errors, and the model's reading keeps slips the collation normalises.
A side is linked to the facsimile only when its CER is at or below THRESH and its lines add up.
"""
import json, re
from pathlib import Path
from rapidfuzz.distance import Levenshtein

ROOT = Path(__file__).resolve().parent.parent
THRESH = 0.12
MIN_R = None   # the ink-length correlation is reported but does not gate: on ruled paper the rules add ink to every band
app = json.load(open(ROOT / "data/derived/apparatus.json"))


def norm(t):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", t.lower())).strip()


def layers(text):
    """'[-struck-]' kept in the first-hand reading and dropped from the corrected; '[+added+]' the other way round."""
    first = re.sub(r"\[\+.*?\+\]", " ", text); first = re.sub(r"\[-(.*?)-\]", r"\1", first)
    final = re.sub(r"\[-.*?-\]", " ", text); final = re.sub(r"\[\+(.*?)\+\]", r"\1", final)
    return first.replace("[?]", " "), final.replace("[?]", " ")


def ref_text(w, layer):
    return " ".join(s["text"] for s in app["texts"][w][layer])


def load_tr(w, s):
    """Read one side's file. Three files put their notes in the 'unbanded' field; move them to 'notes'."""
    tr = json.load(open(ROOT / f"data/transcription/{w}_{s}.json"))
    if not isinstance(tr.get("unbanded", []), list):
        tr["notes"] = (tr.get("notes", "") + " " + str(tr["unbanded"])).strip(); tr["unbanded"] = []
    tr["unbanded"] = [u for u in tr.get("unbanded", []) if isinstance(u, dict)]
    return tr


report, lines_out = {"threshold": THRESH, "witnesses": {}, "sides": {}}, {}
for w in app["witnesses"]:
    sides = [s for s in ("r", "v") if (ROOT / f"data/transcription/{w}_{s}.json").exists()]
    if not sides:
        continue
    items = []   # (side, band, text, kind)
    for s in sides:
        tr = load_tr(w, s)
        un = {}
        for u in tr.get("unbanded", []):
            un.setdefault(u["after_band"], []).append(u["text"])
        for t in un.get(0, []):
            items.append((s, None, t))
        for ln in tr["lines"]:
            if ln["text"].strip():
                items.append((s, ln["band"], ln["text"]))
            for t in un.get(ln["band"], []):
                items.append((s, None, t))
    for s_, band_, _t in items:
        if band_ is not None:
            ids = {b["id"] for b in json.load(open(ROOT / f"data/derived/bands/{w}_{s_}.json"))["bands"]}
            assert band_ in ids, f"{w}_{s_}: band {band_} carries text but the detector no longer finds it; rerun the readings"
    best = None
    for layer_name, which in (("first", 0), ("corr", 1)):
        if layer_name == "first" and w not in app["correctors"]:
            continue
        ref = norm(ref_text(w, layer_name))
        pieces = [norm(re.sub(r"\{(?:siglum|[A-Z])\}", " ", layers(t)[which])) for _, _, t in items]
        if not app["texts"][w][layer_name][0]["text"].strip():   # heading not recorded in the collation (V): leave those lines out of the count
            k = next((i for i, p in enumerate(pieces) if p.startswith("you may")), 0)
            pieces = [""] * k + pieces[k:]
            report.setdefault("heading_excluded", []).append(w)
        model = " ".join(p for p in pieces if p)
        ops = Levenshtein.editops(model, ref)
        cer = len(ops) / max(1, len(ref))
        if best is None or cer < best[0]:
            best = (cer, layer_name, ref, model, ops, pieces)
    cer, layer_name, ref, model, ops, pieces = best
    # per-line error counts: attribute each edit operation to the line that contains its source position
    starts, pos = [], 0
    for p in pieces:
        if not p:
            starts.append((pos, pos)); continue
        starts.append((pos, pos + len(p))); pos += len(p) + 1
    err = [0] * len(pieces)
    for op in ops:
        for k, (a, b) in enumerate(starts):
            if a <= op.src_pos <= b and (b > a):
                err[k] += 1; break
    per_side = {}
    for (s, band, _), p, e in zip(items, pieces, err):
        d = per_side.setdefault(s, [0, 0]); d[0] += e; d[1] += len(p)
    report["witnesses"][w] = {"cer": round(cer, 4), "layer": layer_name, "ref_chars": len(ref), "model_chars": len(model)}
    for s in sides:
        e, n = per_side.get(s, [0, 0])
        sc = e / n if n else None
        report["sides"][f"{w}_{s}"] = {"cer": None if sc is None else round(sc, 4), "lines": sum(1 for it in items if it[0] == s)}
    # site lines
    for s in sides:
        bands = {b["id"]: b for b in json.load(open(ROOT / f"data/derived/bands/{w}_{s}.json"))["bands"]}
        meta = json.load(open(ROOT / f"data/derived/bands/{w}_{s}.json"))
        tr = load_tr(w, s)
        out = []
        k = 0
        for (sd, band, text), p, e in zip(items, pieces, err):
            if sd != s: continue
            b = bands.get(band)
            out.append({"band": band, "text": re.sub(r"\{(?:siglum|[A-Z])\}", "⟨" + w + "⟩", text), "y0": b["y0"] if b else None, "y1": b["y1"] if b else None,
                        "x0": b["x0"] if b else None, "x1": b["x1"] if b else None, "err": e, "n": len(p)})
        sc = report["sides"][f"{w}_{s}"]["cer"]
        # Independent check on which band each line was assigned to: the ink in a band should grow with the length of its line.
        pairs = [(bands[o["band"]]["ink"], o["n"]) for o in out if o["band"] in bands and o["n"] > 3]
        r = None
        if len(pairs) >= 3:
            xs, ys = zip(*pairs); mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
            num = sum((a - mx) * (b - my) for a, b in pairs)
            den = (sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys)) ** .5
            r = num / den if den else None
        report["sides"][f"{w}_{s}"]["ink_length_r"] = None if r is None else round(r, 3)
        linked = sc is not None and sc <= THRESH
        lines_out[f"{w}_{s}"] = {"w": meta["width"], "h": meta["height"], "cer": sc, "linked": linked,
                                  "layer": layer_name, "lines": out}
        report["sides"][f"{w}_{s}"]["linked"] = linked
json.dump(report, open(ROOT / "data/derived/transcription_report.json", "w"), indent=1)
json.dump(lines_out, open(ROOT / "site/data/lines.json", "w"), ensure_ascii=False, separators=(",", ":"))
if report["witnesses"]:
    cers = [v["cer"] for v in report["witnesses"].values()]
    print(f"{len(cers)} witnesses; mean CER {sum(cers)/len(cers):.3f}")
    for w, v in report["witnesses"].items(): print(w, v["cer"], v["layer"])
    print({k: v.get("ink_length_r") for k, v in report["sides"].items()})
    print("linked sides:", sum(1 for s in report["sides"].values() if s["linked"]), "of", len(report["sides"]))
