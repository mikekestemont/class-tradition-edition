#!/usr/bin/env python3
"""Import Joey McCollum's TEI critical apparatus and derive per-witness texts.

Input : data/raw/joey/xml/class_tradition_apparatus_jjmccollum.xml  (CC BY 4.0)
Output: data/derived/apparatus.json

What this does
--------------
* Repairs one tag mismatch in the source (a <witDetail> closed by </rdg>, near
  line 409). The repair is recorded in the output under "source_repairs".
* Flattens each <app> into a unit with readings, witness lists, type
  (om / defective / subreading / ambiguous / lac), weight class and the editor's comments.
* Rebuilds the full text of every witness, in two layers:
    first hand  (readings carrying #X or #X*)
    corrected   (readings carrying #X or #XC)
  Merged "umbrella" units (those whose readings only contain <ref>) are not read
  directly; the finer units they point to are, so every word is counted once.
* Asserts that every witness resolves to exactly one reading (or a recorded
  lacuna / ambiguity) at every unit. Violations are reported, not hidden.
"""
import json, re, sys, collections
from pathlib import Path
from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data/raw/joey/xml/class_tradition_apparatus_jjmccollum.xml"
OUT = ROOT / "data/derived/apparatus.json"
TEI = "{http://www.tei-c.org/ns/1.0}"
XML = "{http://www.w3.org/XML/1998/namespace}"

raw = SRC.read_text(encoding="utf-8")
repairs = []
fixed = re.sub(
    r'(<witDetail n="W2/3-1"[^>]*>.*?)</rdg>',
    lambda m: m.group(1) + "</witDetail>", raw, count=1, flags=re.S)
if fixed != raw:
    repairs.append("witDetail W2/3-1 (app for 'from its wonted/wanted closing') was closed by </rdg>; changed to </witDetail>.")
root = etree.fromstring(fixed.encode("utf-8"))


def itertext_clean(el):
    """Text of a reading, with <unclear>/<gap>/<space> rendered as editorial marks."""
    out = []
    def walk(e):
        if e.text: out.append(e.text)
        for c in e:
            tag = etree.QName(c).localname
            if tag == "gap":
                out.append("[…]")
            elif tag == "space":
                out.append(" ")
            elif tag == "choice":
                alts = ["".join(u.itertext()) for u in c]
                out.append("[" + "/".join(alts) + "]")
            elif tag == "ref":
                pass
            elif tag == "unclear":
                out.append("".join(c.itertext()))
            else:
                walk(c)
            if c.tail: out.append(c.tail)
    walk(el)
    return re.sub(r"\s+", " ", "".join(out)).strip()


def parse_wits(s):
    """'#A #V* #KC' -> [(siglum, layer)], layer in {'both','first','corr'}"""
    res = []
    for tok in (s or "").split():
        tok = tok.lstrip("#")
        if tok.endswith("*"):
            res.append((tok[:-1], "first"))
        elif len(tok) == 2 and tok.endswith("C") and tok[0].isalpha():
            res.append((tok[0], "corr"))
        else:
            res.append((tok, "both"))
    return res


witnesses = []
for w in root.iter(TEI + "witness"):
    sig = w.get(XML + "id")
    if w.get("type") != "corrector":
        witnesses.append(sig)

weights = {}
for ip in root.iter(TEI + "interp"):
    cert = ip.find(TEI + "certainty")
    weights[ip.get(XML + "id")] = {
        "description": " ".join("".join(ip.find(TEI + "p").itertext()).split()),
        "weight": int(cert.get("degree")),
    }

units, sentences = [], []
unit_index = {}
texts = {w: {"first": [], "corr": []} for w in witnesses}
problems = []
discrepancies = []


def comment_before(el):
    """Editor's comments (XML comments) immediately preceding or following an app."""
    out = []
    p = el.getprevious()
    while p is not None and isinstance(p, etree._Comment):
        out.insert(0, " ".join(p.text.split()))
        p = p.getprevious()
    n = el.getnext()
    while n is not None and isinstance(n, etree._Comment):
        out.append(" ".join(n.text.split()))
        n = n.getnext()
    return [c.replace("JJM:", "").strip() for c in out]


for s in root.iter(TEI + "s"):
    sid = s.get("n")
    sent = {"id": sid, "units": []}
    # sequence of items: ("text", str) or ("unit", id)
    seq = []
    if s.text and s.text.strip():
        seq.append(("text", " ".join(s.text.split())))
    for child in s:
        if isinstance(child, etree._Comment):
            if child.tail and child.tail.strip():
                seq.append(("text", " ".join(child.tail.split())))
            continue
        if etree.QName(child).localname == "app":
            uid = child.get(XML + "id")
            readings, details, umbrella = [], [], False
            for r in child:
                if not isinstance(r.tag, str):
                    continue
                tag = etree.QName(r).localname
                if tag == "rdg":
                    if r.find(TEI + "ref") is not None and not "".join(
                            t for t in r.itertext() if t.strip() and not t.strip().startswith("[app")):
                        umbrella = True
                    readings.append({
                        "n": r.get("n"), "type": r.get("type") or "main",
                        "text": itertext_clean(r),
                        "wits": [{"w": a, "layer": l} for a, l in parse_wits(r.get("wit"))],
                        "refs": [x.get("target").lstrip("#") for x in r.iter(TEI + "ref")],
                    })
                elif tag == "witDetail":
                    details.append({
                        "n": r.get("n"), "type": r.get("type"),
                        "text": itertext_clean(r),
                        "wits": [{"w": a, "layer": l} for a, l in parse_wits(r.get("wit"))],
                        "target": (r.get("target") or "").split(),
                    })
            weight_id = (child.get("ana") or "").lstrip("#")
            unit = {
                "id": uid, "sentence": sid, "umbrella": umbrella,
                "class": weight_id, "weight": weights.get(weight_id, {}).get("weight"),
                "readings": readings, "details": details,
                "comments": comment_before(child),
            }
            units.append(unit); unit_index[uid] = unit
            sent["units"].append(uid)
            if not umbrella:
                seq.append(("unit", uid))
        if child.tail and child.tail.strip():
            seq.append(("text", " ".join(child.tail.split())))
    sent["seq"] = seq
    sentences.append(sent)

