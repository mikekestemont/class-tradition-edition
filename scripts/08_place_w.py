#!/usr/bin/env python3
"""Collate copy W against the tradition and place it on the stemma, without telling the method where it belongs.

W is the editor's own copy. It is not in McCollum's collation. This script
  1. reads W's line-by-line transcription (data/transcription/W_{r,v}.json, made from the scan without access to the collation),
  2. aligns W's words to the reconstructed archetype ω, word by word,
  3. reads off W's reading at each of the 127 variation units and matches it to a reading the tradition already has,
  4. asks which known text W is closest to: each of the 18 surviving copies and each reconstructed ancestor with readings
     (ω α κ β γ δ) is a candidate exemplar; the cost of a candidate is the number of units where W's reading differs from
     the candidate's (weighted 1/5/10 by McCollum's weight classes in the weighted analysis),
  5. resamples the units 2000 times to see how often each candidate stays the nearest.

The stemma itself is not changed and the stemma software is not rerun: W is placed afterwards, against the finished tree.
Output: data/derived/w_placement.json (everything) and site/data/w.json (what the site shows).
"""
import json, re, random, collections
from pathlib import Path
from rapidfuzz.distance import Levenshtein

ROOT = Path(__file__).resolve().parent.parent
app = json.load(open(ROOT / "data/derived/apparatus.json"))
stm = json.load(open(ROOT / "data/derived/stemma.json"))
cor = json.load(open(ROOT / "site/data/corpus.json"))
units = {u["id"]: u for u in app["units"]}
cunits = {u["id"]: u for u in cor["units"]}          # non-umbrella units, with readings
cells = cor["cells"]
WITS = cor["witnesses"]
random.seed(20261210)

# ---------- 1. W's text -------------------------------------------------------------------------------
def tr_lines():
    items = []
    for s in ("r", "v"):
        d = json.load(open(ROOT / f"data/transcription/W_{s}.json"))
        for ln in d["lines"]:
            if ln["text"].strip():
                items.append((s, ln["band"], ln["text"]))
    return items

def layer_text(t, which):
    first = re.sub(r"\[\+.*?\+\]", " ", t); first = re.sub(r"\[-(.*?)-\]", r"\1", first)
    final = re.sub(r"\[-.*?-\]", " ", t); final = re.sub(r"\[\+(.*?)\+\]", r"\1", final)
    x = first if which == "first" else final
    x = re.sub(r"\{[^}]*\}", " ", x).replace("[?]", "")
    return x

def toks(s):
    s = s.lower().replace("’", " ").replace("'", " ").replace("-", " ")
    return re.findall(r"[a-z0-9]+", s)

# vocabulary of the tradition (to decide how to read a hyphen at the end of a line)
VOCAB = set()
for u in cunits.values():
    for r in u["readings"]:
        VOCAB.update(toks(r["t"]))

def w_tokens(items, which):
    out, lines_tok = [], []
    carry = ""
    texts = [layer_text(t, which).strip() for _, _, t in items]
    for i, t in enumerate(texts):
        t2 = re.sub(r"\s+", " ", t)
        parts = t2.split(" ")
        if carry:                                   # join a word split across lines
            parts[0] = carry + parts[0]; carry = ""
        if parts and parts[-1].endswith("-") and i + 1 < len(texts):
            stem = parts[-1][:-1]
            nxt = (texts[i + 1].split() or [""])[0]
            joined = toks(stem + nxt)
            if len(joined) == 1 and joined[0] in VOCAB:
                carry = stem; parts = parts[:-1]
            else:
                parts[-1] = stem
        line_tok = []
        for p in parts:
            line_tok += toks(p)
        lines_tok.append(line_tok)
        out += line_tok
    return out

# ---------- 2. the archetype scaffold ----------------------------------------------------------------------
omega = stm["node_readings"]["ω"]
scaf = []        # (token, seg_index)
segs = []        # (kind 'text'|'unit', value, sentence)
for sent in app["sentences"]:
    for kind, val in sent["seq"]:
        if kind == "unit" and val not in cunits:
            continue                                  # umbrella unit: its text is carried by the units inside it
        segs.append((kind, val, sent["id"]))
        t = val if kind == "text" else omega[val]["t"]
        for w in toks(t):
            scaf.append((w, len(segs) - 1))

