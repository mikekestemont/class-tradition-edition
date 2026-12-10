#!/usr/bin/env python3
"""Build the static site into dist/ from site/ (assets) and site/data/corpus.json.

All URLs are relative, so the site works under /class-tradition-edition/ on GitHub Pages
and from a local folder alike. Text-bearing pages are rendered here, so they read without JavaScript;
the scripts in site/js add interaction.
"""
import json, html, shutil, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
DIST = ROOT / "dist"
C = json.load(open(SITE / "data/corpus.json"))
CFG = json.load(open(ROOT / "edition.json"))
REP = json.load(open(ROOT / "data/derived/transcription_report.json")) if (ROOT / "data/derived/transcription_report.json").exists() else {"witnesses": {}, "sides": {}}
esc = html.escape
WJ = json.load(open(SITE / "data/w.json")) if (SITE / "data/w.json").exists() else None

NODE_SLUG = {"Ω": "origin", "ω": "omega", "α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "κ": "kappa", "λ": "lambda"}
SENT_LABEL = lambda s: "Head" if s == "incipit" else s
UNITS = {u["id"]: u for u in C["units"]}
W = C["witnesses"]
WIT = C["wit"]
NODES = C["nodes"]
n_units, n_scans = len(C["units"]), sum(len(w["scans"]) for w in WIT.values())

NAV = [("", "Edition"), ("text/", "Text"), ("witnesses/", "Witnesses"), ("synopsis/", "Synopsis"),
       ("variants/", "Variants"), ("compare/", "Compare"), ("search/", "Search"), ("method/", "Method"), ("about/", "About")]


def page(path, title, body, page_id, head="", scripts=True):
    depth = path.count("/")
    root = "../" * depth
    def navlink(h, t):
        cur = (h and path.startswith(h)) or (h == "" and path == "")
        attr = ' aria-current="page"' if cur else ""
        return f'<a href="{root}{h}"{attr}>{esc(t)}</a>'
    nav = "".join(navlink(h, t) for h, t in NAV)
    credit = (f'{esc(CFG["title"])} · edited by {esc(CFG["editor"])} for <i>Text as Data</i>, MA Digital Text Analysis, University of Antwerp, 2026–27 · '
              f'Text and data <a href="{root}about/#rights">CC BY 4.0</a> · Collation, trees and analysis after Joey McCollum (CC BY 4.0) · '
              f'<a href="{root}cite/">Cite</a> · <a href="{CFG["repo"]}">Source</a>')
    js = f'<script type="module" src="{root}js/app.js"></script>' if scripts else ""
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(CFG['description'])}">
<meta name="root" content="{root}">
<link rel="stylesheet" href="{root}css/edition.css">
<link rel="icon" href="{root}img/favicon.svg" type="image/svg+xml">
{head}
</head>
<body data-page="{page_id}">
<a class="skip" href="#main">Skip to content</a>
<header class="site-head"><div class="in">
<a class="brand" href="{root}">The Class <i>Tradition</i></a>
<nav class="main" aria-label="Main">{nav}</nav>
</div></header>
<main id="main">
{body}
</main>
<footer class="site-foot"><div class="in">
<div class="credit">{credit}</div>
<div>Eighteen hand copies, thirty-five sides, one text. Handwriting appears by siglum only; no names are recorded.</div>
</div></footer>
{js}
</body>
</html>
'''


def write(rel, content):
    p = DIST / rel / "index.html" if (rel == "" or rel.endswith("/")) else DIST / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def seg_html(seg, contested=False, corr=()):
    out = []
    for text, uid, flag in seg:
        if not uid:
            out.append(esc(text)); continue
        u = UNITS.get(uid)
        cls = ["v"]
        if u: cls.append("c-" + (u["cls"] or "Common"))
        if flag == 1: cls.append("is-dev")
        if flag == 2: cls.append("is-om")
        if flag == 3: cls.append("is-lac")
        if flag == 4: cls.append("is-amb")
        if contested and uid in C["contested"]: cls.append("is-contested")
        if uid in corr: cls.append("is-corr")
        out.append(f'<button type="button" class="{" ".join(cls)}" data-u="{esc(uid)}">{esc(text)}</button>')
    return " ".join(o for o in out if o)


def sentences_html(sents, tid="tx", contested=False, corr=()):
    out = []
    for s in sents:
        out.append(f'<div class="sent{" is-incipit" if s["s"]=="incipit" else ""}" id="{tid}-s{esc(s["s"])}">'
                   f'<span class="sn">{esc(SENT_LABEL(s["s"]))}</span><span class="st">{seg_html(s["seg"], contested, corr)}</span></div>')
    return "\n".join(out)


def chip(i):
    if i in W:
        return f'<a class="chip" href="../{i}/">{esc(i)}</a>'
    slug = NODE_SLUG.get(i)
    return f'<a class="chip hypo" href="../../node/{slug}/">{esc(i)}</a>'


# ---------------------------------------------------------------- landing ----
def landing():
    body = f'''
