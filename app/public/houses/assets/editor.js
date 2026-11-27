// Edit house data (2026-11-27): the numbers the generator styles and plans houses with, in a panel next to the model.
// Loaded after worldmap.js, which hands over what it shares as window.MIG.
//
//  Style tab   pick a style (the selected house's, to start), change colours, roof, windows and materials, watch the
//              sketch, and either change that style or save the result as a new style of your own;
//  Rooms tab   the target area of each room kind (m²); the planner scales a floor's rooms together to fit the footprint;
//  footer      what you changed, and Save · Save and restyle this house · Save and regenerate this house.
//
// Under `npm run app` the panel reads and writes architecture/data/house-data.json through the run bridge
// (GET/POST /api/data → architecture/pipeline/housedata.py, which checks and clamps every value). Anywhere else (GitHub
// Pages) it reads the bundled copy (./data/house-data.json) and offers the file as a download, with the command to run.
const ready = window.MIG ? Promise.resolve() : new Promise(r => window.addEventListener("mig-ready", r, { once: true }));
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const clone = o => JSON.parse(JSON.stringify(o));
const GUIDE = "https://github.com/Dankcode/Geo-voxel/blob/main/docs/EDIT-HOUSE-DATA.md";
const ROOF_NAME = { side_gable: "Side gable", front_gable: "Front gable", cross_gable: "Cross gable", hip: "Hip", low_gable: "Low gable",
  saltbox: "Saltbox", shed: "Shed (one slope)", mansard: "Mansard", gambrel: "Gambrel (barn)", a_frame: "A-frame", flat: "Flat" };
const nice = v => ROOF_NAME[v] || String(v).replace(/_/g, " ").replace(/^./, c => c.toUpperCase());

const css = `
#hd-open{background:var(--sheet)!important}
.hdsheet{width:min(430px,calc(100% - 24px));padding-bottom:0;display:flex;flex-direction:column}
.hdsheet[hidden]{display:none}
.hdsheet .hd-body{flex:1;overflow:auto;padding-bottom:10px}
.hd-tabs{display:flex;border:1px solid var(--rule);border-radius:6px;overflow:hidden;margin:8px 0 4px}
.hd-tabs button{flex:1;font:500 12.5px var(--body);color:var(--ink);background:transparent;border:0;padding:7px 8px;cursor:pointer}
.hd-tabs button+button{border-left:1px solid var(--rule)}
.hd-tabs button[aria-selected="true"]{background:var(--ink);color:var(--sheet)}
.hd-step{display:inline-grid;place-items:center;width:18px;height:18px;border-radius:50%;background:var(--accent);color:var(--accent-ink);font:600 11px var(--mono);margin-right:6px}
.hd-mode{display:grid;gap:4px;margin:6px 0;font-size:12.5px}
.hd-mode label{display:flex!important;gap:6px;align-items:center;color:var(--ink)!important;font-size:12.5px!important}
.hd-mode input[type=radio]{width:auto}
.hd-f{display:grid;grid-template-columns:118px minmax(0,1fr) 22px;gap:6px;align-items:center;margin:3px 0;font-size:12px}
.hd-f>span{color:var(--muted)}
.hd-f.changed>span{color:var(--ink);font-weight:600}
.hd-f.changed>span::after{content:" •";color:var(--accent)}
.hd-f input[type=color]{padding:0 2px;height:28px}
.hd-f .rng{display:grid;grid-template-columns:minmax(0,1fr) 62px;gap:6px;align-items:center}
.hd-f .rng.c{grid-template-columns:minmax(0,1fr)}
.hd-f .rst{border:0;background:transparent;color:var(--muted);cursor:pointer;font-size:14px;padding:0}
.hd-f .rst[hidden]{visibility:hidden;display:block!important}
.hd-sketch{background:var(--paper);border:1px solid var(--rule);border-radius:8px;margin:6px 0 2px;display:block;width:100%;height:auto}
.hd-cap{font:10.5px var(--mono);color:var(--muted);margin:0 0 4px}
.hd-rooms td input{width:74px}
.hd-rooms tr.changed td:first-child{font-weight:600}
.hd-foot{border-top:1px solid var(--rule);padding:8px 0 10px;background:var(--sheet)}
.hd-foot .chg{font-size:12px;color:var(--muted);margin:0 0 6px;max-height:84px;overflow:auto}
.hd-foot .chg b{color:var(--ink)}
.hd-foot .acts{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:6px 0 4px}
.hd-foot .acts .wbtn{width:100%;justify-content:center;text-align:center}
.hd-foot a{color:var(--accent)}
`;
document.head.insertAdjacentHTML("beforeend", `<style>${css}</style>`);

