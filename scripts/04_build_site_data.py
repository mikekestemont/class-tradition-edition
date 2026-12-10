#!/usr/bin/env python3
"""Turn the derived apparatus and stemma data into the JSON the site loads.

Output: site/data/corpus.json (everything the interactive views need, ~1 MB)
        site/data/search.json is not needed: search runs over corpus.json in the browser.

Per witness we keep two layers (first hand, corrected) as lists of segments
[text, unit_id|0, flag]:
  flag 0  same reading as the reconstructed archetype (ω)
  1       differs from ω
  2       omitted (the witness has nothing here)
  3       lacuna (not legible or not on the scan)
  4       ambiguous (the edition cannot decide between readings) or not recorded
"""
import json, re, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
app = json.load(open(ROOT / "data/derived/apparatus.json"))
stm = json.load(open(ROOT / "data/derived/stemma.json"))
scans = json.load(open(ROOT / "data/derived/scans.json"))
OUT = ROOT / "site/data"; OUT.mkdir(parents=True, exist_ok=True)

W = app["witnesses"]
N = stm["nodes"]
units = {u["id"]: u for u in app["units"]}
omega = stm["node_readings"]["ω"]
norm = lambda t: re.sub(r"\s+", " ", (t or "").lower()).strip()


def resolve(u, w, layer):
    hits = []
    for r in u["readings"]:
        for x in r["wits"]:
            if x["w"] == w and x["layer"] in ("both", layer):
                hits.append(r)
    if len(hits) > 1:
        spec = [h for h in hits if h["type"] != "main"]
        if len(spec) == 1:
            hits = spec
    if len(hits) == 1:
        r = hits[0]
        return ("om" if r["type"] == "om" else "ok"), r["text"], r["n"], r["type"]
    for d in u["details"]:
        for x in d["wits"]:
            if x["w"] == w and x["layer"] in ("both", layer):
                if d["type"] == "lac":
                    return "lac", "", None, "lac"
                return "amb", d["text"], "/".join(d["target"]), "ambiguous"
    return "none", "", None, "none"


def umbrella_omits(sent, uid, w):
    for u in (units[x] for x in sent["units"]):
        if u["umbrella"]:
            refs = [t for r in u["readings"] for t in r["refs"]]
            for r in u["readings"]:
                if r["type"] == "om" and any(x["w"] == w for x in r["wits"]) and (uid in refs):
                    return True
    return False


def segments(w, layer):
    out = []
    for sent in app["sentences"]:
        segs = []
        for kind, val in sent["seq"]:
            if kind == "text":
                segs.append([val, 0, 0])
                continue
            u = units[val]
            k, t, n, ty = resolve(u, w, layer)
            if k == "none" and umbrella_omits(sent, val, w):
                k = "om"
            om = omega[val]["t"]
            if k == "ok":
                segs.append([t, val, 0 if norm(t) == norm(om) else 1])
            elif k == "om":
                segs.append(["", val, 2])
            elif k == "lac":
                segs.append(["", val, 3])
            else:
                segs.append([t, val, 4])
        out.append({"s": sent["id"], "seg": segs})
    return out


# order of witnesses: depth-first through the final stemma, so clades sit together
order = []
def dfs(i):
    if N[i]["kind"] == "extant" and i not in order:
        order.append(i)
    for c in N[i]["children"]:
        dfs(c)
dfs("Ω")
order = [w for w in order if w in W] + [w for w in W if w not in order]

# cell table: unit -> witness -> {n, t, k, f(first hand, if different)}
cells = {}
for uid, u in units.items():
    if u["umbrella"]:
        continue
    row = {}
    for w in W:
        k, t, n, ty = resolve(u, w, "corr")
        k1, t1, n1, ty1 = resolve(u, w, "first")
        if k == "none" and any(s for s in app["sentences"] if uid in s["units"] and umbrella_omits(s, uid, w)):
            k, t, n, ty = "om", "", None, "om"
        cell = {"k": k, "t": t, "n": n, "y": ty}
        if (k1, t1) != (k, t):
            cell["f"] = {"k": k1, "t": t1, "n": n1}
        row[w] = cell
    cells[uid] = row

# parent readings, to find each witness's own variants ("errors against its exemplar")
def node_text_at(i, uid):
    if N[i]["kind"] == "extant":
        c = cells[uid][i]
        return c["t"] if c["k"] in ("ok",) else ("" if c["k"] == "om" else None)
    r = stm["node_readings"].get(i, {}).get(uid)
    return r["t"] if r else None