<section class="hero">
<div>
<div class="running-head">A digital edition</div>
<h1>The Class Tradition</h1>
<p class="tag">Eighteen hand copies of one page of Richard de Bury’s <i>Philobiblon</i>, made by a class of students in October 2026, and the family tree that can be drawn from their mistakes.</p>
<p class="lede">A stemma is a claim about copying, made from errors alone. Here the claim can be taken apart. Choose a copy to read it beside its scan; choose an ancestor to see which readings had to be assumed for it; choose a variant to see which copies carry it, and where on the tree the evidence sits.</p>
<p>{"A nineteenth copy, W, is the editor’s own. It is not in the collation, and it was placed on the finished tree afterwards (dashed, in ochre) as a test of what the tree can say about a copy it has not seen. " if WJ else ""}The text is chapter XVII, on the student who ruins library books, in E. C. Thomas’s English of 1888. The copyists worked from a prescribed model and a card of changes to introduce. The record of who copied from whom is not part of this edition. The tree on this page is an inference from the errors, and the edition lets you test it.</p>
<ul class="stats">
<li><b class="num">{len(W)}</b>copies{" + W" if WJ else ""}</li>
<li><b class="num">{n_scans}</b>scanned sides</li>
<li><b class="num">{n_units}</b>variation units</li>
<li><b class="num">{sum(1 for n in NODES.values() if n["kind"]=="hypothetical" and n.get("text"))}</b>reconstructed ancestors</li>
</ul>
</div>
<div>
<figure class="figure-stemma" id="landing-stemma" aria-label="Stemma of the class tradition">
<div class="stemma-controls"><div class="seg" role="group" aria-label="Which witnesses to emphasise">
<button type="button" data-mode="real" aria-pressed="true">Surviving copies</button>
<button type="button" data-mode="recon" aria-pressed="false">Reconstructed ancestors</button></div></div>
<div id="stemma-host"><noscript>The interactive stemma needs JavaScript. The <a href="witnesses/">witness list</a> gives each copy’s exemplar.</noscript></div>
<figcaption class="stemma-note" id="stemma-note">Select a copy or an ancestor. Dashed red: a reading that arrived from outside the tree. Dotted ochre: W, placed afterwards.</figcaption>
</figure>
</div>
</section>
<section class="paths" aria-label="Ways into the edition">
<a href="text/"><span class="t">Read the text</span><span class="d">The reconstructed archetype, with every point where the copies part company.</span></a>
<a href="witnesses/"><span class="t">Open a witness</span><span class="d">Scan beside transcription, hand by hand, with its place in the tree.</span></a>
<a href="synopsis/"><span class="t">Compare them all</span><span class="d">Every witness against every variation unit, in the order of the stemma.</span></a>
<a href="variants/"><span class="t">Follow a variant</span><span class="d">See which copies share it and where it sits on the tree.</span></a>
</section>
'''
    write("", page("", f'{CFG["title"]}: a digital edition', body, "landing"))


# ------------------------------------------------------------ witness pages ----
def witness_index():
    WNOTE = (f'<h2 style="margin-top:2rem">A nineteenth copy</h2><p class="col">The editor’s own copy, <a class="chip" href="W/">W</a>, is not in the collation and not in the tree. It was transcribed blind and placed on the finished stemma afterwards: <a href="W/#placement">see where, and how firmly</a>.</p>' if WJ else "")
    rows = []
    for w in W:
        d = WIT[w]
        par = d["parent"]
        rows.append(f'<tr><th scope="row"><a href="{w}/">{w}</a></th>'
                    f'<td>{"recto, verso" if len(d["scans"])==2 else "recto only"}</td>'
                    f'<td>{chip_idx(par) if par else "–"}</td>'
                    f'<td class="num">{d["deviations_from_archetype"]}</td><td class="num">{len(d["own_variants"])}</td>'
                    f'<td class="num">{d["corrections"] or "–"}</td></tr>')
    body = f'''