let D = null;                 // housedata.py --dump: fields, styles, rooms, data (your file)
let work = null;              // your file as it will be saved: { styles: {key: entry}, rooms: {kind: m²} }
let draft = null;             // the style being edited: { src, mode: "edit"|"new", name, values }
let live = false;             // the changes can be saved and applied: run bridge (npm run app) or the in-browser generator
let mode = "static";          // "local": npm run app · "browser": gen-worker.js in this page · "static": download only
let tab = "style";

function mergeLocal(stored) {   // your house data kept in this browser, on top of the bundled values
  const data = stored || { styles: {}, rooms: {} };
  for (const [k, e] of Object.entries(data.styles || {})) {
    const own = D.styles[k], base = D.styles[e.based_on] || own;
    if (!base) continue;
    const values = Object.assign({}, own?.builtin ? own.defaults : (D.styles[e.based_on]?.defaults || base.values));
    for (const [f, v] of Object.entries(e)) if (f in D.fields) values[f] = v;
    D.styles[k] = { values, builtin: !!own?.builtin, name: e.name || own?.name, defaults: own?.defaults || null };
  }
  for (const [k, r] of Object.entries(D.rooms)) r.value = data.rooms?.[k] ?? r.default;
  D.data = clone(data);
  D.file = "this browser's storage";
}

async function load() {
  const B = await MIG.bridge();
  mode = B?.ok ? "local" : (await MIG.genManifest()) ? "browser" : "static";
  live = mode !== "static";
  try {
    D = await (await fetch(mode === "local" ? "/api/data" : "./data/house-data.json", { cache: "no-store" })).json();
  } catch { D = null; }
  if (D && mode === "browser") mergeLocal(await MIGLocal.get("house-data"));
  if (D) {
    work = clone(D.data || { styles: {}, rooms: {} });
    MIG.setCustomStyles(Object.entries(D.styles).filter(([, s]) => !s.builtin).map(([k, s]) => [k, s.name || nice(k)]));
  }
}
const loaded = ready.then(load);

// ---------- the button and the panel ----------
await ready;
const seg = document.getElementById("seg-x");
seg.insertAdjacentHTML("beforeend", `<button id="hd-open" aria-expanded="false" aria-controls="hd" title="Change colours, roofs, windows and room sizes">Edit house data</button>`);
document.querySelector("main").insertAdjacentHTML("beforeend", `<section id="hd" class="rgsheet hdsheet" hidden aria-label="Edit house data"></section>`);
const panel = document.getElementById("hd"), openBtn = document.getElementById("hd-open");
function show(on) {
  panel.hidden = !on; openBtn.setAttribute("aria-expanded", String(on));
  if (on) {
    const rg = document.getElementById("rg"); if (rg && !rg.hidden) document.getElementById("rg-open").click();
    render(true);
  }
}
openBtn.addEventListener("click", e => { e.stopPropagation(); show(panel.hidden); });
document.getElementById("rg-open")?.addEventListener("click", () => { if (!panel.hidden) show(false); });
document.addEventListener("keydown", e => { if (e.key === "Escape" && !panel.hidden) show(false); });
new MutationObserver(() => {
  const h = MIG.house(MIG.curKey());
  openBtn.hidden = !h;                                   // houses only; high-rises have their own facade options
  if (!panel.hidden && (!h || panel.dataset.key !== MIG.curKey())) { if (h) render(true); else show(false); }
}).observe(document.getElementById("list"), { subtree: true, attributes: true, attributeFilter: ["aria-current"] });