wit = {}
for w in W:
    n = N[w]
    par = n["parent"]
    own = []
    if par and par != "Ω":
        for uid in cells:
            a, b = cells[uid][w], node_text_at(par, uid)
            if a["k"] == "ok" and b is not None and norm(a["t"]) != norm(b):
                own.append(uid)
            elif a["k"] == "om" and b:
                own.append(uid)
    dev = [uid for uid in cells if cells[uid][w]["k"] == "om" or
           (cells[uid][w]["k"] == "ok" and norm(cells[uid][w]["t"]) != norm(omega[uid]["t"]))]
    has_corr = w in app["correctors"]
    wit[w] = {
        "id": w, "scans": [s for s in ("r", "v") if f"{w}_{s}" in scans],
        "final": segments(w, "corr"),
        "first": segments(w, "first") if has_corr else None,
        "corrector": has_corr,
        "parent": par, "children": n["children"], "ancestors": n["ancestors"],
        "extrastemmatic": n["extrastemmatic"],
        "deviations_from_archetype": len(dev), "own_variants": own,
        "lacunae": sum(1 for uid in cells if cells[uid][w]["k"] == "lac"),
        "omissions": sum(1 for uid in cells if cells[uid][w]["k"] == "om"),
        "corrections": sum(1 for uid in cells if "f" in cells[uid][w]),
    }

unit_out = []
for sent in app["sentences"]:
    for uid in sent["units"]:
        u = units[uid]
        if u["umbrella"]:
            continue
        unit_out.append({
            "id": uid, "s": sent["id"], "cls": u["class"], "wt": u["weight"],
            "readings": [{"n": r["n"], "ty": r["type"], "t": r["text"],
                          "w": [x["w"] + ({"first": "*", "corr": "ᶜ"}.get(x["layer"], "")) for x in r["wits"]]}
                         for r in u["readings"]],
            "details": [{"n": d["n"], "ty": d["type"], "t": d["text"], "w": [x["w"] for x in d["wits"]], "target": d["target"]}
                        for d in u["details"]],
            "notes": u["comments"], "omega": omega[uid]["t"],
        })

nodes = {}
for i, n in N.items():
    nodes[i] = {k: n[k] for k in ("id", "kind", "x", "y", "parent", "children", "ancestors", "descendants", "clade", "gloss", "support", "extrastemmatic", "exact_units")}
    if n["kind"] == "hypothetical" and i in stm["node_text"]:
        nodes[i]["text"] = stm["node_text"][i]
        nodes[i]["readings"] = {u: r["t"] for u, r in stm["node_readings"][i].items()}
        nodes[i]["sources"] = {u: r["src"] for u, r in stm["node_readings"][i].items()}

corpus = {
    "witnesses": order, "wit": wit, "sentences": [s["id"] for s in app["sentences"]],
    "units": unit_out, "cells": cells, "nodes": nodes, "edges": stm["edges"],
    "weights": app["weights"], "contested": stm["contested_at_omega"], "software_mismatches": stm["software_spelling_mismatches"], "scans": scans,
    "discrepancies": app["source_discrepancies"], "repairs": app["source_repairs"],
}

def pretty(x, key=None):
    """Cosmetic: the collation strips apostrophes ("winter s"); show them as possessives again."""
    fix = lambda t: re.sub(r"(?<=\w) s\b", "\u2019s", t) if isinstance(t, str) else t
    if isinstance(x, dict):
        return {k: (fix(v) if k in ("t", "omega") and isinstance(v, str) else pretty(v, k)) for k, v in x.items()}
    if isinstance(x, list):
        if len(x) == 3 and isinstance(x[0], str) and isinstance(x[2], int):   # segment
            return [fix(x[0]), x[1], x[2]]
        return [pretty(v, key) for v in x]
    return x


corpus = pretty(corpus)
for nid, n in corpus["nodes"].items():
    for s_ in n.get("text", []):
        s_["text"] = re.sub(r"(?<=\w) s\b", "\u2019s", s_["text"])
    for k_, v_ in (n.get("readings") or {}).items():
        n["readings"][k_] = re.sub(r"(?<=\w) s\b", "\u2019s", v_)
json.dump(corpus, open(OUT / "corpus.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("corpus.json", (OUT / "corpus.json").stat().st_size // 1024, "KB;", len(unit_out), "units;", "order:", " ".join(order))
for w in order[:4]:
    print(w, wit[w]["deviations_from_archetype"], len(wit[w]["own_variants"]), wit[w]["corrections"])