<div class="running-head">Witnesses</div><h1>The eighteen copies</h1>
<div class="col"><p class="lede">Each copy has a siglum, a letter that stands for the copy and not the person. The stemma proposes an exemplar for each one: another copy, or a reconstructed ancestor. “Own variants” counts how many readings a copy adds to its exemplar’s; “from ω” counts how many readings differ from the reconstructed archetype.</p></div>
<table class="facts" style="width:100%;max-width:46rem;margin-top:1.2rem">
<thead><tr><th>Siglum</th><th>Scans</th><th>Exemplar (stemma)</th><th>From ω</th><th>Own variants</th><th>Corrections</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table>
{WNOTE}<p class="muted" style="margin-top:1.2rem">Order of the stemma, left to right. Counts are computed from the collation by <code>scripts/04_build_site_data.py</code>.</p>
'''
    write("witnesses/", page("witnesses/", f'Witnesses · {CFG["title"]}', body, "witness-index"))


def chip2(i):
    """Link from a page two levels deep (witness/X/ or node/x/)."""
    if i in W:
        return f'<a class="chip" href="../../witness/{i}/">{esc(i)}</a>'
    return f'<a class="chip hypo" href="../../node/{NODE_SLUG[i]}/">{esc(i)}</a>'


def chip_idx(i):
    if i in W:
        return f'<a class="chip" href="{i}/">{esc(i)}</a>'
    return f'<a class="chip hypo" href="../node/{NODE_SLUG[i]}/">{esc(i)}</a>'



def w_section():
    """Static account of how W was placed (numbers from site/data/w.json, made by scripts/08_place_w.py)."""
    r = WJ["ranking"]; top = r[0]
    n = WJ["units_used"]; dep = WJ["departures_from_omega"]
    bs = WJ["branch_support"]["weighted"]
    rows = "".join(
        f'<tr><td>{chip2(x["c"])}</td><td class="num">{x["cost_unweighted"]}</td><td class="num">{x["cost_weighted"]}</td>'
        f'<td><span class="bar" style="width:{x["support_weighted"]*7:.1f}rem"></span>{x["support_weighted"]*100:.0f}%</td></tr>' for x in r[:8])
    ev = []
    for node, rowsx in WJ["evidence"].items():
        have = sum(1 for e in rowsx if e["w"] == e["reading"]); tot = len(rowsx)
        ev.append(f'<tr><td>{chip2(node)}</td><td class="num">{have} of {tot}</td></tr>')
    tbl = "".join(f'<tr><th scope="row">{chip2(t["w"])}</th><td class="num">{t["same"]}</td><td class="num">{t["diff"]}</td><td class="num">{t["shared_departures"]}</td></tr>'
                  for t in sorted(WJ["table"], key=lambda t: (t["diff"], t["w"])))
    dep_rows = []
    for uid in WJ["departure_units"]:
        u = UNITS[uid]; rd = WJ["readings"][uid]
        who = next((x for x in u["readings"] if x["n"] == rd["n"]), None)
        carriers = ", ".join(esc(c) for c in who["w"]) if who else "no copy"
        dep_rows.append(f'<tr><td><span class="smallcaps">{esc(uid)}</span></td><td>{esc(rd["t"] or "∅")}</td><td>{esc(u["omega"] or "∅")}</td><td>{carriers}</td></tr>')
    priv = "; ".join(f'{esc(u)}: <i>{esc(t)}</i>' for u, t in WJ["private_text"].items())
    return f'''
<div class="placement">
<h2 id="placement">Where W sits on the tree</h2>
<div class="blind-note"><b>A blind test.</b> W is the editor’s own copy. It was not in McCollum’s collation or in the stemma software’s input, and the tree was not changed for it. The line-by-line reading was made from the scan without access to the collation; W was then collated against the finished tree. The tree is exactly the one on the home page; W is drawn on it afterwards.</div>
<div class="blind-note"><b>Result, against the editor’s own account.</b> The editor reports that W was copied directly from the original model, not from any copy in the tree. On the stemma that puts W beside ω (both descend from Ω), outside α and β. The placement below does not find this: it puts W on the {top["c"]} branch. Two causes show in the tables. Ω is not a candidate, because the tree carries no reading for it. And W differs from ω at only {next(x["cost_unweighted"] for x in r if x["c"]=="ω")} units, so {top["c"]} ({top["cost_unweighted"]} differences) beats ω by {next(x["cost_unweighted"] for x in r if x["c"]=="ω") - top["cost_unweighted"]} unit{"s" if next(x["cost_unweighted"] for x in r if x["c"]=="ω") - top["cost_unweighted"]!=1 else ""}. The figure “nearest to {top["c"]}” measures how close W is to the texts the method had; it does not show that W descends from {top["c"]}. This test missed, and the page keeps the placement as the method produced it.</div>
<p>W reads like the archetype at {n - dep} of the {n} variation units where its reading is also found in the tradition, and departs from ω at {dep}. {len(WJ["units_private"])} further unit{"s" if len(WJ["units_private"])!=1 else ""} carr{"ies" if len(WJ["units_private"])==1 else "y"} a reading no other copy has ({priv}); such readings say nothing about descent and are left out of the counts.</p>
<p>Each known text is tried as W’s exemplar: the cost is the number of units at which W’s reading differs from it. “Weighted” counts each difference by McCollum’s class (common 1, medium 5, rare 10). The last column resamples the {n} units {WJ["bootstrap_replicates"]:,} times, with weights, and gives the share of resamplings in which that text stays nearest (ties split).</p>
<table><thead><tr><th>Candidate exemplar</th><th>Differences</th><th>Weighted</th><th>Nearest in resamplings</th></tr></thead><tbody>{rows}</tbody></table>
<p>By branch: {", ".join(f"{k} {v*100:.0f}%" for k, v in sorted(bs.items(), key=lambda kv: -kv[1]))}. The branch figure adds the resamplings won by any text on that branch (α, β), or by ω alone.</p>
<h3>Readings found only in one clade</h3>
<p>For each reconstructed ancestor, the readings that its descendants carry and no other copy does (the evidence behind each node on its own page), and how many of them W has.</p>
<table><thead><tr><th>Ancestor</th><th>Exclusive readings W carries</th></tr></thead><tbody>{"".join(ev)}</tbody></table>
<h3>Where W departs from the archetype</h3>
<table><thead><tr><th>Unit</th><th>W reads</th><th>ω reads</th><th>Also read by</th></tr></thead><tbody>{"".join(dep_rows)}</tbody></table>
<h3>W against each surviving copy</h3>
<p>“Same” and “differ” count units where both readings are known; “shared departures” counts the units where W and that copy agree against ω. A copy that W had copied would show almost no differences; the best surviving copy still differs from W at {min(t["diff"] for t in WJ["table"])} units.</p>
<table><thead><tr><th>Copy</th><th>Same</th><th>Differ</th><th>Shared departures</th></tr></thead><tbody>{tbl}</tbody></table>
<h3>What this does and does not show</h3>
<ul>
<li>With {dep} departures from ω, the evidence is thin. The method can say on which side of the first split W falls; it cannot say which copy or ancestor W is nearest within the {top["c"]} branch beyond what the table shows.</li>
<li>The nearest text is a reconstruction ({chip2(top["c"])}), not a surviving copy. A copy that closely follows its exemplar leaves little to go on, whoever its exemplar was.</li>
<li>The only check on the placement is the editor’s statement that W was copied from the original. No record of who copied from whom is part of this edition, and the statement has not been checked against one.</li>
<li>W’s transcription was made by a model from the scan and has not been proofread. A misread letter can move a reading from one column to another; the line-by-line view lets you check the scan.</li>
</ul>
</div>'''

def witness_page(w):
    d = WIT[w]
    blind = bool(d.get("blind"))
    idx = W.index(w) if not blind else len(W)
    prev_w, next_w = (W[(idx - 1) % len(W)], W[(idx + 1) % len(W)]) if not blind else (W[-1], W[0])
    par = d["parent"]
    kids = d["children"]
    sides = "".join(f'<button type="button" class="btn" data-side="{s}" aria-pressed="{"true" if i == 0 else "false"}">{"Recto" if s=="r" else "Verso"}</button>'
                    for i, s in enumerate(d["scans"]))
    corr_legend = '<span><i class="l-k"></i>corrected by the copyist (see first hand)</span>' if d["corrector"] else ""
    first_toggle = ('<div class="seg" role="group" aria-label="Hand">'
                    '<button type="button" data-hand="corr" aria-pressed="true">Corrected</button>'
                    '<button type="button" data-hand="first" aria-pressed="false">First hand</button></div>') if d["corrector"] else ""
    extra = f'<dt>Reading from outside the tree</dt><dd>{", ".join(chip2(x) for x in d["extrastemmatic"])} (dashed link)</dd>' if d["extrastemmatic"] else ""
    if blind:
        rel_html = (f'<div><dt>Status</dt><dd>The editor’s copy; not in the collation</dd></div>'
                    f'<div><dt>Placed on</dt><dd>{chip2(C["w"]["parent"])} branch, {C["w"]["branch_support"][C["w"]["parent"]]*100:.0f}% of resamplings · <a href="#placement">how</a></dd></div>')
    else:
        rel_html = (f'<div><dt>Exemplar</dt><dd>{chip2(par) if par else "–"}</dd></div>'
                    f'<div><dt>Copied by</dt><dd>{"".join(chip2(k) for k in kids) if kids else "no surviving copy"}</dd></div>'
                    f'{extra}'
                    f'<div><dt>Neighbours</dt><dd><a href="../{prev_w}/">← {prev_w}</a> &nbsp; <a href="../{next_w}/">{next_w} →</a></dd></div>')
    if blind:
        tx_note = "W was not collated by McCollum. Its normalised text was made here by aligning the model’s reading of the scan to ω, word by word (<code>scripts/08_place_w.py</code>); the “Line by line” view shows the reading itself. See <a href=\"../../method/#placing-w\">Method</a>."
    else:
        tx_note = "The transcription is the normalised collation text of this copy: punctuation and capitals are removed, and each word is the reading the collation records for this siglum. The “Line by line” view shows the model’s reading of the scan, as written. See <a href=\"../../method/#status\">Method</a> for what has been checked."
    body = f'''