def sim_cost(a, b):
    if a == b: return 0.0
    d = Levenshtein.normalized_distance(a, b)
    return 0.35 if d <= 0.34 else 1.0

def align(W, S):
    """Global word alignment W vs scaffold S: returns for each scaffold index the aligned W index or None, and the W indices unaligned."""
    n, m = len(W), len(S)
    G = 1.0
    D = [[0.0] * (m + 1) for _ in range(n + 1)]
    B = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1): D[i][0] = i * G; B[i][0] = 1
    for j in range(1, m + 1): D[0][j] = j * G; B[0][j] = 2
    for i in range(1, n + 1):
        wi = W[i - 1]
        for j in range(1, m + 1):
            c = [D[i - 1][j - 1] + sim_cost(wi, S[j - 1][0]), D[i - 1][j] + G, D[i][j - 1] + G]
            k = min(range(3), key=lambda x: c[x]); D[i][j] = c[k]; B[i][j] = k
    i, j = n, m
    amap, ins = {}, collections.defaultdict(list)       # ins[g]: W indices inserted in the gap before scaffold token g
    while i > 0 or j > 0:
        k = B[i][j] if (i > 0 and j > 0) else (1 if i > 0 else 2)
        if k == 0: amap[j - 1] = i - 1; i -= 1; j -= 1
        elif k == 1: ins[j].append(i - 1); i -= 1
        else: j -= 1
    for g in ins: ins[g].sort()
    return amap, ins

KEY = lambda t: re.sub(r"[^a-z0-9]+", "", (t or "").lower())

# known reading keys per unit
rk = {}
amb = set()
for uid, u in cunits.items():
    d = {}
    for r in u["readings"]:
        k = KEY(r["t"])
        if k in d and d[k] != r["n"]: amb.add(uid)
        d.setdefault(k, r["n"])
    rk[uid] = d

def place_readings(W, which_name):
    amap, ins = align(W, scaf)
    seg_tok = collections.defaultdict(list)             # seg -> scaffold token indices
    for j, (_, sidx) in enumerate(scaf): seg_tok[sidx].append(j)
    # position of each segment in scaffold coordinates: gap index of its first token / zero-width position
    pos, c = {}, 0
    for si in range(len(segs)):
        pos[si] = c; c += len(seg_tok.get(si, []))
    reading = {}                                        # uid -> (text, n or None)
    claimed_ins = set()
    for si, (kind, uid, sent) in enumerate(segs):
        if kind != "unit": continue
        js = seg_tok.get(si, [])
        core = [W[amap[j]] for j in js if j in amap]
        g0 = pos[si]; g1 = g0 + len(js)                 # gaps before first and after last token
        inner = []
        for g in range(g0 + 1, g1):
            inner += [W[x] for x in ins.get(g, [])]
        # merge core and inner insertions in text order
        idx = sorted([amap[j] for j in js if j in amap] + [x for g in range(g0 + 1, g1) for x in ins.get(g, [])])
        core = [W[x] for x in idx]
        left = [W[x] for x in ins.get(g0, []) if x not in claimed_ins]
        right = [W[x] for x in ins.get(g1, []) if x not in claimed_ins] if g1 != g0 else []
        cands = [(core, []), (left + core, left), (core + right, right), (left + core + right, left + right)]
        chosen = None
        for toks_, extra in cands:
            k = "".join(toks_)
            if k in rk[uid]:
                chosen = (toks_, extra); break
        if chosen is None:
            chosen = (core, [])
        else:
            for x in (ins.get(g0, []) if chosen[1] and chosen[1][0] in left else []):
                pass
            if chosen[1]:
                for x in ins.get(g0, []) + ins.get(g1, []):
                    if W[x] in chosen[1]: claimed_ins.add(x)
        k = "".join(chosen[0])
        n_ = rk[uid].get(k)
        canon = next((r["t"] for r in cunits[uid]["readings"] if r["n"] == n_ and KEY(r["t"]) == k), None) if n_ is not None else None
        reading[uid] = (canon if canon is not None else " ".join(chosen[0]), n_)   # known readings keep the collation's spelling and capitals
    return amap, ins, reading, seg_tok, pos, claimed_ins

