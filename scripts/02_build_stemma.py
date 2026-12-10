#!/usr/bin/env python3
"""Build data/derived/stemma.json from Joey McCollum's stemmatic analysis (CC BY 4.0).

Sources (data/raw/joey/stemma/):
  class_tradition_final-stemma.tex   the final, hand-oriented stemma (extant and hypothetical witnesses)
  class_tradition_jjmccollum_SOLN.STEM / .VARS   the rooted stemma-software solution and its per-variant node readings
  class_tradition_jjmccollum.BOOT    10,000-replicate bootstrap clade support
  class_tradition_stemma_weighted.tree  Newick, inferred unrooted tree (branch lengths)

Outputs
  nodes   : every node of the final stemma, with parent/children/ancestors/descendants
  edges   : including the dashed red extrastemmatic link (contamination) to B
  support : bootstrap support for each clade that the final stemma also contains
  node_readings : reading at each hypothetical node, per unit
      source = "software"  when the software's node covers the same set of witnesses,
      source = "derived"   otherwise (majority of the node's descendants' readings, ties broken by the parent's reading)
"""
import json, re, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw/joey/stemma"
app = json.load(open(ROOT / "data/derived/apparatus.json"))

# ---- 1. final stemma from the TikZ source ------------------------------------
tex = (RAW / "class-tradition-final-stemma.tex").read_text()
nodes = {}
for kind, ident, x, y, label in re.findall(
        r"\\node\[(\w+)\]\s*\((\w+)\)\s*at\s*\(([-\d.]+),([-\d.]+)\)\s*\{(.+?)\};", tex):
    nodes[ident] = {"id": label, "tex": ident, "kind": "extant" if kind == "extantWit" else "hypothetical",
                    "x": float(x), "y": float(y)}
by_tex = {n["tex"]: n for n in nodes.values()}
edges = []
for a, opts, b in re.findall(r"\\draw\s*\((\w+)\)\s*edge\[([^\]]*)\]\s*\((\w+)\);", tex):
    edges.append({"from": by_tex[a]["id"], "to": by_tex[b]["id"],
                  "type": "contamination" if "dashed" in opts else "descent"})
N = {n["id"]: n for n in by_tex.values()}
parents = collections.defaultdict(list)
children = collections.defaultdict(list)
for e in edges:
    if e["type"] == "descent":
        parents[e["to"]].append(e["from"]); children[e["from"]].append(e["to"])
for i, n in N.items():
    n["parent"] = parents[i][0] if parents[i] else None
    n["children"] = children[i]
    n["extrastemmatic"] = [e["from"] for e in edges if e["to"] == i and e["type"] == "contamination"]


def descendants(i):
    out = []
    for c in children[i]:
        out.append(c); out += descendants(c)
    return out


for i, n in N.items():
    n["descendants"] = descendants(i)
    n["ancestors"] = []
    p = n["parent"]
    while p:
        n["ancestors"].append(p); p = N[p]["parent"]
    n["clade"] = sorted([d for d in n["descendants"] if N[d]["kind"] == "extant"] + ([i] if n["kind"] == "extant" else []))

# Greek letters on the figure are the hypothetical nodes; Ω origin, ω archetype, λ extrastemmatic source.
GLOSS = {"Ω": "origin: the author's text", "ω": "archetype: ancestor of every surviving copy",
         "λ": "extrastemmatic source (lost; the dashed link to B)",
         "α": "ancestor of K R T U V Z", "β": "ancestor of A B C E F J L M N P Q Y",
         "γ": "ancestor of A B E F J L M N Q", "δ": "ancestor of B E F J L N Q", "κ": "ancestor of K T V"}
for i, n in N.items():
    n["gloss"] = GLOSS.get(i)

# ---- 2. software solution: node clades --------------------------------------
soln = (RAW / "class_tradition_jjmccollum_SOLN.STEM").read_text()
links = re.search(r"33/214 \{0\} (.+?)\n", soln).group(1)
sp = collections.defaultdict(list)
for a, b in re.findall(r"\[?(\w+)\]? -> \[?(\w+)\]?;", links):
    sp[a].append(b)
sp_nodes = set(sp)