// ---------- values ----------
const builtinOf = key => {                               // the shipped values a style's changes are measured against
  const s = D.styles[key]; if (!s) return null;
  if (s.builtin) return s.defaults;
  const b = work.styles[key]?.based_on || D.data.styles[key]?.based_on;
  return b && D.styles[b] ? D.styles[b].defaults : s.values;
};
const same = (a, b) => (typeof a === "number" || typeof b === "number") ? Math.abs(+a - +b) < 1e-6 : String(a ?? "none") === String(b ?? "none");
function startDraft(src) {
  const s = D.styles[src];
  const values = clone(s.values);
  const e = work.styles[src];                            // unsaved edits from this session win
  if (e) for (const [f, v] of Object.entries(e)) if (f in D.fields) values[f] = v;
  draft = { src, mode: s.builtin ? "new" : "edit", name: s.builtin ? `My ${MIG.styleName(src).toLowerCase()}` : (s.name || nice(src)), values };
}
const slug = n => ("my_" + String(n).toLowerCase().replace(/^my[\s_-]+/, "").replace(/[^a-z]+/g, "_").replace(/^_+|_+$/g, "")).slice(0, 31) || "my_style";
function draftKey() {
  if (draft.mode === "edit") return draft.src;
  let k = slug(draft.name), i = 0;
  while (D.styles[k]?.builtin) k = slug(draft.name).slice(0, 29) + "_" + "bcdefghijk"[i++];
  return k;
}
function commitDraft() {                                 // the draft → work.styles (only what differs from the shipped values)
  const key = draftKey();
  const base = draft.mode === "edit" ? builtinOf(draft.src) : (D.styles[draft.src].builtin ? D.styles[draft.src].defaults : builtinOf(draft.src));
  const e = {};
  if (draft.mode === "new" || !D.styles[key]?.builtin) {
    e.based_on = draft.mode === "new" ? (D.styles[draft.src].builtin ? draft.src : (work.styles[draft.src]?.based_on || draft.src)) : (work.styles[key]?.based_on);
    e.name = draft.name;
  }
  for (const f of Object.keys(D.fields)) if (!same(draft.values[f], base?.[f])) e[f] = draft.values[f];
  const nf = Object.keys(e).filter(f => f in D.fields).length;
  if (!nf && (D.styles[key]?.builtin || !D.data.styles[key])) delete work.styles[key]; else work.styles[key] = e;
  return key;
}
function changes() {
  const out = [];
  for (const [k, e] of Object.entries(work.styles)) {
    const fs = Object.keys(e).filter(f => f in D.fields);
    const label = e.name || MIG.styleName(k);
    out.push(`<b>${esc(label)}</b>${e.based_on && !D.styles[k]?.builtin ? ` (your style, from ${esc(MIG.styleName(e.based_on))})` : " (built-in style, changed)"}: ${fs.length ? fs.map(f => esc(D.fields[f].label.split(" (")[0].toLowerCase())).join(", ") : "no changes yet"}`);
  }
  const rs = Object.keys(work.rooms);
  if (rs.length) out.push(`<b>Room sizes</b>: ${rs.map(k => `${esc(D.rooms[k].label.toLowerCase())} ${work.rooms[k]} m²`).join(", ")}`);
  return out;
}