def w_segments(W, amap, ins, reading, seg_tok, pos, claimed):
    """W's text in the shape the witness pages use: [text, unit|0, flag] per segment."""
    owner = {}
    for j, (_, si) in enumerate(scaf):
        if j in amap: owner[amap[j]] = si
    for g, xs in ins.items():
        for x in xs:
            if x in claimed: continue
            if g - 1 >= 0 and g - 1 < len(scaf): owner[x] = scaf[g - 1][1]
            elif g < len(scaf): owner[x] = scaf[g][1]
            else: owner[x] = len(segs) - 1
    per = collections.defaultdict(list)
    for x in sorted(owner): per[owner[x]].append(W[x])
    out, cur, sid = [], None, None
    sents = []
    for si, (kind, val, sent) in enumerate(segs):
        if sent != sid:
            cur = []; sents.append({"s": sent, "seg": cur}); sid = sent
        if kind == "text":
            cur.append([" ".join(per.get(si, [])), 0, 0])
        else:
            t, n = reading[val]
            om = KEY(omega[val]["t"])
            flag = 0 if KEY(t) == om else (2 if not KEY(t) else 1)
            cur.append([t, val, flag])
    # claimed insertions belong to their unit's reading already
    return sents

# ---------- 3. run for the corrected and the first-hand layer ----------------------------------------------
items = tr_lines()
has_corr = any(re.search(r"\[[-+]", t) for _, _, t in items)
result = {"layers": {}}
for which in (("final", "first") if has_corr else ("final",)):
    W = w_tokens(items, which)
    amap, ins, reading, seg_tok, pos, claimed = place_readings(W, which)
    sents = w_segments(W, amap, ins, reading, seg_tok, pos, claimed)
    result["layers"][which] = {"tokens": len(W), "reading": reading, "segments": sents,
                               "aligned_fraction": round(len(amap) / len(scaf), 4)}
final = result["layers"]["final"]

# ---------- 4. placement ----------------------------------------------------------------------------------
def reading_id_for_node(i, uid):
    t = stm["node_readings"].get(i, {}).get(uid)
    if t is None: return None
    return rk[uid].get(KEY(t["t"]))

cand = {}
for x in WITS:
    cand[x] = {uid: (cells[uid][x]["n"] if cells[uid][x]["k"] == "ok" else None) for uid in cunits}
for i in stm["node_readings"]:
    cand[i] = {uid: reading_id_for_node(i, uid) for uid in cunits}

usable = [uid for uid in cunits if uid not in amb and final["reading"][uid][1] is not None
          and not (uid.startswith("app-incipit") and uid == "app-incipit-1")]
private = [uid for uid in cunits if final["reading"][uid][1] is None]
wr = {uid: final["reading"][uid][1] for uid in usable}
wt = {uid: cunits[uid]["wt"] for uid in cunits}

def costs(us, weighted):
    out = {}
    for c, rd in cand.items():
        tot = cmp_ = 0
        for uid in us:
            r = rd.get(uid)
            if r is None: continue
            cmp_ += 1
            if r != wr[uid]: tot += (wt[uid] if weighted else 1)
        out[c] = (tot, cmp_)
    return out

obs_w, obs_u = costs(usable, True), costs(usable, False)
ranking = sorted(cand, key=lambda c: (obs_w[c][0], obs_u[c][0], c))

def best_of(us, weighted):
    cs = costs(us, weighted)
    m = min(v[0] for v in cs.values())
    return [c for c, v in cs.items() if v[0] == m]