<div class="running-head"><a href="../" style="color:inherit;text-decoration:none">Witnesses</a> · {"a nineteenth copy, placed afterwards" if blind else f"{idx+1} of {len(W)}"}</div>
<div class="wit-head">
<span class="siglum-big">{esc(w)}</span>
<dl class="relatives">
{rel_html}
</dl>
</div>
<div class="reader" id="witness" data-w="{w}">
<section class="facs" aria-label="Facsimile">
<div class="facs-tabs">{sides}<span class="muted" style="margin-left:auto;font-size:.9rem">scroll or pinch to zoom</span></div>
<div class="viewer-wrap"><div class="viewer" id="viewer"></div></div>
<p class="facs-note">Scan of the copy, class tradition, University of Antwerp Library, October 2026. <a href="../../scans/{w}_r.jpg">Original JPEG</a>{"" if "v" not in d["scans"] else f' · <a href="../../scans/{w}_v.jpg">verso</a>'}.</p>
</section>
<section aria-label="Transcription">
<div class="toolbar">
<div class="seg hide" id="view-seg" role="group" aria-label="Kind of transcription"><button type="button" data-view="norm" aria-pressed="true">Normalised</button><button type="button" data-view="dipl" aria-pressed="false">Line by line</button></div>
{first_toggle}
<label><input type="checkbox" id="t-dev" checked> Mark departures from ω</label>
<label><input type="checkbox" id="t-var"> Underline every variation unit</label>
<span class="grow"></span>
<span class="seg" role="group" aria-label="Export"><button type="button" data-export="txt">TXT</button><button type="button" data-export="json">JSON</button><button type="button" data-export="tei">TEI</button></span>
</div>
<div class="legend"><span><i class="l-d"></i>differs from the reconstructed archetype ω</span><span>∅ omitted</span><span>⟦lac.⟧ lacuna</span>{corr_legend}</div>
<div class="dipl hide" id="dipl" aria-live="polite"></div>
<div class="tx show-dev" id="tx">{sentences_html(d["final"], corr={u for u, r in C["cells"].items() if "f" in r[w]})}</div>
<div class="panel hide" id="unit-panel" aria-live="polite"></div>
<h2>About this copy</h2>
<table class="facts">
<tr><th>Departures from ω</th><td class="num">{d["deviations_from_archetype"]}</td></tr>
<tr><th>Departures from its exemplar</th><td class="num">{len(d["own_variants"]) if par and par!="Ω" and not blind else "–"}</td></tr>
<tr><th>Omissions</th><td class="num">{d["omissions"]}</td></tr>
<tr><th>Corrections by the copyist</th><td class="num">{d["corrections"]}</td></tr>
<tr><th>Lacunae (illegible or off the scan)</th><td class="num">{d["lacunae"]}</td></tr>
</table>
<p class="src" style="margin-top:1rem">{tx_note}</p>
</section>
</div>
{w_section() if blind else ""}
<script type="application/json" id="boot">{json.dumps({"w": w, "scans": d["scans"]})}</script>
'''
    write(f"witness/{w}/", page(f"witness/{w}/", f'Witness {w} · {CFG["title"]}', body, "witness",
          head='<script src="../../vendor/osd/openseadragon.min.js" defer></script>'))


def node_page(i):
    n = NODES[i]
    slug = NODE_SLUG[i]
    gloss = n.get("gloss") or ""
    if not n.get("text"):
        extra = {"Ω": "The author’s text, in 1345. It cannot be recovered from these copies: the stemma only reaches back to the archetype ω.",
                 "λ": "A lost source outside the tree. The dashed link says that some readings in B come from a different exemplar than the one B was otherwise copied from."}[i]
        body = f'<div class="running-head">Ancestor</div><h1><i>{esc(i)}</i></h1><p class="lede">{esc(gloss)}</p><p class="col">{esc(extra)}</p>'
        write(f"node/{slug}/", page(f"node/{slug}/", f'{i} · {CFG["title"]}', body, "node"))
        return
    par = n["parent"]
    segs = []
    for s in n["text"]:
        pass
    # build segments with units from apparatus order via corpus witness (same unit order)
    ref = WIT[W[0]]["final"]
    sents = []
    for sref, sent in zip(ref, n["text"]):
        seg = []
        for text, uid, flag in sref["seg"]:
            if not uid:
                seg.append([text, 0, 0]); continue
            t = n["readings"].get(uid, "")
            pt = None
            if par and par in NODES and NODES[par].get("readings"):
                pt = NODES[par]["readings"].get(uid)
            change = 1 if (pt is not None and re.sub(r"\s+", " ", pt.lower()).strip() != re.sub(r"\s+", " ", t.lower()).strip()) else 0
            seg.append([t, uid, change])
        sents.append({"s": sref["s"], "seg": seg})
    srcs = n.get("sources", {})
    n_soft = sum(1 for v in srcs.values() if v == "software")
    n_der = len(srcs) - n_soft
    sup = n.get("support")
    exact = n.get("exact_units") or []
    if sup:
        sup_txt = f"{sup:.0%} of 10,000 resamples (run on the unweighted tree)"
    elif i == "δ":
        sup_txt = "none: the bootstrap ran on the unweighted analysis, where this grouping does not appear. It comes from the weighted tree."
    elif i == "ω":
        sup_txt = "not applicable: ω is where the tree is rooted, by judgment"
    else:
        sup_txt = "not reported for this clade"
    ex_txt = (", ".join(f'<a href="../../variants/#{esc(u)}">{esc(UNITS[u]["omega"] if UNITS[u]["omega"] else u)}</a>' for u in exact)
              if exact else "none. No variation unit has a reading carried by all and only these copies.") if i != "ω" else None
    body = f'''