// ---------- the sketch: a front elevation that follows the style's numbers ----------
function sketch(v) {
  const W = 400, H = 230, g = 22, s = 26;                // 1 m = 26 px
  const wall = 10 * s, x0 = (W - wall) / 2, st = v.storey * s, rz = v.raise_ * s, base = H - g;
  const top = base - rz - 2 * st, pitch = Math.min(72, Math.max(0, v.pitch)) * Math.PI / 180, e = Math.min(1.5, v.eave) * s;
  const ridge = Math.min(150, Math.tan(pitch) * (wall / 2 + e));
  const roof = (() => {
    const L = x0 - e, R = x0 + wall + e, c = W / 2, t = top;
    switch (v.roof) {
      case "flat": return `<rect x="${x0 - 4}" y="${t - 14}" width="${wall + 8}" height="14"/>`;
      case "shed": return `<polygon points="${L},${t} ${R},${t - Math.min(90, Math.tan(pitch) * (wall + 2 * e))} ${R},${t}"/>`;
      case "hip": case "side_gable": case "low_gable": {
        const hh = Math.min(110, Math.tan(pitch) * 4 * s), inset = v.roof === "hip" ? Math.min(wall / 2 - 10, hh / Math.max(0.2, Math.tan(pitch))) : 0;
        return `<polygon points="${L},${t} ${R},${t} ${R - inset},${t - hh} ${L + inset},${t - hh}"/>`;
      }
      case "gambrel": { const k = ridge * 0.62; return `<polygon points="${L},${t} ${L + wall * 0.12},${t - k} ${c},${t - ridge * 0.95} ${R - wall * 0.12},${t - k} ${R},${t}"/>`; }
      case "mansard": { const k = Math.min(80, ridge * 0.8); return `<polygon points="${L},${t} ${L + 14},${t - k} ${R - 14},${t - k} ${R},${t}"/><rect x="${L + 14}" y="${t - k - 6}" width="${R - L - 28}" height="6"/>`; }
      case "saltbox": return `<polygon points="${L},${t} ${c - wall * 0.15},${t - ridge} ${R},${t + st * 0.55} ${R},${t}"/>`;
      case "a_frame": return `<polygon points="${L - 20},${base - rz} ${c},${t - ridge * 1.2} ${R + 20},${base - rz}"/>`;
      default: return `<polygon points="${L},${t} ${c},${t - ridge} ${R},${t}"/>`;           // front / cross gable
    }
  })();
  const pat = { clapboard: `<pattern id="cl" width="8" height="7" patternUnits="userSpaceOnUse"><path d="M0 6.5H8" stroke="#000" stroke-opacity=".14"/></pattern>`,
    board_batten: `<pattern id="cl" width="11" height="8" patternUnits="userSpaceOnUse"><path d="M10.5 0V8" stroke="#000" stroke-opacity=".16"/></pattern>`,
    brick: `<pattern id="cl" width="12" height="6" patternUnits="userSpaceOnUse"><path d="M0 5.5H12M6 0V3M0 3V6" stroke="#fff" stroke-opacity=".28"/></pattern>`,
    stone: `<pattern id="cl" width="22" height="12" patternUnits="userSpaceOnUse"><path d="M0 11.5H22M11 0V6M0 6H22M3 6V12" stroke="#000" stroke-opacity=".13"/></pattern>`,
    shingle: `<pattern id="cl" width="7" height="6" patternUnits="userSpaceOnUse"><path d="M0 5.5H7M3.5 0V5.5" stroke="#000" stroke-opacity=".12"/></pattern>` }[v.cladding] || "";
  const wins = [];
  const ww = v["window.w"] * s, wh = v["window.h"] * s, sp = Math.max(ww + 6, v["window.spacing"] * s), kind = v["window.kind"];
  const n = Math.max(1, Math.floor((wall - 30) / sp)), wx0 = W / 2 - (n - 1) * sp / 2;
  for (let fl = 0; fl < 2; fl++) {
    const yb = base - rz - fl * st - v["window.sill"] * s;
    for (let i = 0; i < n; i++) {
      const cx = wx0 + i * sp;
      if (fl === 0 && Math.abs(cx - W / 2) < sp / 2 && n > 1) continue;                    // the door's bay
      const x = cx - ww / 2, y = yb - Math.min(wh, st - 14);
      const hgt = yb - y;
      let shape = `<rect x="${x}" y="${y}" width="${ww}" height="${hgt}"/>`;
      if (kind === "arched") shape = `<path d="M${x} ${yb}V${y + ww / 2}A${ww / 2} ${ww / 2} 0 0 1 ${x + ww} ${y + ww / 2}V${yb}Z"/>`;
      if (kind === "lancet") shape = `<path d="M${x} ${yb}V${y + ww * 0.7}Q${x} ${y} ${cx} ${y - 4}Q${x + ww} ${y} ${x + ww} ${y + ww * 0.7}V${yb}Z"/>`;
      wins.push(`<g fill="#bcd8e0" stroke="${v.trim}" stroke-width="2.5">${shape}</g>` +
        (kind === "sash" ? `<path d="M${x} ${y + hgt / 2}H${x + ww}" stroke="${v.trim}" stroke-width="2"/>` : "") +
        (v.shutters && v.shutters !== "none" ? `<rect x="${x - ww * 0.42 - 3}" y="${y}" width="${ww * 0.42}" height="${hgt}" fill="${v.shutters}"/><rect x="${x + ww + 3}" y="${y}" width="${ww * 0.42}" height="${hgt}" fill="${v.shutters}"/>` : ""));
    }
  }
  const dw = 1.0 * s, dh = Math.min(2.2 * s, st - 8), posts = v["porch.posts"], py = base - rz;
  const porch = `<rect x="${W / 2 - 2.6 * s}" y="${py - st + 6}" width="${5.2 * s}" height="6" fill="${v.trim}"/>` +
    [-2.4, 2.4].map(o => `<rect x="${W / 2 + o * s - (posts === "column" || posts === "round" ? 5 : 3.5)}" y="${py - st + 12}" width="${posts === "column" || posts === "round" ? 10 : 7}" height="${st - 12}" fill="${v.trim}"/>`).join("") +
    (v["porch.rail"] ? `<path d="M${W / 2 - 2.4 * s} ${py - 0.9 * s}H${W / 2 - 0.7 * s}M${W / 2 + 0.7 * s} ${py - 0.9 * s}H${W / 2 + 2.4 * s}" stroke="${v.trim}" stroke-width="3"/>` : "");
  return `<svg class="hd-sketch" viewBox="0 0 ${W} ${H}" role="img" aria-label="Sketch of the style: front of a two-storey house">
    <defs>${pat}</defs>
    <rect x="0" y="${base}" width="${W}" height="${g}" fill="#c9c4b6"/>
    <rect x="${x0 + 6}" y="${base - rz}" width="${wall - 12}" height="${rz}" fill="#8f877a"/>
    <g fill="${v.roofc}" stroke="#000" stroke-opacity=".25">${roof}</g>
    <rect x="${x0}" y="${top}" width="${wall}" height="${2 * st}" fill="${v.walls}"/>
    ${pat ? `<rect x="${x0}" y="${top}" width="${wall}" height="${2 * st}" fill="url(#cl)"/>` : ""}
    <rect x="${x0}" y="${top}" width="${wall}" height="5" fill="${v.trim}"/>
    ${wins.join("")}
    <rect x="${W / 2 - dw / 2}" y="${py - dh}" width="${dw}" height="${dh}" fill="#5a4636" stroke="${v.trim}" stroke-width="3"/>
    ${porch}
    <text x="8" y="${H - 7}" font-size="10" fill="#555" font-family="monospace">sketch · 10 m wide · ${v.storey} m storeys · ${v.pitch}° roof</text>
  </svg>`;
}