B = 2000
supp = {True: collections.Counter(), False: collections.Counter()}
for weighted in (True, False):
    for _ in range(B):
        us = [random.choice(usable) for _ in usable]
        # cost over a resample with repeats
        cs = {}
        for c, rd in cand.items():
            tot = 0
            for uid in us:
                r = rd.get(uid)
                if r is None: continue
                if r != wr[uid]: tot += wt[uid] if weighted else 1
            cs[c] = tot
        m = min(cs.values()); bs = [c for c, v in cs.items() if v == m]
        for c in bs: supp[weighted][c] += 1 / len(bs)

nodes = cor["nodes"]
def clade_of(c):
    return nodes[c]["clade"] if c in nodes and nodes[c].get("clade") else [c]
def branch(c):
    cl = set(clade_of(c))
    if c == "ω" or c == "Ω": return "ω"
    if cl <= set(nodes["α"]["clade"]): return "α"
    if cl <= set(nodes["β"]["clade"]): return "β"
    return "ω"
sup_branch = {True: collections.Counter(), False: collections.Counter()}
for weighted in (True, False):
    for c, v in supp[weighted].items(): sup_branch[weighted][branch(c)] += v

# evidence: for each hypothetical node, readings carried by exactly its clade, and whether W has them
evidence = {}
for i, n in nodes.items():
    if n["kind"] != "hypothetical" or i in ("Ω", "λ", "ω") or not n.get("exact_units"): continue
    cl = set(n["clade"]); rows = []
    for uid in n["exact_units"]:
        if uid not in cunits: continue
        rid = next((r["n"] for r in cunits[uid]["readings"] if {x.rstrip("*ᶜ") for x in r["w"]} == cl), None)
        rows.append({"u": uid, "reading": rid, "w": final["reading"][uid][1], "text": next((r["t"] for r in cunits[uid]["readings"] if r["n"] == rid), "")})
    evidence[i] = rows

# W against each surviving copy: units where both depart from ω and agree, and differences
omega_id = {uid: rk[uid].get(KEY(omega[uid]["t"])) for uid in cunits}
table = []
for x in WITS:
    same = diff = shared_dev = unk = 0
    for uid in usable:
        r = cand[x][uid]
        if r is None: unk += 1; continue
        if r == wr[uid]:
            same += 1
            if r != omega_id[uid]: shared_dev += 1
        else: diff += 1
    table.append({"w": x, "same": same, "diff": diff, "shared_departures": shared_dev, "unknown": unk})

dev_from_omega = [uid for uid in usable if wr[uid] != omega_id[uid]]
res = {
    "units_total": len(cunits), "units_used": len(usable), "units_private": private,
    "private_text": {u: final["reading"][u][0] for u in private},
    "units_ambiguous": sorted(amb), "aligned_fraction": final["aligned_fraction"],
    "departures_from_omega": len(dev_from_omega), "departure_units": dev_from_omega,
    "ranking": [{"c": c, "cost_weighted": obs_w[c][0], "cost_unweighted": obs_u[c][0], "compared": obs_w[c][1],
                 "support_weighted": round(supp[True][c] / B, 3), "support_unweighted": round(supp[False][c] / B, 3)} for c in ranking],
    "branch_support": {"weighted": {k: round(v / B, 3) for k, v in sup_branch[True].items()},
                       "unweighted": {k: round(v / B, 3) for k, v in sup_branch[False].items()}},
    "evidence": evidence, "table": table, "bootstrap_replicates": B,
    "first_hand_differs_at": ([uid for uid in cunits if result["layers"]["first"]["reading"][uid][1] != final["reading"][uid][1]]
                              if "first" in result["layers"] else []),
}
if "first" in result["layers"]:
    # does the placement change if only the first hand is used?
    f = result["layers"]["first"]; wr_f = {uid: f["reading"][uid][1] for uid in usable if f["reading"][uid][1] is not None}
    cs = {}
    for c, rd in cand.items():
        cs[c] = sum(1 for uid, r in wr_f.items() if rd.get(uid) is not None and rd[uid] != r)
    m = min(cs.values()); res["first_hand_nearest"] = [c for c, v in cs.items() if v == m]