<div class="running-head">Reconstructed ancestor</div>
<div class="wit-head"><span class="siglum-big"><i>{esc(i)}</i></span>
<dl class="relatives">
<div><dt>Stands for</dt><dd>{esc(gloss)}</dd></div>
<div><dt>Descends from</dt><dd>{chip2(par) if par else "–"}</dd></div>
<div><dt>Passes to</dt><dd>{"".join(chip2(k) for k in n["children"])}</dd></div>
<div><dt>Bootstrap support</dt><dd class="num">{sup_txt}</dd></div>
</dl></div>
<div class="col"><p>This text is not a surviving document. It is the text the stemma requires at this node. {n_soft} of {len(srcs)} readings come straight from the stemma software’s solution; {n_der} are derived here by majority of the copies below this node, with ties settled by the parent’s reading. Readings that differ from the parent’s are shaded.</p></div>
<div class="reader" id="witness" data-node="{esc(i)}">
<section><div class="tx show-dev" id="tx">{sentences_html(sents)}</div></section>
<section><div class="panel hide" id="unit-panel" aria-live="polite"></div>
<div class="panel" id="node-help"><h3>Clade</h3><p>Surviving copies below this node:</p><p>{"".join(chip2(c) for c in n["clade"])}</p>{f"<h3>Readings shared by exactly these copies</h3><p>{ex_txt}</p>" if ex_txt else ""}</div></section>
</div>
<script type="application/json" id="boot">{json.dumps({"node": i})}</script>
'''
    write(f"node/{slug}/", page(f"node/{slug}/", f'{i} · {CFG["title"]}', body, "node"))


# ------------------------------------------------------------------- text ----
def text_page():
    om = NODES["ω"]
    ref = WIT[W[0]]["final"]
    sents = []
    for sref, sent in zip(ref, om["text"]):
        seg = [[t, u, 0] if u else [t, 0, 0] for t, u, f in sref["seg"]]
        seg = [[om["readings"][u], u, 0] if u else [t, 0, 0] for t, u, f in sref["seg"]]
        sents.append({"s": sref["s"], "seg": seg})
    body = f'''