// ---------- rendering ----------
function field(f, val, base) {
  const F = D.fields[f], ch = !same(val, base), id = `hd-${f.replace(".", "-")}`;
  let ctl;
  if (F.kind === "colour" || F.kind === "colour?") {
    const none = F.kind === "colour?" && (val === "none" || !val);
    ctl = `<div class="rng${F.kind === "colour" ? " c" : ""}"><input type="color" id="${id}" data-f="${f}" value="${none ? "#444444" : esc(val)}" ${none ? "disabled" : ""} aria-label="${esc(F.label)}">` +
      (F.kind === "colour?" ? `<label style="display:flex;gap:4px;align-items:center;font-size:11.5px"><input type="checkbox" data-none="${f}" ${none ? "checked" : ""} style="width:auto">none</label>` : "") + `</div>`;
  } else if (F.kind === "enum") {
    ctl = `<select id="${id}" data-f="${f}">${F.options.map(o => `<option value="${o}" ${o === val ? "selected" : ""}>${esc(nice(o))}</option>`).join("")}</select>`;
  } else if (F.kind === "bool") {
    ctl = `<label style="display:flex;gap:6px;align-items:center;font-size:12px;color:var(--ink)"><input type="checkbox" id="${id}" data-f="${f}" ${val ? "checked" : ""} style="width:auto"> yes</label>`;
  } else {
    ctl = `<div class="rng"><input type="range" data-f="${f}" min="${F.min}" max="${F.max}" step="${F.step}" value="${val}" aria-label="${esc(F.label)}">` +
      `<input type="number" id="${id}" data-f="${f}" min="${F.min}" max="${F.max}" step="${F.step}" value="${val}" aria-label="${esc(F.label)} (${F.unit})"></div>`;
  }
  return `<div class="hd-f ${ch ? "changed" : ""}" data-row="${f}"><span>${esc(F.label)}${F.unit ? ` (${F.unit})` : ""}</span>${ctl}` +
    `<button class="rst" data-reset="${f}" title="Back to the built-in value${base != null ? `: ${esc(F.kind === "enum" ? nice(base) : base)}` : ""}" aria-label="Reset ${esc(F.label)}" ${ch ? "" : "hidden"}>↺</button></div>`;
}