# --- resolve each witness at each unit ---------------------------------------
def resolve(unit, w, layer):
    """Return (kind, text, reading_n). kind: ok | om | lac | ambiguous | missing"""
    hits = []
    for r in unit["readings"]:
        for x in r["wits"]:
            if x["w"] != w: continue
            if x["layer"] == "both" or x["layer"] == layer:
                hits.append(r)
    if len(hits) == 1:
        r = hits[0]
        return ("om" if r["type"] == "om" else "ok"), r["text"], r["n"]
    if len(hits) > 1:
        spec = [h for h in hits if h["type"] != "main"]
        if len(spec) == 1:   # source lists the witness under a main and a defective reading: take the defective one
            discrepancies.append(f"{unit['id']}: {w} ({layer}) is listed under reading {','.join(h['n'] for h in hits)}; resolved to the {spec[0]['type']} reading {spec[0]['n']}.")
            return "ok", spec[0]["text"], spec[0]["n"]
        return "conflict", " | ".join(h["text"] for h in hits), ",".join(h["n"] for h in hits)
    for d in unit["details"]:
        for x in d["wits"]:
            if x["w"] == w and (x["layer"] in ("both", layer)):
                if d["type"] == "lac":
                    return "lac", "", None
                return "ambiguous", d["text"], "/".join(d["target"])
    return "missing", "", None


per_unit = collections.defaultdict(dict)   # uid -> w -> layer -> (kind,text,n)
for sent in sentences:
    for u in sent["units"]:
        unit = unit_index[u]
        if unit["umbrella"]:
            continue
        for w in witnesses:
            for layer in ("first", "corr"):
                per_unit[u].setdefault(w, {})[layer] = resolve(unit, w, layer)

# Units covered only by an umbrella reading with an 'om' (witness skipped the whole span)
for u, unit in unit_index.items():
    if unit["umbrella"]:
        continue

stats = collections.Counter()
for sent in sentences:
    for w in witnesses:
        for layer in ("first", "corr"):
            parts, marks = [], []
            for kind, val in sent["seq"]:
                if kind == "text":
                    parts.append(val)
                else:
                    k, t, n = per_unit[val][w][layer]
                    stats[k] += 1
                    if k == "missing":
                        # Absence from every list inside a unit under an umbrella 'om' is intended.
                        omitted = False
                        for uu in sent["units"]:
                            um = unit_index[uu]
                            if um["umbrella"]:
                                for r in um["readings"]:
                                    if r["type"] == "om" and any(x["w"] == w for x in r["wits"]) and val in "".join(
                                            [x for rr in um["readings"] for x in rr["refs"]]):
                                        omitted = True
                        if omitted:
                            stats["om-by-umbrella"] += 1
                            continue
                        stats["unrecorded"] += 1
                        key = f"{w}: not recorded at {val} (witness listed under no reading and no lacuna)"
                        if layer == "first" and key not in discrepancies:
                            discrepancies.append(key)
                        continue
                    if k == "conflict":
                        problems.append(f"{w}/{layer}: conflicting readings at {val}: {t}")
                    if t:
                        parts.append(t)
            texts[w][layer].append({"s": sent["id"], "text": " ".join(" ".join(parts).split())})

OUT.parent.mkdir(parents=True, exist_ok=True)
json.dump({
    "source": "Joey McCollum, class_tradition_apparatus_jjmccollum.xml, CC BY 4.0, https://github.com/jjmccollum/text-as-data-2026-lecture",
    "source_repairs": repairs,
    "witnesses": witnesses,
    "correctors": sorted({x["w"] for u in units for r in u["readings"] for x in r["wits"] if x["layer"] == "corr"}),
    "weights": weights,
    "sentences": [{"id": s["id"], "units": s["units"], "seq": s["seq"]} for s in sentences],
    "units": units,
    "texts": texts,
    "resolution_stats": dict(stats),
    "problems": problems,
    "source_discrepancies": discrepancies,
}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len(units)} units ({sum(u['umbrella'] for u in units)} umbrella), {len(sentences)} sentences, {len(witnesses)} witnesses")
print("resolution:", dict(stats))
print("problems:", len(problems)); print("discrepancies:", len(discrepancies))
for p in problems[:25]: print("  ", p)