<div class="running-head">The text</div><h1>Philobiblon, chapter XVII</h1>
<div class="col"><p class="lede">The reconstructed text of the archetype ω, the last common ancestor of all eighteen copies. A dagger (†) marks the {len(C["contested"])} places where the two main branches of the tree disagree, so the tree alone cannot say what ω read; the editor’s note, where there is one, argues the case. Every underlined passage is a variation unit: a place where the copies disagree. Select one to see the readings, the witnesses that carry them, and the editor’s reasoning.</p></div>
<div class="reader">
<section>
<div class="toolbar"><label><input type="checkbox" id="t-var" checked> Underline variation units</label>
<span class="grow"></span>
<span class="seg" role="group" aria-label="Export"><button type="button" data-export="txt">TXT</button></span></div>
<div class="legend"><span><i class="l-c"></i>common (sound, letter)</span><span><i class="l-m"></i>medium (pragmatic)</span><span><i class="l-r"></i>rare (semantic)</span></div>
<div class="tx show-var" id="tx">{sentences_html(sents, contested=True)}</div></section>
<section class="facs"><div class="panel" id="unit-panel" aria-live="polite"><h3>Variation unit</h3><p class="muted">Select an underlined passage.</p></div>
<div id="mini-stemma" class="figure-stemma" style="margin-top:1rem"></div></section>
</div>
<script type="application/json" id="boot">{json.dumps({"text": True})}</script>
'''
    write("text/", page("text/", f'The text · {CFG["title"]}', body, "text"))


def shell(path, title, body, pid, boot=None):
    b = body + (f'<script type="application/json" id="boot">{json.dumps(boot)}</script>' if boot else "")
    write(path, page(path, f'{title} · {CFG["title"]}', b, pid))


def static_pages():
    PLACING = ""
    if WJ:
        PLACING = f'''<h2 id="placing-w">Placing W</h2>
<p>W is a copy made by the editor that the collation does not include. Its sheet was read line by line from the scan by a model that had no access to the collation or the tree. The words were then aligned to the archetype ω, and W’s reading at each of the {WJ["units_total"]} variation units was matched to the readings the tradition already has ({WJ["units_used"]} units usable; {len(WJ["units_private"])} private; the heading’s first unit and any unit whose readings are spelled alike are left out). Each reconstructed ancestor and each surviving copy was then tried as W’s exemplar, scored by the number of units where W differs from it, and the units were resampled to see how stable the nearest candidate is. The tree was neither rebuilt nor changed. W has no character error rate, because there is no collation of W to compare with, and no person has proofread its reading. After the placement was made, the editor said that W was copied directly from the original model; the method had put it on the β branch instead, and the page reports that as a miss. The full account, with the tables, is on <a href="../witness/W/#placement">W’s page</a>.</p>'''
    cs = [v["cer"] for v in REP["witnesses"].values()] or [0]
    cer_mean, cer_min, cer_max = sum(cs) / len(cs), min(cs), max(cs)
    thr = REP.get("threshold", .12)
    n_sides = len(REP["sides"]); n_linked = sum(1 for v in REP["sides"].values() if v.get("linked"))
    wl = ", ".join(W)
    shell("synopsis/", "Synopsis", '''
<div class="running-head">Synopsis</div><h1>Every copy against every variation unit</h1>
<div class="col"><p class="lede">Rows are variation units, columns are witnesses, in the order of the stemma, so that a clade shows as a block of shared cells. Empty cells agree with the archetype ω. Shading follows the editor’s three classes of change.</p></div>
<div class="filters" id="syn-filters"></div>
<div class="syn-wrap"><table class="syn" id="syn"></table></div>
<div class="legend" style="margin-top:.8rem"><span><i style="background:#eadfce"></i>common</span><span><i style="background:var(--blue-soft)"></i>medium</span><span><i style="background:#dfb9b1"></i>rare</span><span><i style="background:repeating-linear-gradient(135deg,var(--paper-3) 0 3px,transparent 3px 6px)"></i>omitted</span><span><i style="background:var(--paper-3)"></i>lacuna</span></div>
''', "synopsis")
    shell("variants/", "Variants", '''
<div class="running-head">Variants</div><h1>Follow a variation unit through the tree</h1>
<div class="col"><p class="lede">Choose a variation unit. The tree lights the copies that carry each reading, so a reading that sits in one clade reads as evidence of descent, and one that appears in scattered places reads as coincidence or contamination.</p></div>
<div class="filters" id="var-filters"></div>
<div class="split"><ul class="ulist" id="ulist"></ul>
<div><div class="panel" id="unit-panel"></div><div class="figure-stemma" id="mini-stemma" style="margin-top:1rem"></div></div></div>
''', "variants")
    shell("compare/", "Compare", '''