function styleTab() {
  const base = draft.mode === "edit" ? builtinOf(draft.src) : D.styles[draft.src].builtin ? D.styles[draft.src].defaults : builtinOf(draft.src);
  const groups = {};
  for (const f of Object.keys(D.fields)) (groups[D.fields[f].group] ||= []).push(f);
  const opts = Object.keys(D.styles).sort((a, b) => (D.styles[a].builtin - D.styles[b].builtin) || MIG.styleName(a).localeCompare(MIG.styleName(b)))
    .map(k => `<option value="${k}" ${k === draft.src ? "selected" : ""}>${esc(D.styles[k].builtin ? MIG.styleName(k) : (D.styles[k].name || nice(k)) + " (yours)")}</option>`).join("");
  return `<label style="margin-top:4px">Start from the style<select id="hd-src">${opts}</select></label>
    <div class="hd-mode">
      <label><input type="radio" name="hd-mode" value="new" ${draft.mode === "new" ? "checked" : ""}> Save as a new style called
        <input type="text" id="hd-name" value="${esc(draft.name)}" maxlength="40" style="flex:1" ${draft.mode === "new" ? "" : "disabled"}></label>
      <label><input type="radio" name="hd-mode" value="edit" ${draft.mode === "edit" ? "checked" : ""}> Change ${esc(MIG.styleName(draft.src))} itself (every house in it that you rebuild)</label>
    </div>
    ${sketch(draft.values)}
    <p class="hd-cap">The sketch follows your numbers; the real house is planned and checked when you apply them.</p>
    ${Object.entries(groups).map(([g, fs]) => `<h4>${esc(g)}</h4>` + fs.map(f => field(f, draft.values[f], base?.[f])).join("")).join("")}`;
}

function roomsTab() {
  return `<p class="note">Target area of each kind of room, in m². These are targets, not exact sizes: the planner scales all the rooms
    of a floor together to fill the house's footprint, so a bigger bedroom takes space from the others. Room <i>counts</i> per floor
    are set in the <b>Regenerate</b> panel.</p>
    <table class="hd-rooms"><thead><tr><th>Room</th><th class="num">Built-in</th><th>Yours (m²)</th><th></th></tr></thead><tbody>
    ${Object.entries(D.rooms).map(([k, r]) => { const v = work.rooms[k] ?? r.default, ch = work.rooms[k] != null && !same(work.rooms[k], r.default);
      return `<tr class="${ch ? "changed" : ""}"><td>${esc(r.label)}</td><td class="num">${r.default}</td>
        <td><input type="number" data-room="${k}" min="${r.min}" max="${r.max}" step="0.5" value="${v}" aria-label="${esc(r.label)} m²"></td>
        <td><button class="wbtn" data-room-reset="${k}" title="Back to ${r.default} m²" ${ch ? "" : "hidden"} style="padding:2px 6px">↺</button></td></tr>`; }).join("")}
    </tbody></table>`;
}

function foot() {
  const h = MIG.house(MIG.curKey())?.house;
  const ch = changes();
  const key = draftKey();
  const label = draft.mode === "new" ? draft.name : MIG.styleName(draft.src);
  const actions = live
    ? `<button class="wbtn primary" id="hd-restyle" title="Same rooms, the style ${esc(label)}">Save and restyle this house</button>
       <button class="wbtn" id="hd-regen" title="Plan the house again with your room sizes, in ${esc(label)}">Save and regenerate this house</button>
       <button class="wbtn" id="hd-save" title="Keep the changes for the next house you generate">Save only</button>`
    : `<button class="wbtn primary" id="hd-dl">Download house-data.json</button>`;
  return `<div class="hd-foot">
    <p class="chg">${ch.length ? ch.join("<br>") : "No changes yet: change a value above."}</p>
    <div class="acts">${actions}<button class="wbtn" id="hd-reset" title="Forget every change in your house-data file">Reset all</button></div>
    <div class="note" id="hd-msg">${mode === "local" ? `Your changes are kept in <code>${esc(D.file)}</code>.` : mode === "browser" ? `Your changes are kept in
      this browser. Applying them runs the generator on this page (the first time it downloads Python and the generator). <a href="#" data-hddl>Download them as house-data.json</a>.` : `This copy of the viewer cannot run the generator. Put the file at
      <code>${esc(D.file)}</code> in your copy of the repository, then run (or open the viewer with <code>npm run app</code> and press Restyle):
      <code class="cmd" style="display:block;margin:6px 0;padding:6px 8px;font:11.5px/1.4 var(--mono);white-space:pre-wrap;word-break:break-all;background:rgba(127,127,127,.12);border-radius:4px;user-select:all">python architecture/pipeline/run_request.py --restyle ${esc(h ? MIG.house(MIG.curKey()).area.id : "examples")} ${esc(h?.key || "quailoak-s1")} ${esc(key)}</code>`}
      <a href="${GUIDE}" target="_blank" rel="noopener">Step-by-step guide</a> · <a href="${GUIDE.replace("EDIT-HOUSE-DATA", "EDIT-HOUSE-DATA.zh-CN")}" target="_blank" rel="noopener">中文教程</a></div>
  </div>`;
}

