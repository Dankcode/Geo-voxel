"""Pack the generator for the browser (2026-11-27): app/public/houses/gen/ — what the page downloads to generate
buildings without installing anything (assets/gen-worker.js runs it in Pyodide).

    python architecture/build_browser.py            # the pipeline zip, the WebAssembly tools, a manifest
    python architecture/build_browser.py --vendor   # also copy Python (Pyodide) and its packages next to them, so
                                                    # the page needs no CDN (the GitHub Pages workflow does this)

Writes (gitignored; rebuilt by `npm run app:build` and the Pages workflow):
  gen/pipeline.zip       architecture/pipeline/*.py, the high-rise package, the bundled map data, every area's plans
                         and manifests, the high-rise designs (no meshes, no IFC: the viewer bundle has those)
  gen/wasm/              roofgen.mjs + roofgen.wasm (CGAL straight skeleton, pipeline/roofgen/build-wasm.sh)
  gen/manifold/          manifold.js + manifold.wasm (npm manifold-3d)
  gen/pyodide/           with --vendor: Pyodide and numpy, scipy, shapely and their dependencies
  gen/manifest.json      versions, where Python comes from, and the download size the page shows before it starts
"""
import glob
import json
import os
import shutil
import sys
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
OUT = os.path.join(REPO, "app", "public", "houses", "gen")
PYODIDE = "0.27.7"
CDN = f"https://cdn.jsdelivr.net/pyodide/v{PYODIDE}/full/"
PACKAGES = ["numpy", "scipy", "shapely"]          # matplotlib only draws the PNG blueprints: left out
CORE = ["pyodide.mjs", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]


def pack_pipeline(path):
    files = []
    for f in glob.glob(os.path.join(ROOT, "pipeline", "*.py")) + glob.glob(os.path.join(ROOT, "pipeline", "*.json")):
        files.append(f)
    files += glob.glob(os.path.join(ROOT, "highrise", "highrise", "*.py"))
    files += [f for f in glob.glob(os.path.join(ROOT, "highrise", "reference", "**", "*"), recursive=True) if os.path.isfile(f)]
    files += glob.glob(os.path.join(ROOT, "highrise", "buildings", "*", "building.json"))
    files += [f for f in glob.glob(os.path.join(ROOT, "data", "**", "*"), recursive=True)
              if os.path.isfile(f) and not f.endswith("house-data.json")]
    for a in glob.glob(os.path.join(ROOT, "areas", "*")):
        files += [os.path.join(a, "area.json")] + glob.glob(os.path.join(a, "plans", "plan-*.json"))
        files += glob.glob(os.path.join(a, "deliver", "designs.json")) + glob.glob(os.path.join(a, "exports", "*.json"))
    files.append(os.path.join(ROOT, "build_viewer.py"))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(set(files)):
            if os.path.exists(f) and "__pycache__" not in f:
                z.write(f, os.path.relpath(f, REPO))
    return len(files)


def fetch(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    src = os.environ.get("PYODIDE_DIST")                      # a local copy of the Pyodide files, if you have one
    if src and os.path.exists(os.path.join(src, os.path.basename(dest))):
        shutil.copy(os.path.join(src, os.path.basename(dest)), dest); return
    with urllib.request.urlopen(url, timeout=120) as r, open(dest, "wb") as fh:
        shutil.copyfileobj(r, fh)


def vendor_pyodide(dest):
    for f in CORE:
        fetch(CDN + f, os.path.join(dest, f))
    lock = json.load(open(os.path.join(dest, "pyodide-lock.json")))["packages"]
    need, stack = set(), list(PACKAGES)
    while stack:
        p = stack.pop()
        if p in need or p not in lock: continue
        need.add(p); stack += lock[p]["depends"]
    for p in sorted(need):
        fetch(CDN + lock[p]["file_name"], os.path.join(dest, lock[p]["file_name"]))
    return sorted(need)


def size(paths):
    return sum(os.path.getsize(p) for p in paths if os.path.isfile(p))


def main():
    vendor = "--vendor" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    n = pack_pipeline(os.path.join(OUT, "pipeline.zip"))
    wasm = os.path.join(ROOT, "pipeline", "roofgen", "wasm")
    os.makedirs(os.path.join(OUT, "wasm"), exist_ok=True)
    for f in ("roofgen.mjs", "roofgen.wasm"):
        shutil.copy(os.path.join(wasm, f), os.path.join(OUT, "wasm", f))
    mf = os.path.join(REPO, "node_modules", "manifold-3d")
    if not os.path.isdir(mf):
        sys.exit("node_modules/manifold-3d is missing: run npm install first")
    os.makedirs(os.path.join(OUT, "manifold"), exist_ok=True)
    for f in ("manifold.js", "manifold.wasm"):
        shutil.copy(os.path.join(mf, f), os.path.join(OUT, "manifold", f))
    pkgs = vendor_pyodide(os.path.join(OUT, "pyodide")) if vendor else None
    own = glob.glob(os.path.join(OUT, "*.zip")) + glob.glob(os.path.join(OUT, "wasm", "*")) + glob.glob(os.path.join(OUT, "manifold", "*"))
    py_bytes = size(glob.glob(os.path.join(OUT, "pyodide", "*"))) if vendor else 22_000_000   # CDN: about this much
    man = dict(pyodide=PYODIDE, pyodide_url="gen/pyodide/" if vendor else CDN, packages=PACKAGES,
               bytes=dict(python=py_bytes, generator=size(own)), files=n)
    json.dump(man, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
    print(f"gen/: {n} pipeline files, {size(own) / 1e6:.1f} MB own"
          + (f", Pyodide + {len(pkgs)} packages {py_bytes / 1e6:.1f} MB" if vendor else ", Pyodide from the CDN"))


if __name__ == "__main__":
    main()
