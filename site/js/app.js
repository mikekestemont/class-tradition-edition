// Page controllers. One module, dispatching on <body data-page>.
import { ROOT, esc, norm, strip, corpus, chip, sentencesHtml, segText, witText, omegaText, unitPanel, wordDiff, exportWitness, download, sentLabel } from "./lib.js";
import { drawStemma, describe } from "./stemma.js";

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const page = document.body.dataset.page;
const boot = JSON.parse($("#boot")?.textContent || "{}");

const pages = {
  async landing() {
    const C = await corpus();
    const note = $("#stemma-note"), idle = note.textContent;
    const st = drawStemma($("#stemma-host"), C, { mode: "real", note, idle });
    $$(".stemma-controls [data-mode]").forEach(b => b.addEventListener("click", () => {
      $$(".stemma-controls [data-mode]").forEach(x => x.setAttribute("aria-pressed", x === b));
      st.setMode(b.dataset.mode);
    }));
  },

  async witness() {
    const C = await corpus();
    const w = boot.w;
    const tx = $("#tx"), panel = $("#unit-panel");
    const corr = new Set(Object.keys(C.cells).filter(u => C.cells[u][w].f));
    let layer = "final", side = boot.scans[0];
    const render = () => {
      const sents = layer === "first" ? C.wit[w].first : C.wit[w].final;
      tx.innerHTML = sentencesHtml(C, sents, corr);
      tx.classList.toggle("hand-first", layer === "first");
    };
    render();
    $$("[data-hand]").forEach(b => b.addEventListener("click", () => {
      layer = b.dataset.hand;
      $$("[data-hand]").forEach(x => x.setAttribute("aria-pressed", x === b));
      render();
    }));
    $("#t-dev").addEventListener("change", e => tx.classList.toggle("show-dev", e.target.checked));
    $("#t-var").addEventListener("change", e => tx.classList.toggle("show-var", e.target.checked));
    tx.addEventListener("click", e => {
      const b = e.target.closest(".v"); if (!b) return;
      $$(".v.sel", tx).forEach(x => x.classList.remove("sel")); b.classList.add("sel");
      unitPanel(C, panel, b.dataset.u, { focus: w });
    });
    $$("[data-export]").forEach(b => b.addEventListener("click", () => exportWitness(C, w, layer, b.dataset.export)));
    // facsimile, and the line-by-line view when lines have been read for this witness
    let LINES = {};
    try { LINES = await fetch(ROOT + "data/lines.json").then(r => r.ok ? r.json() : {}); } catch (e) { }
    const hasLines = boot.scans.some(s => LINES[`${w}_${s}`]);
    const dipl = $("#dipl"); let view = "norm";
    const showLines = () => {
      const d = LINES[`${w}_${side}`];
      if (!d) { dipl.innerHTML = '<p class="dn">No line reading for this side.</p>'; return; }
      const cer = d.cer == null ? "n/a" : (d.cer * 100).toFixed(1) + "%";
      const fmt = t => esc(t).replace(/\[-(.*?)-\]/g, "<del>$1</del>").replace(/\[\+(.*?)\+\]/g, "<ins>$1</ins>");
      dipl.innerHTML = `<p class="dn">${d.linked ? "Each line is tied to its place on the scan: point at a line to see where it is." : "This side is not linked to the scan: the reading differs from the collation too much to trust the line positions."}
        ${d.cer == null ? "Read from the scan by a model. There is no collation of this copy to compare with, and no person has checked the reading." : `Read from the scan by a model and compared with the collation (character error rate ${cer} on this side). Not yet checked by a person.`} <del>Struck</del> and <ins>inserted</ins> words are marked as the copyist wrote them.</p>` +
        d.lines.map((l, i) => `<div class="ln${d.linked ? "" : " unlinked"}" data-i="${i}"><span class="no">${l.band ?? "·"}</span><span>${fmt(l.text)}</span></div>`).join("");
    };
    const setView = v => {
      view = v;
      $$("[data-view]").forEach(x => x.setAttribute("aria-pressed", x.dataset.view === v));
      tx.classList.toggle("hide", v === "dipl"); dipl.classList.toggle("hide", v !== "dipl");
      $(".viewer-wrap").classList.toggle("lines", v === "dipl");
      if (v === "dipl") showLines();
    };
    if (hasLines) {
      $("#view-seg").classList.remove("hide");
      $$("[data-view]").forEach(b => b.addEventListener("click", () => setView(b.dataset.view)));
    }
    const addOverlays = viewer => {
      const d = LINES[`${w}_${side}`];
      if (!d || !d.linked) return;
      d.lines.forEach((l, i) => {
        if (l.y0 == null) return;
        const el = document.createElement("div"); el.className = "band idle"; el.dataset.i = i;
        viewer.addOverlay(el, new OpenSeadragon.Rect(l.x0 / d.w, l.y0 / d.w, (l.x1 - l.x0) / d.w, (l.y1 - l.y0) / d.w));
        el.addEventListener("mouseenter", () => mark(i, true)); el.addEventListener("mouseleave", () => mark(i, false));
      });
    };
    const mark = (i, on) => {
      $$(`.band[data-i="${i}"]`).forEach(x => x.classList.toggle("on", on));
      $$(`.dipl .ln[data-i="${i}"]`).forEach(x => { x.classList.toggle("on", on); if (on && view === "dipl") x.scrollIntoView({ block: "nearest" }); });
    };
    dipl.addEventListener("mouseover", e => { const l = e.target.closest(".ln"); if (l) mark(+l.dataset.i, true); });
    dipl.addEventListener("mouseout", e => { const l = e.target.closest(".ln"); if (l) mark(+l.dataset.i, false); });
    const open = sd => {
      if (!window.OpenSeadragon) return setTimeout(() => open(sd), 100);
      window._v?.destroy();
      window._v = OpenSeadragon({
        id: "viewer", prefixUrl: ROOT + "vendor/osd/images/", showNavigator: true, navigatorPosition: "BOTTOM_RIGHT",
        navigatorSizeRatio: .16, gestureSettingsMouse: { scrollToZoom: true },
        tileSources: { type: "image", url: `${ROOT}img/scans/${w}_${sd}.webp` }, maxZoomPixelRatio: 3, visibilityRatio: .6,
      });
      window._v.addHandler("open", () => addOverlays(window._v));
    };
    open(side);
    $$("[data-side]").forEach(b => b.addEventListener("click", () => {
      side = b.dataset.side;
      $$("[data-side]").forEach(x => x.setAttribute("aria-pressed", x === b));
      open(side);
      if (view === "dipl") showLines();
    }));
  },

  async node() {
    const C = await corpus();
    const tx = $("#tx"), panel = $("#unit-panel");
    tx.addEventListener("click", e => {
      const b = e.target.closest(".v"); if (!b) return;
      $$(".v.sel", tx).forEach(x => x.classList.remove("sel")); b.classList.add("sel");
      unitPanel(C, panel, b.dataset.u, { focus: boot.node });
      $("#node-help")?.classList.add("hide");
    });
  },

  async text() {
    const C = await corpus();
    const tx = $("#tx"), panel = $("#unit-panel");
    const mini = drawStemma($("#mini-stemma"), C, { showW: false, mode: "real", compact: true, link: false, onSelect: i => { location.href = (C.wit[i] ? `${ROOT}witness/${i}/` : `${ROOT}node/${{ "ω": "omega", "α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "κ": "kappa", "λ": "lambda", "Ω": "origin" }[i]}/`); } });
    $("#t-var").addEventListener("change", e => tx.classList.toggle("show-var", e.target.checked));
    const choose = (uid, n) => {
      const u = C.units.find(x => x.id === uid);
      const r = u.readings.find(x => x.n === n) || u.readings[0];
      mini.light(new Set(r.w.map(strip)));
      unitPanel(C, panel, uid, { selected: r.n, onReading: m => choose(uid, m) });
    };
    tx.addEventListener("click", e => {
      const b = e.target.closest(".v"); if (!b) return;
      $$(".v.sel", tx).forEach(x => x.classList.remove("sel")); b.classList.add("sel");
      choose(b.dataset.u, null);
    });
    $('[data-export="txt"]').addEventListener("click", () => download("class-tradition-archetype.txt", "text/plain;charset=utf-8",
      "Reconstructed archetype (ω), The Class Tradition. CC BY 4.0. Collation and node readings after Joey McCollum.\n\n" + omegaText(C).map(s => `${sentLabel(s.s)}\t${s.text}`).join("\n") + "\n"));
  },

  async synopsis() {
    const C = await corpus();
    const table = $("#syn"), fl = $("#syn-filters");
    const sents = C.sentences;
    fl.innerHTML = `<label>Sentence <select id="f-s"><option value="">all</option>${sents.map(s => `<option>${esc(s)}</option>`).join("")}</select></label>
      <label>Class <select id="f-c"><option value="">all</option><option>Common</option><option>Medium</option><option>Rare</option></select></label>
      <label>Order <select id="f-o"><option value="tree">stemma</option><option value="abc">alphabetical</option></select></label>
      <label><input type="checkbox" id="f-first"> first hand</label>
      <label><input type="checkbox" id="f-only"> only units where a copy has an own variant</label>
      <label>Highlight <select id="f-h"><option value="">nothing</option>${C.witnesses.map(w => `<option>${w}</option>`).join("")}</select> own variants</label>
      <span class="muted" id="f-n"></span>`;
    const draw = () => {
      const fs = $("#f-s").value, fc = $("#f-c").value, ord = $("#f-o").value, first = $("#f-first").checked, only = $("#f-only").checked, hl = $("#f-h").value;
      const ws = ord === "abc" ? [...C.witnesses].sort() : C.witnesses;
      let html = `<thead><tr><th scope="col">Variation unit</th>${ws.map(w => `<th scope="col"><a href="${ROOT}witness/${w}/">${w}</a></th>`).join("")}</tr></thead><tbody>`;
      let cur = null, n = 0;
      const ownOf = hl ? new Set(C.wit[hl].own_variants) : null;
      for (const u of C.units) {
        if (fs && u.s !== fs) continue;
        if (fc && u.cls !== fc) continue;
        if (only && !ws.some(w => C.wit[w].own_variants.includes(u.id))) continue;
        if (u.s !== cur) { cur = u.s; html += `<tr class="sent-row"><th colspan="${ws.length + 1}">${esc(sentLabel(u.s))}</th></tr>`; }
        n++;
        html += `<tr><th scope="row" title="${esc(u.id)}"><a href="${ROOT}variants/#${esc(u.id)}" style="color:inherit;text-decoration:none">${esc(u.omega || "∅")}</a></th>`;
        for (const w of ws) {
          let c = C.cells[u.id][w];
          if (first && c.f) c = { ...c, ...c.f };
          const same = c.k === "ok" && norm(c.t) === norm(u.omega);
          let cls = "", g = "";
          if (c.k === "om") { cls = "om"; g = "∅"; }
          else if (c.k === "lac") { cls = "lac"; g = "–"; }
          else if (c.k === "none") { cls = "lac"; g = "n/r"; }
          else if (c.k === "amb") { cls = "amb diff cls-" + u.cls; g = "?"; }
          else if (same) { cls = "same"; g = "·"; }
          else { cls = "diff cls-" + u.cls; g = c.n || "≠"; }
          if (ownOf && ownOf.has(u.id)) cls += " hl";
          const tip = c.k === "om" ? "omitted" : c.k === "lac" ? "lacuna" : c.k === "none" ? "not recorded in the apparatus" : c.t;
          html += `<td class="${cls}" data-tip="${esc(w + ": " + tip)}"><span class="g">${esc(g)}</span></td>`;
        }
        html += "</tr>";
      }
      table.innerHTML = html + "</tbody>";
      $("#f-n").textContent = `${n} units`;
    };
    fl.addEventListener("change", draw); draw();
    const tip = document.createElement("div"); tip.className = "tip hide"; document.body.append(tip);
    table.addEventListener("mousemove", e => {
      const td = e.target.closest("td[data-tip]");
      if (!td) { tip.classList.add("hide"); return; }
      tip.textContent = td.dataset.tip; tip.classList.remove("hide");
      tip.style.left = Math.min(e.clientX + 14, innerWidth - 300) + "px"; tip.style.top = e.clientY + 16 + "px";
    });
    table.addEventListener("mouseleave", () => tip.classList.add("hide"));
  },

  async variants() {
    const C = await corpus();
    const list = $("#ulist"), panel = $("#unit-panel"), fl = $("#var-filters");
    fl.innerHTML = `<input type="search" id="v-q" placeholder="filter by word" aria-label="Filter units"><label>Class <select id="v-c"><option value="">all</option><option>Common</option><option>Medium</option><option>Rare</option></select></label><label>Sentence <select id="v-s"><option value="">all</option>${C.sentences.map(s => `<option>${esc(s)}</option>`).join("")}</select></label>`;
    const mini = drawStemma($("#mini-stemma"), C, { showW: false, mode: "real", link: false, onSelect: i => { location.href = C.wit[i] ? `${ROOT}witness/${i}/` : "#"; } });
    let current = null;
    const choose = (uid, n) => {
      current = uid;
      const u = C.units.find(x => x.id === uid);
      const r = u.readings.find(x => x.n === n) || u.readings.find(x => norm(x.t) === norm(u.omega)) || u.readings[0];
      mini.light(new Set(r.w.map(strip)));
      unitPanel(C, panel, uid, { selected: r.n, onReading: m => choose(uid, m) });
      $$("#ulist button").forEach(b => b.setAttribute("aria-current", b.dataset.u === uid));
      history.replaceState(null, "", "#" + uid);
    };
    const draw = () => {
      const q = norm($("#v-q").value), c = $("#v-c").value, s = $("#v-s").value;
      list.innerHTML = C.units.filter(u => (!c || u.cls === c) && (!s || u.s === s) &&
        (!q || u.readings.some(r => norm(r.t).includes(q)) || u.id.includes(q)))
        .map(u => `<li><button type="button" data-u="${esc(u.id)}" aria-current="${u.id === current}"><span class="m">${esc(sentLabel(u.s))} · ${esc(u.cls)} · ${u.readings.length} readings</span>${esc(u.omega || "∅")}</button></li>`).join("");
    };
    fl.addEventListener("input", draw);
    list.addEventListener("click", e => { const b = e.target.closest("[data-u]"); if (b) choose(b.dataset.u); });
    draw();
    const h = decodeURIComponent(location.hash.slice(1));
    choose(C.units.find(u => u.id === h) ? h : C.units[0].id);
    $(`#ulist [data-u="${CSS.escape(current)}"]`)?.scrollIntoView({ block: "nearest" });
  },

  async compare() {
    const C = await corpus();
    const opts = ["ω", ...C.witnesses].map(w => `<option>${w}</option>`).join("");
    const a = $("#cmp-a"), b = $("#cmp-b"); a.innerHTML = b.innerHTML = opts;
    const q = new URLSearchParams(location.search);
    a.value = q.get("a") || "ω"; b.value = q.get("b") || C.witnesses[0];
    const full = (w, first) => w === "ω" ? C.nodes["ω"].text.map(s => s.text).join("\n") : (first && C.wit[w].first ? C.wit[w].first : C.wit[w].final).map(s => segText(s.seg)).join("\n");
    const run = () => {
      const first = $("#cmp-first").checked, out = [];
      const sa = w => w === "ω" ? C.nodes["ω"].text.map(s => s.text) : (first && C.wit[w].first ? C.wit[w].first : C.wit[w].final).map(s => segText(s.seg));
      const A = sa(a.value), B = sa(b.value); let ins = 0, del = 0;
      for (let i = 0; i < C.sentences.length; i++) {
        const d = wordDiff(A[i], B[i]);
        ins += d.filter(x => x[0] === "+").length; del += d.filter(x => x[0] === "-").length;
        out.push(`<p><span class="sn smallcaps muted" style="margin-right:.6rem">${esc(sentLabel(C.sentences[i]))}</span>${d.map(([k, t]) => k === "=" ? esc(t) : k === "+" ? `<ins>${esc(t)}</ins>` : `<del>${esc(t)}</del>`).join(" ")}</p>`);
      }
      $("#cmp-out").innerHTML = out.join("");
      $("#cmp-count").textContent = `${del} words only in ${a.value}, ${ins} only in ${b.value}`;
      history.replaceState(null, "", `?a=${encodeURIComponent(a.value)}&b=${encodeURIComponent(b.value)}`);
    };
    [a, b, $("#cmp-first")].forEach(x => x.addEventListener("change", run)); run();
  },

  async search() {
    const C = await corpus();
    const sel = $("#q-w"); sel.innerHTML += ["ω", ...C.witnesses].map(w => `<option>${w}</option>`).join("");
    const run = () => {
      const q = norm($("#q").value), ws = sel.value ? [sel.value] : ["ω", ...C.witnesses], onlyVar = $("#q-var").checked;
      if (q.length < 2) { $("#q-out").innerHTML = ""; $("#q-count").textContent = "Type at least two letters."; return; }
      const hits = [];
      for (const w of ws) {
        const sents = w === "ω" ? C.nodes["ω"].text.map(s => ({ s: s.s, text: s.text, dev: false })) :
          C.wit[w].final.map(s => ({ s: s.s, text: segText(s.seg), dev: s.seg.some(x => x[2] === 1 && norm(x[0]).includes(q)) }));
        for (const s of sents) {
          const i = s.text.toLowerCase().indexOf(q);
          if (i < 0 || (onlyVar && !s.dev)) continue;
          const a = Math.max(0, i - 45), e = Math.min(s.text.length, i + q.length + 60);
          hits.push(`<li><a class="chip${w === "ω" ? " hypo" : ""}" href="${w === "ω" ? ROOT + "node/omega/" : ROOT + "witness/" + w + "/"}">${w}</a> <span class="smallcaps muted">${esc(sentLabel(s.s))}</span> … ${esc(s.text.slice(a, i))}<mark>${esc(s.text.slice(i, i + q.length))}</mark>${esc(s.text.slice(i + q.length, e))} …</li>`);
        }
      }
      $("#q-count").textContent = `${hits.length} passages`;
      $("#q-out").innerHTML = hits.slice(0, 400).join("");
    };
    ["input", "change"].forEach(ev => $(".filters").addEventListener(ev, run));
    const q = new URLSearchParams(location.search).get("q"); if (q) { $("#q").value = q; run(); }
  },
};

(pages[page] || (() => { }))();