json.dump({**res, "layers": {k: {"tokens": v["tokens"], "reading": v["reading"]} for k, v in result["layers"].items()}},
          open(ROOT / "data/derived/w_placement.json", "w"), ensure_ascii=False, indent=1)

# ---------- 5. site data ---------------------------------------------------------------------------------
def pretty(t): return re.sub(r"(?<=\w) s\b", "’s", t)
site_layers = {}
for k, v in result["layers"].items():
    segs_out = [{"s": s["s"], "seg": [[pretty(t), u, f] for t, u, f in s["seg"]]} for s in v["segments"]]
    site_layers[k] = segs_out
readings = {uid: {"t": pretty(final["reading"][uid][0]), "n": final["reading"][uid][1]} for uid in cunits}
lines = json.load(open(ROOT / "site/data/lines.json"))
for s in ("r", "v"):
    meta = json.load(open(ROOT / f"data/derived/bands/W_{s}.json")); bands = {b["id"]: b for b in meta["bands"]}
    tr = json.load(open(ROOT / f"data/transcription/W_{s}.json"))
    out = []
    for ln in tr["lines"]:
        if not ln["text"].strip(): continue
        b = bands.get(ln["band"])
        out.append({"band": ln["band"], "text": re.sub(r"\{[^}]*\}", "⟨W⟩", ln["text"]),
                    "y0": b["y0"] if b else None, "y1": b["y1"] if b else None, "x0": b["x0"] if b else None, "x1": b["x1"] if b else None,
                    "err": 0, "n": len(ln["text"])})
    lines[f"W_{s}"] = {"w": meta["width"], "h": meta["height"], "cer": None, "linked": True, "layer": "corr", "lines": out}
json.dump(lines, open(ROOT / "site/data/lines.json", "w"), ensure_ascii=False, separators=(",", ":"))
site = {k: res[k] for k in ("units_total", "units_used", "units_private", "private_text", "units_ambiguous", "aligned_fraction",
                            "departures_from_omega", "departure_units", "ranking", "branch_support", "evidence", "table",
                            "bootstrap_replicates", "first_hand_differs_at")}
site["first_hand_nearest"] = res.get("first_hand_nearest")
site["layers"] = site_layers; site["readings"] = readings
json.dump(site, open(ROOT / "site/data/w.json", "w"), ensure_ascii=False, separators=(",", ":"))

top = res["ranking"][:6]
print(f"W: {len(final['reading'])} units read; {len(usable)} usable; {len(private)} private; {len(dev_from_omega)} departures from ω; aligned {final['aligned_fraction']:.1%}")
for r in top: print(r)
print("branch support", res["branch_support"])
print("private:", res["private_text"])

# ---------- 6. let the site's witness machinery show W, without making W a member of the 18 ---------------------
corr_units = res["first_hand_differs_at"]
cor["wit"]["W"] = {
    "id": "W", "blind": True, "scans": ["r", "v"], "final": site_layers["final"], "first": site_layers.get("first") if corr_units else None,
    "corrector": bool(corr_units), "parent": None, "children": [], "ancestors": [], "extrastemmatic": [],
    "deviations_from_archetype": len(dev_from_omega), "own_variants": [], "lacunae": 0,
    "omissions": sum(1 for uid in cunits if not KEY(final["reading"][uid][0])  and KEY(omega[uid]["t"])),
    "corrections": len(corr_units),
}
for uid in cunits:
    t, n = final["reading"][uid]
    cell = {"k": "ok", "t": pretty(t), "n": n, "y": "main"}
    if uid in corr_units:
        t1, n1 = result["layers"]["first"]["reading"][uid]; cell["f"] = {"k": "ok", "t": pretty(t1), "n": n1}
    cor["cells"][uid]["W"] = cell
best = res["ranking"][0]
cor["w"] = {"parent": best["c"], "support": best["support_weighted"], "branch_support": res["branch_support"]["weighted"],
            "units_used": len(usable), "departures": len(dev_from_omega)}
json.dump(cor, open(ROOT / "site/data/corpus.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("corpus.json patched with W; nearest candidate:", best["c"])
