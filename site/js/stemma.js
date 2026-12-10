// Draw the stemma as SVG from corpus.nodes. Layout: coordinates of the final stemma (McCollum), scaled.
import { esc, SLUG, ROOT } from "./lib.js";

const SVGNS = "http://www.w3.org/2000/svg";
const el = (n, a = {}, parent) => {
  const e = document.createElementNS(SVGNS, n);
  for (const k in a) e.setAttribute(k, a[k]);
  if (parent) parent.append(e);
  return e;
};

export function drawStemma(host, C, opts = {}) {
  const { mode = "real", onSelect, lit = new Set(), note, link = true, compact = false } = opts;
  host.innerHTML = "";
  // copy W is placed on the tree afterwards (scripts/08_place_w.py): draw it as a test case on a dashed edge
  const nodes = { ...C.nodes }, edges = [...C.edges];
  if (C.w && opts.showW !== false) {
    const par = nodes[C.w.parent] || nodes["β"];
    const kids = Object.values(nodes).filter(n => n.parent === par.id).map(n => n.x);
    const wx = kids.length ? Math.max(...kids) + 2 : par.x, wy = par.y - 2;
    nodes.W = { id: "W", kind: "extant", blind: true, x: Math.max(wx, par.x + 2) > 8 ? 8 : Math.max(wx, par.x + 2), y: wy, ancestors: [par.id, ...par.ancestors], gloss: "" };
    edges.push({ from: par.id, to: "W", type: "placement" });
  }
  const ids = Object.keys(nodes);
  const xs = ids.map(i => nodes[i].x), ys = ids.map(i => nodes[i].y);
  const sx = compact ? 27 : 36, sy = compact ? 30 : 38, pad = 34;
  const minx = Math.min(...xs), maxx = Math.max(...xs), miny = Math.min(...ys), maxy = Math.max(...ys);
  const W = (maxx - minx) * sx + pad * 2, H = (maxy - miny) * sy + pad * 2;
  const X = i => (nodes[i].x - minx) * sx + pad, Y = i => (maxy - nodes[i].y) * sy + pad;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, class: `stemma mode-${mode}`, role: "group", "aria-label": "Stemma" }, host);
  const eg = el("g", {}, svg), ng = el("g", {}, svg);
  const edgeEls = [];
  for (const e of edges) {
    const x1 = X(e.from), y1 = Y(e.from), x2 = X(e.to), y2 = Y(e.to), my = (y1 + y2) / 2;
    const p = el("path", { d: `M${x1},${y1} C${x1},${my} ${x2},${my} ${x2},${y2}`, class: "edge" + (e.type === "contamination" ? " contam" : e.type === "placement" ? " placed" : "") }, eg);
    edgeEls.push({ e, p });
  }
  const nodeEls = {};
  for (const i of ids) {
    const n = nodes[i], ext = n.kind === "extant";
    const g = el("g", { class: `node ${ext ? "extant" : "hypo"}${n.blind ? " blind" : ""}`, tabindex: 0, role: link ? "link" : "button", "aria-label": ext ? `Witness ${i}` : `Ancestor ${i}: ${n.gloss || ""}`, transform: `translate(${X(i)},${Y(i)})` }, ng);
    el("circle", { r: compact ? 12 : 15 }, g);
    const t = el("text", {}, g); t.textContent = i;
    nodeEls[i] = g;
    const activate = () => {
      if (onSelect) return onSelect(i);
      if (link) location.href = ext ? `${ROOT}witness/${i}/` : `${ROOT}node/${SLUG[i]}/`;
    };
    g.addEventListener("click", activate);
    g.addEventListener("keydown", ev => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); activate(); } });
    const over = () => {
      const anc = new Set([i, ...n.ancestors]);
      edgeEls.forEach(({ e, p }) => { p.classList.toggle("hot", e.type === "descent" && anc.has(e.to) && anc.has(e.from)); });
      ids.forEach(k => { nodeEls[k].classList.toggle("hot", anc.has(k)); });
      if (note) note.textContent = describe(C, i);
    };
    const out = () => {
      edgeEls.forEach(({ p }) => p.classList.remove("hot"));
      ids.forEach(k => nodeEls[k].classList.remove("hot"));
      if (note && opts.idle) note.textContent = opts.idle;
    };
    g.addEventListener("mouseenter", over); g.addEventListener("focus", over);
    g.addEventListener("mouseleave", out); g.addEventListener("blur", out);
  }
  const api = {
    svg,
    setMode(m) { svg.classList.remove("mode-real", "mode-recon"); svg.classList.add("mode-" + m); },
    light(set, sel) {
      for (const i of ids) { nodeEls[i].classList.toggle("lit", set.has(i)); nodeEls[i].classList.toggle("sel", i === sel); }
      svg.classList.toggle("has-lit", set.size > 0);
    },
  };
  api.light(lit);
  return api;
}

export function describe(C, i) {
  if (i === "W") return `W: the editor’s own copy, not in the collation. Placed afterwards on the ${C.w.parent} branch (${(C.w.branch_support[C.w.parent] * 100).toFixed(0)}% of resamplings put it nearest ${C.w.parent}). Dashed: the method’s placement. The editor copied W from the original model, so the placement missed.`;
  const n = C.nodes[i];
  if (n.kind === "extant") {
    const w = C.wit[i];
    const par = w.parent;
    return `${i}: copied from ${par}${C.wit[par] ? "" : " (reconstructed)"}; ${w.children.length ? "exemplar of " + w.children.join(", ") : "no surviving copy descends from it"}. ${w.deviations_from_archetype} readings differ from ω.`;
  }
  const s = n.support ? ` Support ${(n.support * 100).toFixed(0)}%.` : "";
  return `${i}: ${n.gloss || ""}.${s}`;
}