<div class="running-head">Compare</div><h1>Two copies, word by word</h1>
<div class="filters"><label>From <select id="cmp-a"></select></label><label>to <select id="cmp-b"></select></label>
<label><input type="checkbox" id="cmp-first"> first hands only</label><span id="cmp-count" class="muted"></span></div>
<div class="diff-out col" id="cmp-out" style="max-width:48rem"></div>
<p class="src">Deleted words are those of the first copy, inserted words those of the second. The comparison uses the normalised collation text.</p>
''', "compare")
    shell("search/", "Search", '''
<div class="running-head">Search</div><h1>Search the copies</h1>
<div class="filters"><input type="search" id="q" placeholder="a word or phrase, e.g. frost" size="30" aria-label="Search text">
<label>in <select id="q-w"><option value="">all witnesses</option></select></label>
<label><input type="checkbox" id="q-var"> only where a copy differs from ω</label></div>
<p class="muted" id="q-count"></p>
<ol class="results col" id="q-out" style="max-width:48rem"></ol>
''', "search")
    write("method/", page("method/", f'Method · {CFG["title"]}', f'''
<div class="running-head">Method</div><h1>How the edition was made</h1>
<div class="col">
<p class="lede">The edition is generated from data by scripts kept in the repository. Nothing on these pages was typed in by hand except the prose.</p>
<h2>The experiment</h2>
<p>On 15 October 2026 the class of <i>Text as Data</i> became a scriptorium. Each student copied a prescribed text by hand, once, in one sitting, without proofreading, striking a mistake with a single line and carrying on. Some copied the base text. Others copied those copies. Each sheet carries a siglum and no name. The scans were made in the University Library on 22 October.</p>
<p>The text is chapter XVII of Richard de Bury’s <i>Philobiblon</i> (1345) in E. C. Thomas’s translation (1888). Both are in the public domain.</p>
<h2>From scan to collation</h2>
<p>Joey McCollum, who gave the guest lecture on stemmatology on 3 December 2026, collated the eighteen copies into a TEI critical apparatus of {n_units} variation units and classed each change by its likely cause. The edition takes that apparatus as its backbone (<a href="../data/apparatus.json">derived JSON</a>) and rebuilds the full text of every copy from it, in two layers: the first hand and the corrected text.</p>
<table class="facts"><thead><tr><th>Class</th><th>Weight</th><th>What changed</th></tr></thead><tbody>
{"".join(f'<tr><td>{esc(k)}</td><td class="num">{v["weight"]}</td><td>{esc(v["description"])}</td></tr>' for k, v in C["weights"].items())}
</tbody></table>
<h2>The stemma</h2>
<p>The stemma software worked from the same collation and returns an unrooted tree. Two runs exist: one unweighted, one weighting each change by the editor’s class (common 1, medium 5, rare 10). The solution files and the bootstrap (10,000 replicates) belong to the unweighted run. The final stemma follows the weighted tree in one place that matters: only the weighted tree groups B E F J with L N Q (node δ), so δ has no bootstrap figure and no reading carried by exactly its members. McCollum then oriented it by judgment, treated some copies as exemplars of others (T for V, A for M, L for N and Q, F for E, J and B, P for C, R for U), and drew one dashed link for a reading in B that does not follow its exemplar. This edition reproduces that final stemma and lets the reader test it variant by variant.</p>
<p>Greek letters mark nodes that no copy survives to represent: Ω the origin, ω the archetype, α β γ δ κ the intermediate ancestors, λ an outside source. Their texts are reconstructed: where the software’s node covers the same copies, its reading is used; elsewhere the majority of the copies below the node decides, and a tie goes to the parent. Each node page states how many readings came from which source. The stemma files in the lecture repository were produced from an earlier state of the apparatus: {len(C['software_mismatches'])} of the software’s readings have no counterpart in the current apparatus, so the node readings for those units are derived here instead (they are listed in <code>data/derived/stemma.json</code>).</p>
<h2 id="status">What has been checked</h2>
<p>This is a working edition, and the page says what is and is not verified.</p>
<ul>
<li><b>Verified by script:</b> every copy resolves to exactly one reading at every variation unit, except where the apparatus records a lacuna, an ambiguity or leaves the copy unlisted. {len(C["discrepancies"])} such cases are listed below.</li>
<li><b>Read by a model, compared with the collation:</b> every side has a line-by-line reading made by a language model from the scan (six Claude Sonnet 5.5 sessions, each told not to look at any collation), with struck and inserted words marked as the copyist wrote them. Mean character error rate against the collation: <b>{cer_mean:.1%}</b> over the 18 copies (range {cer_min:.1%}–{cer_max:.1%}). This measures agreement with the collation, not truth: both are readings of the same handwriting. <b>No person has yet proofread these readings</b>, and no hand-typed ground truth exists yet.</li>
<li><b>Linking to the scan:</b> line positions come from an automatic detector (ink projection); which band carries which line comes from the model. The model that built this edition (not a person) checked the positions by eye on eight sides where the ink in each band correlated worst with line length, after the final band geometry was fixed, and compared every side numerically: the number of lines read matches the number of bands on 34 of 35 sides, and on the 35th (V verso) only an empty last band was dropped. A person should still look. A side is linked only when its reading is within {thr:.0%} of the collation ({n_linked} of {n_sides} sides). V’s figure leaves out its two heading lines, which the collation does not record.</li>
<li><b>Not claimed:</b> which person copied from which. The cards that record this were not available to the editor, so the tree is evidence for descent and nothing more.</li>
</ul>
{PLACING}<h3>Where the source apparatus is inconsistent</h3>
<ul class="src">{"".join(f"<li>{esc(x)}</li>" for x in C["discrepancies"])}{"".join(f"<li>{esc(x)}</li>" for x in C["repairs"])}</ul>
<h2>Digital, not digitised</h2>
<p>Print any page and what remains is a list of words. What goes missing: the zoomable scan; the switch between first hand and corrected text; the tree that lights up for any reading; the synopsis that can be filtered and reordered; the word-level comparison of any two copies; the search; the export. The edition’s argument, that a family tree is built from errors and can be taken apart error by error, exists only in those interactions.</p>
</div>''', "method"))
    write("about/", page("about/", f'About · {CFG["title"]}', f'''
