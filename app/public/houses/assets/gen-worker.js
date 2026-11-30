// The generator in the browser (2026-11-27): a module Web Worker that runs architecture/pipeline in Pyodide.
//
// First run: downloads Python (Pyodide) with numpy, scipy and shapely, the solid modeller (manifold-3d WebAssembly),
// and gen/pipeline.zip; the browser caches them for the next time.
// Each run: writes the files earlier runs made (areas, plans, IFC) and your house data over the unpacked pipeline,
// runs browser.run(argv) (architecture/pipeline/browser.py), and posts back the viewer files of the new buildings and
// every pipeline file the run changed, for the page to keep in IndexedDB (local-store.js).
//
// Messages in:  { argv: [...run_request.py arguments], files: [[path, text|bytes]], houseData: {...}|null, env: {GEO_OSM_KEY} }
// Messages out: { phase }, { log }, { done, result, viewer: [[path, text]], files: [[path, text|bytes]], index, areas, ifc }
//               { error, log }
const BASE = new URL("../", import.meta.url);          // …/houses/
let py = null;
const post = m => postMessage(m);

async function boot() {
  const man = await (await fetch(new URL("gen/manifest.json", BASE))).json();
  const pyurl = new URL(man.pyodide_url, BASE).href;
  post({ phase: "python", bytes: man.bytes });
  const { loadPyodide } = await import(pyurl + "pyodide.mjs");
  const p = await loadPyodide({ indexURL: pyurl, stdout: s => post({ log: s }), stderr: s => post({ log: s }) });
  post({ phase: "packages" });
  await p.loadPackage(man.packages, { messageCallback: m => post({ log: m }), errorCallback: m => post({ log: m }) });
  post({ phase: "tools" });
  const M = (await import(new URL("gen/manifold/manifold.js", BASE).href)).default;
  const mw = await M({ locateFile: f => new URL("gen/manifold/" + f, BASE).href });
  mw.setup();
  globalThis.MANIFOLD = mw;
  const zip = await (await fetch(new URL("gen/pipeline.zip", BASE))).arrayBuffer();
  p.FS.mkdirTree("/work");
  p.unpackArchive(zip, "zip", { extractDir: "/work" });
  py = p;
}

function write(path, data) {
  const full = "/work/" + path;
  py.FS.mkdirTree(full.slice(0, full.lastIndexOf("/")));
  py.FS.writeFile(full, data);
}

function walk(dir, out = []) {
  let names;
  try { names = py.FS.readdir(dir); } catch { return out; }
  for (const n of names) {
    if (n === "." || n === "..") continue;
    const p = dir + "/" + n, st = py.FS.stat(p);
    if (py.FS.isDir(st.mode)) walk(p, out); else out.push([p, st]);
  }
  return out;
}

// what a later run needs, and what the user downloads: not the gate's caches, logs, specs or meshes
const KEEP = /^architecture\/(areas\/[^/]+\/(area\.json|plans\/plan-[^/]+\.json|deliver\/designs\.json|deliver\/bim\/[^/]+\.(ifc|rep\.json)|exports\/[^/]+\.json)|data\/area-[^/]+\/[^/]+\.json|highrise\/buildings\/[^/]+\/(building\.json|[^/]+\.ifc))$/;
const TEXT = /\.(json|ifc)$/;

onmessage = async ({ data }) => {
  try {
    if (!py) await boot();
    for (const [p, d] of data.files || []) write(p, d);
    try { py.FS.unlink("/work/architecture/data/house-data.json"); } catch { }
    if (data.houseData) write("architecture/data/house-data.json", JSON.stringify(data.houseData));
    post({ phase: "running" });
    const t0 = Date.now() - 2000;
    py.globals.set("ARGV", py.toPy(data.argv));
    py.globals.set("ENV", py.toPy(data.env || {}));     // GEO_OSM_KEY for a new place (kept out of argv and the log)
    const res = await py.runPythonAsync(`
import sys, json, os, shutil
sys.path.insert(0, "/work/architecture/pipeline")
os.environ["MPLBACKEND"] = "Agg"
for k in ("GEO_OSM_KEY", "GEO_OSM_SERVER"): os.environ.pop(k, None)
os.environ.update({str(k): str(v) for k, v in dict(ENV).items() if k in ("GEO_OSM_KEY", "GEO_OSM_SERVER")})
shutil.rmtree("/out", ignore_errors=True)
import browser
json.dumps(browser.run(list(ARGV), "/out"), default=str)
`);
    const r = JSON.parse(res);
    if (!r.ok) { post({ error: "The generator stopped with an error.", log: r.log }); return; }
    const files = [], viewer = [], ifc = [];
    for (const [p, st] of walk("/work/architecture")) {
      const rel = p.slice("/work/".length);
      if (+st.mtime < t0 || !KEEP.test(rel)) continue;
      files.push([rel, TEXT.test(rel) ? py.FS.readFile(p, { encoding: "utf8" }) : py.FS.readFile(p)]);
    }
    for (const [p] of walk("/out")) viewer.push([p.slice("/out/".length), py.FS.readFile(p, { encoding: "utf8" })]);
    const vkey = (a, k) => `${a}__${k}`.replace(/~/g, "__").replace(/[^A-Za-z0-9_]/g, "_");
    for (const [rel] of files) {
      let m = rel.match(/^architecture\/areas\/([^/]+)\/deliver\/bim\/(.+)\.ifc$/);
      if (m) ifc.push([vkey(m[1], m[2]), rel]);
      m = rel.match(/^architecture\/highrise\/buildings\/([^/]+)\/[^/]+\.ifc$/);
      if (m) ifc.push([vkey("highrise", m[1]), rel]);
    }
    post({ done: true, result: r.result, viewer, files, index: r.index, areas: r.areas, ifc });
  } catch (e) {
    post({ error: String(e && e.message || e).slice(0, 2000) });
  }
};