async function render(fresh) {
  await loaded;
  const vk = MIG.curKey(), z = MIG.house(vk);
  panel.dataset.key = vk || "";
  const close = `<div class="row" style="justify-content:space-between;margin-top:0"><h3>Edit house data</h3><button class="wbtn" data-hdclose aria-label="Close">✕</button></div>`;
  if (!D) {
    panel.innerHTML = close + `<p class="note">The house data could not be read (${live ? "the run bridge did not answer; check the terminal running npm run app" : "the bundle has no data/house-data.json; rebuild it with python architecture/build_viewer.py"}).</p>`;
    panel.querySelector("[data-hdclose]").onclick = () => show(false); return;
  }
  if (fresh || !draft) startDraft(D.styles[z?.house.style] ? z.house.style : "cape_cod");
  const scroll = panel.querySelector(".hd-body")?.scrollTop || 0;
  panel.innerHTML = `<div class="hd-body">${close}
    <p class="note">The generator styles and plans every house from these numbers. Change them, then apply them to
      <b>${esc(z?.house.address || z?.house.street || vk)}</b>: the original stays on the list.</p>
    <div class="hd-tabs" role="tablist">
      <button role="tab" data-tab="style" aria-selected="${tab === "style"}"><span class="hd-step">1</span>Style</button>
      <button role="tab" data-tab="rooms" aria-selected="${tab === "rooms"}"><span class="hd-step">2</span>Room sizes</button></div>
    ${tab === "style" ? styleTab() : roomsTab()}</div>${foot()}`;
  if (!fresh) panel.querySelector(".hd-body").scrollTop = scroll;
  wire();
}