<div class="running-head">About</div><h1>About this edition</h1>
<div class="col">
<p class="lede">An edition of a text that was copied on purpose, so that its transmission could be studied.</p>
<h2>Why this object</h2>
<p>Medieval texts survive in copies, hardly ever in the author’s own hand. Scholars rebuild the family tree of the copies from their shared and diverging mistakes, and then use the tree to reconstruct the text. That method is old (Lachmann), it was reshaped by biology (phylogenetics), and its results are almost never checkable, because nobody knows what really happened. An artificial tradition is a place where we can watch the method work on a small scale. It is also a record of how eighteen people, given the same page, each introduced their own small differences.</p>
<h2>What the edition claims</h2>
<p>A stemma is a claim made from errors alone. The edition’s claim is that this makes it inspectable: for each node, which readings were assumed; for each reading, which copies carry it; for each copy, which readings it adds to its exemplar’s.</p>
<h2>Credits</h2>
<p>The class tradition was set up by Mike Kestemont and Sofie Moors for <i>Text as Data</i>, MA Digital Text Analysis, University of Antwerp. The critical apparatus, the stemmatic analysis and the final stemma are the work of Joey McCollum (KU Leuven), published under CC BY 4.0 in <a href="https://github.com/jjmccollum/text-as-data-2026-lecture">text-as-data-2026-lecture</a>. The scans were made in the University Library. The copyists are anonymous; each is a siglum. The edition design draws on the Huygens Institute’s <i>Vincent van Gogh: The Letters</i>.</p>
<p>Edited by {esc(CFG["editor"])}.</p>
<h2 id="rights">Rights</h2>
<ul>
<li><b>Text:</b> Richard de Bury (d. 1345); translation by E. C. Thomas, 1888. Both public domain.</li>
<li><b>Scans and handwriting:</b> made for a class exercise; published by siglum, without names. A copyist who prefers that their sheet be withdrawn can ask the course teachers, and the edition rebuilds without it.</li>
<li><b>Data and text of this edition:</b> CC BY 4.0. Code: MIT. Third-party material (Joey McCollum’s data, EB Garamond, OpenSeadragon) keeps its own licence; see <code>THIRD_PARTY.md</code>.</li>
</ul>
<h2>Use of AI</h2>
<p>The pipeline, the site code and the first outline of the argument were produced with Claude (Anthropic), working inside the editor’s repository. The editor approved the plan before any code was written and is responsible for the argument. A dated record of what the model did and what has been checked by the editor is in <a href="{CFG["repo"]}/blob/main/ai-use.md"><code>ai-use.md</code></a>.</p>
</div>''', "about"))
    write("cite/", page("cite/", f'Cite · {CFG["title"]}', f'''
<div class="running-head">Cite</div><h1>How to cite</h1>
<div class="col"><p>{esc(CFG["editor"])}, <i>{esc(CFG["title"])}: a digital edition</i> (University of Antwerp, 2027). {esc(CFG["url"])}</p>
<p>When using the collation, trees or reconstructions, also cite Joey McCollum, <i>Text as Data 2026 lecture materials</i>, CC BY 4.0.</p>
<p class="muted">A DOI will be added when the release is deposited on Zenodo.</p></div>''', "cite", ))


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    for sub in ("css", "js", "fonts", "vendor", "img", "data"):
        if (SITE / sub).exists():
            shutil.copytree(SITE / sub, DIST / sub)
    (DIST / "data").mkdir(exist_ok=True)
    shutil.copy(ROOT / "data/derived/apparatus.json", DIST / "data/apparatus.json")
    (DIST / "scans").mkdir()
    for f in (ROOT / "data/raw/scans").glob("*.jpg"):
        shutil.copy(f, DIST / "scans" / f.name)
    (DIST / ".nojekyll").write_text("")
    landing(); witness_index(); text_page(); static_pages()
    for w in W: witness_page(w)
    if WJ: witness_page("W")
    for i in NODE_SLUG: node_page(i)
    size = sum(f.stat().st_size for f in DIST.rglob("*") if f.is_file())
    print(f"dist/: {len(list(DIST.rglob('*.html')))} pages, {size/1e6:.1f} MB")
    assert size < 100e6, "site exceeds the 100 MB ceiling"


main()
