// Buildings made in this browser (2026-11-27). A classic script, loaded before the viewer's modules.
//
// The browser generator (gen-worker.js) writes its results into this browser's IndexedDB, not into the repository.
// This script makes them part of the viewer: it wraps window.fetch so that
//   ./models/index.json, ./areas/index.json   → the published lists plus the buildings made here;
//   ./models/<key>.mesh.json, ./plans/<key>.json, ./exports/<key>.building.json → the stored copy, when there is one.
// window.MIGLocal is the store: viewer files ("viewer/<path>"), the pipeline files a later run needs ("files/<path>":
// area manifests, plans, IFC models), and your house data ("house-data").
(function () {
  const DB = "map-interior-generator", STORE = "kv";
  let dbp = null;
  function db() {
    if (dbp) return dbp;
    dbp = new Promise((res, rej) => {
      let r;
      try { r = indexedDB.open(DB, 1); } catch (e) { rej(e); return; }
      r.onupgradeneeded = () => r.result.createObjectStore(STORE);
      r.onsuccess = () => res(r.result);
      r.onerror = () => rej(r.error);
    });
    return dbp;
  }
  async function tx(mode, fn) {
    const d = await db();
    return new Promise((res, rej) => {
      const t = d.transaction(STORE, mode), s = t.objectStore(STORE);
      const out = fn(s);
      t.oncomplete = () => res(out && "result" in out ? out.result : out);
      t.onerror = () => rej(t.error); t.onabort = () => rej(t.error);
    });
  }
  const L = {
    get: k => tx("readonly", s => s.get(k)).catch(() => undefined),
    put: (k, v) => tx("readwrite", s => { s.put(v, k); }),
    del: k => tx("readwrite", s => { s.delete(k); }),
    async keys(prefix = "") {
      try {
        const ks = await tx("readonly", s => s.getAllKeys());
        return ks.filter(k => String(k).startsWith(prefix));
      } catch { return []; }
    },
    async entries(prefix) {
      const out = [];
      for (const k of await L.keys(prefix)) out.push([k, await L.get(k)]);
      return out;
    },
    async clearBuildings() {
      for (const k of await L.keys()) if (k !== "house-data") await L.del(k);
    },
    /** the buildings made here: [{key, name, ...}] (the viewer's index entries) */
    async index() { return (await L.get("viewer/models/index.json")) || []; },
    async areas() { return (await L.get("viewer/areas/index.json")) || []; },
    /** the IFC file of a building made here, as text, if there is one */
    async ifc(vk) { const f = await L.get("ifc/" + vk); return f ? L.get("files/" + f) : undefined; },
    /** save one run's results (from gen-worker.js) */
    async saveRun(run) {
      for (const [p, data] of run.files) await L.put("files/" + p, data);
      for (const [p, data] of run.viewer) if (!/index\.json$/.test(p)) await L.put("viewer/" + p, data);
      const idx = (await L.index()).filter(e => !run.index.some(n => n.key === e.key));
      await L.put("viewer/models/index.json", idx.concat(run.index.map(e => Object.assign({}, e, { local: true }))));
      const areas = await L.areas();
      for (const a of run.areas) {
        const o = areas.find(x => x.id === a.id);
        if (!o) areas.push(a);
        else o.houses = o.houses.filter(h => !a.houses.some(n => n.vk === h.vk)).concat(a.houses);
      }
      await L.put("viewer/areas/index.json", areas);
      for (const [vk, path] of run.ifc || []) await L.put("ifc/" + vk, path);
    },
  };
  window.MIGLocal = L;

  const json = v => new Response(typeof v === "string" ? v : JSON.stringify(v), { headers: { "Content-Type": "application/json" } });
  const real = window.fetch.bind(window);
  window.fetch = async function (input, init) {
    const url = typeof input === "string" ? input : input && input.url;
    let rel = null;
    try {
      const u = new URL(url, location.href);
      const base = new URL("./", location.href);
      if (u.origin === base.origin && u.pathname.startsWith(base.pathname)) rel = u.pathname.slice(base.pathname.length);
    } catch { }
    if (!rel || !/^(models|plans|exports|areas)\//.test(rel)) return real(input, init);
    try {
      if (rel === "models/index.json" || rel === "areas/index.json") {
        const mine = rel === "models/index.json" ? await L.index() : await L.areas();
        if (!mine.length) return real(input, init);
        const r = await real(input, init);
        const pub = r.ok ? await r.json() : [];
        if (rel === "models/index.json") return json(pub.filter(e => !mine.some(m => m.key === e.key)).concat(mine));
        const out = pub.map(a => Object.assign({}, a, { houses: a.houses.slice() }));
        for (const a of mine) {
          const o = out.find(x => x.id === a.id);
          if (!o) out.push(a);
          else o.houses = o.houses.filter(h => !a.houses.some(n => n.vk === h.vk)).concat(a.houses);
        }
        return json(out);
      }
      const v = await L.get("viewer/" + rel);
      if (v !== undefined) return json(v);
    } catch { }
    return real(input, init);
  };
})();