def leaves(x):
    if x not in sp:
        return [x]
    out = []
    for c in sp[x]:
        out += leaves(c)
    return out


soln_clade = {f"[{k}]": sorted(leaves(k)) for k in sp}
soln_by_clade = {tuple(v): k for k, v in soln_clade.items()}

match = {}
for i, n in N.items():
    if n["kind"] == "hypothetical" and i not in ("Ω", "λ"):
        key = tuple(n["clade"])
        if key in soln_by_clade:
            match[i] = soln_by_clade[key]
match["ω"] = "[12]"  # software root: the split between K R T U V Z and the rest

# ---- 3. bootstrap support for clades the final stemma contains ---------------
boot = (RAW / "class_tradition_jjmccollum.BOOT").read_text()
support = {}
for m in re.finditer(r"Node: \[(\d+)\]\n\s+count:\s+\d+ ([\d.]+) ([A-Z ]+)\n", boot):
    members = tuple(sorted(m.group(3).split()))
    support[members] = float(m.group(2))
ALL = sorted(w for w in app["witnesses"])
def split_support(clade):
    """The bootstrap file lists each split from one side of its root, so test the clade and its complement."""
    comp = tuple(w for w in ALL if w not in clade)
    return support.get(tuple(clade)) or support.get(comp)

for i, n in N.items():
    n["support"] = split_support(n["clade"]) if n["kind"] == "hypothetical" and i not in ("Ω", "ω", "λ") else None
# Evidence in the data itself: readings carried by exactly the copies below a node ("indicative errors")
for i, n in N.items():
    n["exact_units"] = []
    if n["kind"] != "hypothetical" or i in ("Ω", "ω", "λ"):
        continue
    cl = set(n["clade"])
    for u in app["units"]:
        if u["umbrella"]:
            continue
        for r in u["readings"]:
            if r["type"] in ("main", "om") and {x["w"] for x in r["wits"]} == cl:
                n["exact_units"].append(u["id"])

# ---- 4. variant readings at hypothetical nodes -------------------------------
vars_txt = (RAW / "class_tradition_jjmccollum_SOLN.VARS").read_text()
soft = {}
units = {u["id"]: u for u in app["units"]}
mismatch = []


def main_readings(uid):
    """The software merges 'defective' and 'subreading' variants into their parent reading, so its
    reading index k is the k-th reading of type main (or om) in the apparatus."""
    return [r for r in units[uid]["readings"] if r["type"] in ("main", "om")]


for block in re.split(r"\n@ ", "\n" + vars_txt)[1:]:
    lines = block.strip().split("\n")
    uid = lines[0].strip()
    if uid not in units:
        continue
    mains = main_readings(uid)
    base = next((l for l in lines if l.startswith(">")), "> ")[1:].strip().replace(".", " ")
    mline = next((l for l in lines if l.startswith("^")), "")
    sw = {0: base}
    for k, t in re.findall(r"(\d+)=(\S+)", mline):
        sw[int(k)] = t.replace(".", " ")
    # The software output predates some edits to the apparatus (e.g. "he marked" became "te mocks"),
    # so a reading is trusted only when its text matches a reading in the current apparatus.
    # Otherwise it is set aside, and the node's reading for that unit is derived from its descendants.
    flat = lambda t: re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()
    by_text = {}
    for r in units[uid]["readings"]:
        by_text.setdefault(flat(r["text"]), r["text"])
    rdgs = {}
    for k, t in sw.items():
        if flat(t) in by_text and (k >= len(mains) or flat(mains[k]["text"]) == flat(t)):
            rdgs[k] = by_text[flat(t)]
        else:
            rdgs[k] = None
            mismatch.append(f"{uid}: software reading {k} '{t}' has no counterpart in the current apparatus")
    assign, listed = {}, set()
    for l in lines:
        m = re.match(r"=(\d+|\?)\s+(.*)", l)
        if m:
            for member in re.findall(r"\[\d+\]|[A-Z]+", m.group(2)):
                assign[member] = rdgs.get(int(m.group(1))) if m.group(1) != "?" else None
                listed.add(member)
    soft[uid] = {"rdgs": rdgs, "assign": assign, "listed": listed}