function rerender() { commitDraft(); render(false); }
function wire() {
  panel.querySelector("[data-hdclose]").onclick = () => show(false);
  panel.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => { commitDraft(); tab = b.dataset.tab; render(false); });
  const src = panel.querySelector("#hd-src");
  if (src) src.onchange = () => { commitDraft(); startDraft(src.value); render(false); };
  panel.querySelectorAll('input[name="hd-mode"]').forEach(r => r.onchange = () => {
    const was = draftKey(); draft.mode = r.value;
    if (draft.mode === "edit" && work.styles[was] && was !== draft.src && !D.styles[was]) delete work.styles[was];
    rerender();
  });
  const nm = panel.querySelector("#hd-name");
  if (nm) nm.onchange = () => { const was = draftKey(); draft.name = nm.value.trim() || draft.name; if (was !== draftKey() && !D.styles[was]) delete work.styles[was]; rerender(); };
  panel.querySelectorAll("[data-f]").forEach(el => {
    const f = el.dataset.f, F = D.fields[f];
    const set = () => {
      let v = F.kind === "bool" ? el.checked : el.value;
      if (F.kind === "number") { v = Math.min(F.max, Math.max(F.min, +v)); if (!Number.isFinite(v)) return; }
      draft.values[f] = v;
      if (el.type === "range") { const n = el.parentElement.querySelector('input[type="number"]'); if (n) n.value = v; }
      if (el.type === "number" && F.kind === "number") { const r = el.parentElement.querySelector('input[type="range"]'); if (r) r.value = v; }
      const svg = panel.querySelector(".hd-sketch"); if (svg) svg.outerHTML = sketch(draft.values);
    };
    el.addEventListener("input", set);
    el.addEventListener("change", () => { set(); rerender(); });
  });
  panel.querySelectorAll("[data-none]").forEach(cb => cb.onchange = () => {
    const f = cb.dataset.none; draft.values[f] = cb.checked ? "none" : (panel.querySelector(`[data-f="${f}"]`).value || "#2f3a44"); rerender();
  });
  panel.querySelectorAll("[data-reset]").forEach(b => b.onclick = () => {
    const f = b.dataset.reset, base = draft.mode === "edit" ? builtinOf(draft.src) : (D.styles[draft.src].builtin ? D.styles[draft.src].defaults : builtinOf(draft.src));
    draft.values[f] = base[f] ?? "none"; rerender();
  });
  panel.querySelectorAll("[data-room]").forEach(el => el.onchange = () => {
    const k = el.dataset.room, r = D.rooms[k], v = Math.min(r.max, Math.max(r.min, +el.value));
    if (!Number.isFinite(v) || same(v, r.default)) delete work.rooms[k]; else work.rooms[k] = Math.round(v * 2) / 2;
    render(false);
  });
  panel.querySelectorAll("[data-room-reset]").forEach(b => b.onclick = () => { delete work.rooms[b.dataset.roomReset]; render(false); });
  const msg = () => panel.querySelector("#hd-msg");
  panel.querySelector("#hd-reset").onclick = () => {
    if (!confirmReset()) return;
    work = { styles: {}, rooms: {} }; startDraft(draft.src); render(false);
    if (live) save().then(ok => ok && (msg().textContent = "Your house data is empty again: every house uses the built-in values."));
  };
  panel.querySelector("[data-hddl]")?.addEventListener("click", e => { e.preventDefault(); commitDraft(); MIG.saveText("house-data.json", JSON.stringify(work, null, 1) + "\n", msg()); });
  panel.querySelector("#hd-dl")?.addEventListener("click", () => { commitDraft(); MIG.saveText("house-data.json", JSON.stringify(work, null, 1) + "\n", msg()); });
  panel.querySelector("#hd-save")?.addEventListener("click", async () => { if (await save()) msg().innerHTML = `<b>Saved.</b> New and restyled houses use it from now on.`; });
  panel.querySelector("#hd-restyle")?.addEventListener("click", () => apply("restyle"));
  panel.querySelector("#hd-regen")?.addEventListener("click", () => apply("regenerate"));
}
let resetArmed = 0;
function confirmReset() {                                // a second press within 4 s, instead of a blocking dialog
  if (Date.now() - resetArmed < 4000) return true;
  resetArmed = Date.now();
  const m = panel.querySelector("#hd-msg"); if (m) m.innerHTML = "<b>Press Reset all again</b> to forget every change.";
  return false;
}

async function save() {
  const key = commitDraft();
  const B = await MIG.bridge();
  const m = panel.querySelector("#hd-msg");
  if (mode === "browser") {
    await MIGLocal.put("house-data", clone(work));
    await load();
    if (D.styles[key]) { const md = draft.mode, name = draft.name; startDraft(key); if (md === "new") { draft.mode = "edit"; draft.name = name; } }
    render(false);
    return key;
  }
  try {
    const r = await fetch("/api/data", { method: "POST", headers: { "Content-Type": "application/json", "X-Run-Token": B.token }, body: JSON.stringify(work) });
    const j = await r.json();
    if (!r.ok || !j.ok) { m.textContent = `Not saved: ${j.error || r.status}`; return null; }
    await load();
    if (D.styles[key]) { const mode = draft.mode, name = draft.name; startDraft(key); if (mode === "new") { draft.mode = "edit"; draft.name = name; } }
    render(false);
    if (j.notes?.length) panel.querySelector("#hd-msg").innerHTML = `<b>Saved</b>, with corrections: ${j.notes.map(esc).join("; ")}`;
    return key;
  } catch (e) { m.textContent = `Not saved: ${e.message || e}`; return null; }
}

async function apply(kind) {
  const key = await save(); if (!key) return;
  const z = MIG.house(MIG.curKey()); if (!z) return;
  const m = panel.querySelector("#hd-msg");
  if (kind === "restyle") MIG.queue({ type: "restyle", area: z.area.id, key: z.house.key, label: z.house.address || z.house.key, style: key }, m);
  else MIG.queue({ type: "regenerate", area: z.area.id, key: z.house.key, style: key }, m);
}
