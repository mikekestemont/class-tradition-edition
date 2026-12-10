// Shared helpers for the edition: data loading, text rendering, unit panel, word diff, export.
export const ROOT = document.querySelector('meta[name="root"]').content;
export const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
export const norm = t => (t || "").toLowerCase().replace(/\s+/g, " ").trim();
export const SLUG = { "Ω": "origin", "ω": "omega", "α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "κ": "kappa", "λ": "lambda" };
export const sentLabel = s => s === "incipit" ? "Head" : s;
export const strip = w => w.replace(/[*ᶜ]$/, "");

let _corpus;
export async function corpus() {
  if (!_corpus) _corpus = fetch(ROOT + "data/corpus.json").then(r => r.json());
  return _corpus;
}

export const witHref = (C, i) => C.wit[i] ? `${ROOT}witness/${i}/` : `${ROOT}node/${SLUG[i]}/`;
export const chip = (C, i, extra = "") =>
  `<a class="chip${C.wit[i] ? "" : " hypo"} ${extra}" href="${witHref(C, i)}">${esc(i)}</a>`;

export function segHtml(C, seg, corr) {
  return seg.map(([text, uid, flag]) => {
    if (!uid) return esc(text);
    const u = C.units.find(x => x.id === uid);
    const cls = ["v", "c-" + (u?.cls || "Common")];
    if (flag === 1) cls.push("is-dev");
    if (flag === 2) cls.push("is-om");
    if (flag === 3) cls.push("is-lac");
    if (flag === 4) cls.push("is-amb");
    if (corr?.has(uid)) cls.push("is-corr");
    return `<button type="button" class="${cls.join(" ")}" data-u="${esc(uid)}">${esc(text)}</button>`;
  }).filter(Boolean).join(" ");
}
export const sentencesHtml = (C, sents, corr) => sents.map(s =>
  `<div class="sent${s.s === "incipit" ? " is-incipit" : ""}"><span class="sn">${esc(sentLabel(s.s))}</span><span class="st">${segHtml(C, s.seg, corr)}</span></div>`).join("\n");

export const segText = seg => seg.map(x => x[0]).filter(Boolean).join(" ").replace(/\s+/g, " ").trim();
export const witText = (C, w, layer = "final") => (C.wit[w][layer] || C.wit[w].final).map(s => ({ s: s.s, text: segText(s.seg) }));
export const omegaText = C => C.nodes["ω"].text;

const CLS = { Common: "common: a slip of sound or letter shape", Medium: "medium: a change of word that still makes sense", Rare: "rare: a change of meaning" };

// Render the panel for one variation unit. `focus` is a witness or node whose reading is marked.
export function unitPanel(C, panel, uid, { focus, onReading, selected } = {}) {
  const own = focus && !C.witnesses.includes(focus) ? C.cells[uid]?.[focus] : null;   // a copy placed afterwards (W)
  const u = C.units.find(x => x.id === uid);
  if (!u) return;
  panel.classList.remove("hide");
  const sent = C.sentences.includes(u.s) ? sentLabel(u.s) : u.s;
  const rd = u.readings.map(r => {
    const ws = r.w.map(strip);
    const mine = (focus && ws.includes(focus)) || (own && own.n && own.n === r.n);
    const wl = r.w.map(x => `<a class="chip${C.wit[strip(x)] ? "" : " hypo"}" href="${witHref(C, strip(x))}" title="${x.endsWith("*") ? "first hand" : x.endsWith("ᶜ") ? "corrector" : ""}">${esc(x)}</a>`).join("");
    const label = r.ty === "om" ? "omitted" : r.t || "—";
    return `<div class="rdg"><button type="button" class="v${selected === r.n ? " sel" : ""}" data-rdg="${esc(r.n)}"><span class="rt">${r.ty === "om" ? "∅ " : ""}${esc(label)}</span></button>
      <span class="ty">${r.ty === "main" ? "" : esc(r.ty)}${mine ? " · this witness" : ""}</span>
      <div class="rw">${wl}</div></div>`;
  }).join("");
  const dt = u.details.length ? `<div class="rdg"><span class="ty">not decidable between readings</span>${u.details.map(d => `<div><span class="rt">${esc(d.t || "lacuna")}</span> <span class="ty">${esc(d.ty)}${d.target.length ? " (" + d.target.join(" or ") + ")" : ""}</span> ${d.w.map(x => chip(C, x)).join("")}</div>`).join("")}</div>` : "";
  const notes = u.notes.map(n => `<div class="note">${esc(n)}<div class="src">Editor’s note, Joey McCollum</div></div>`).join("");
  panel.innerHTML = `<h3>Sentence ${esc(sent)} · <span class="smallcaps">${esc(u.id)}</span></h3>
    <p class="src" style="margin-top:-.4rem">${esc(CLS[u.cls] || u.cls || "")}${u.wt ? ` · weight ${u.wt}` : ""} · ω reads <i>${esc(u.omega || "—")}</i></p>${C.contested?.includes(u.id) ? `<div class="note">The two main branches of the tree (α and β) carry different readings here, so the tree alone does not fix the reading of ω.</div>` : ""}${rd}${own && !own.n ? `<div class="note">${esc(focus)} has a reading no other copy has here: <i>${esc(own.t || "—")}</i>.</div>` : ""}${dt}${notes}
    <p class="src"><a href="${ROOT}variants/#${esc(u.id)}">Open in the variant explorer</a></p>`;
  if (onReading) panel.querySelectorAll("[data-rdg]").forEach(b => b.addEventListener("click", () => onReading(b.dataset.rdg)));
}

// ---- word diff (longest common subsequence) -----------------------------------
export function wordDiff(a, b) {
  const x = a.split(/\s+/).filter(Boolean), y = b.split(/\s+/).filter(Boolean);
  const m = x.length, n = y.length;
  const L = Array.from({ length: m + 1 }, () => new Uint16Array(n + 1));
  for (let i = m - 1; i >= 0; i--) for (let j = n - 1; j >= 0; j--)
    L[i][j] = x[i].toLowerCase() === y[j].toLowerCase() ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
  const out = []; let i = 0, j = 0;
  while (i < m && j < n) {
    if (x[i].toLowerCase() === y[j].toLowerCase()) { out.push(["=", y[j]]); i++; j++; }
    else if (L[i + 1][j] >= L[i][j + 1]) out.push(["-", x[i++]]); else out.push(["+", y[j++]]);
  }
  while (i < m) out.push(["-", x[i++]]); while (j < n) out.push(["+", y[j++]]);
  return out;
}

// ---- export ----------------------------------------------------------------------
export function download(name, mime, content) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([content], { type: mime }));
  a.download = name; document.body.append(a); a.click(); a.remove();
}
const LIC = "CC BY 4.0, https://creativecommons.org/licenses/by/4.0/";
export function exportWitness(C, w, layer, kind) {
  const sents = C.wit[w][layer] || C.wit[w].final;
  if (kind === "txt") {
    return download(`class-tradition-${w}-${layer}.txt`, "text/plain;charset=utf-8",
      `Witness ${w} (${layer === "first" ? "first hand" : "corrected"}), The Class Tradition. Normalised collation text. ${LIC}\n\n` +
      sents.map(s => `${sentLabel(s.s)}\t${segText(s.seg)}`).join("\n") + "\n");
  }
  if (kind === "json") {
    return download(`class-tradition-${w}.json`, "application/json", JSON.stringify({
      witness: w, license: LIC, layer, exemplar: C.wit[w].parent, sentences: sents.map(s => ({ id: s.s, text: segText(s.seg), segments: s.seg.map(([t, u, f]) => ({ text: t, unit: u || null, flag: f })) }))
    }, null, 1));
  }
  const body = sents.map(s => `<s n="${esc(s.s)}">${s.seg.map(([t, u, f]) => !u ? esc(t) :
    `<seg type="variation-unit" corresp="#${esc(u)}"${f === 1 ? ' ana="#differs-from-archetype"' : ""}>${f === 2 ? '<gap reason="omitted"/>' : f === 3 ? '<gap reason="lacuna"/>' : esc(t)}</seg>`).join(" ")}</s>`).join("\n      ");
  download(`class-tradition-${w}.xml`, "application/xml", `<?xml version="1.0" encoding="UTF-8"?>
<TEI xmlns="http://www.tei-c.org/ns/1.0">
  <teiHeader><fileDesc>
    <titleStmt><title>The Class Tradition: witness ${w}</title></titleStmt>
    <publicationStmt><availability><licence target="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</licence></availability></publicationStmt>
    <sourceDesc><p>Normalised collation text derived from the apparatus by Joey McCollum (CC BY 4.0); layer: ${layer}.</p></sourceDesc>
  </fileDesc></teiHeader>
  <text><body><p>
      ${body}
  </p></body></text>
</TEI>
`);
}