def witness_reading(unit_id, w):
    """Reading text of a witness (corrected layer) at a unit."""
    u = units[unit_id]
    for layer in ("corr",):
        for r in u["readings"]:
            for x in r["wits"]:
                if x["w"] == w and x["layer"] in ("both", layer):
                    return r["text"]
    return None


def node_reading(i, uid):
    n = N[i]
    if n["kind"] == "extant":
        return witness_reading(uid, i), "witness"
    s = soft.get(uid)
    if i in match and s is not None:
        key = match[i]
        if key in s["assign"] and s["assign"][key] is not None:
            return s["assign"][key], "software"
        if key not in s["listed"]:
            return s["rdgs"][0], "software"   # unlisted = reading 0 (the base reading)
    return None, "derived"


def derive(i, uid, memo):
    """Majority of the readings carried by the node's extant descendants; ties go to the parent's reading."""
    key = (i, uid)
    if key in memo:
        return memo[key]
    r, src = node_reading(i, uid)
    if r is not None:
        memo[key] = (r, src); return memo[key]
    votes = collections.Counter()
    for w in N[i]["clade"]:
        t = witness_reading(uid, w)
        if t is not None:
            votes[t] += 1
    if not votes:
        memo[key] = ("", "derived"); return memo[key]
    top = votes.most_common()
    if len(top) > 1 and top[0][1] == top[1][1]:
        p = N[i]["parent"]
        tied = {t for t, c in top if c == top[0][1]}
        if p:
            pr, _ = derive(p, uid, memo)
            if pr in tied:
                memo[key] = (pr, "derived"); return memo[key]
        memo[key] = (top[0][0], "derived-tie"); return memo[key]
    memo[key] = (top[0][0], "derived"); return memo[key]


memo = {}
node_readings = {}
agree = collections.Counter()
for i, n in N.items():
    if n["kind"] != "hypothetical" or i in ("Ω", "λ"):
        continue
    d = {}
    for sent in app["sentences"]:
        for uid in sent["units"]:
            if units[uid]["umbrella"]:
                continue
            r, src = derive(i, uid, memo)
            d[uid] = {"t": r, "src": src}
            agree[(i, src)] += 1
    node_readings[i] = d

# Units where the two main branches (α, β) carry different readings: the reading at ω is then not fixed by the tree.
nrm = lambda t: re.sub(r"\s+", " ", (t or "").lower()).strip()
contested = [u for u in node_readings["α"] if nrm(node_readings["α"][u]["t"]) != nrm(node_readings["β"][u]["t"])]

# Assemble the reconstructed text of every hypothetical node, sentence by sentence.
node_text = {}
for i, d in node_readings.items():
    sents = []
    for sent in app["sentences"]:
        parts = []
        for kind, val in sent["seq"]:
            if kind == "text":
                parts.append(val)
            else:
                parts.append(d[val]["t"])
        sents.append({"s": sent["id"], "text": " ".join(" ".join(parts).split())})
    node_text[i] = sents

# ---- 5. inferred (unrooted) tree: leaf-pair distances ------------------------
newick = (RAW / "class_tradition_stemma_weighted.tree").read_text().strip()

json.dump({
    "source": "Joey McCollum, Text as Data 2026 lecture materials, CC BY 4.0. Final stemma transcribed from class-tradition-final-stemma.tex.",
    "nodes": N, "edges": edges, "software_match": match,
    "software_clades": soln_clade, "newick_weighted_unrooted": newick,
    "contested_at_omega": contested, "software_spelling_mismatches": mismatch, "node_readings": node_readings, "node_text": node_text,
    "reading_sources": {f"{k[0]}|{k[1]}": v for k, v in agree.items()},
}, open(ROOT / "data/derived/stemma.json", "w"), ensure_ascii=False, indent=1)

print("spelling mismatches vs software output:", len(mismatch)); print("\n".join(mismatch[:8]))
print("nodes:", len(N), "edges:", len(edges))
print("matched to software nodes:", match)
print({i: N[i]["support"] for i in N if N[i]["kind"] == "hypothetical"})
for k, v in sorted(agree.items()): print(k, v)
print(node_text["δ"][0], "\n", node_text["ω"][1])
