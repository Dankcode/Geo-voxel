"""Run the generator inside a web page (2026-11-27): Pyodide in a Web Worker (app/public/houses/assets/gen-worker.js).

The pipeline is a set of scripts that start each other with subprocess (generate_area → test_br, spec_dir,
make_designs, export_game) and read the network with urllib (fetch_osm). A browser has neither, so this module:

  - replaces subprocess.run / Popen for `python <script>.py …` with an in-process run of that script (its argv, cwd,
    environment and stdout file are set for the run and put back after; the pipeline's own modules are imported afresh
    each time, as a new process would);
  - replaces urllib.request.urlopen with a synchronous XMLHttpRequest (allowed in a worker);
  - after run_request.py, builds only the new buildings' viewer files (build_viewer.main(only=…, out=…)), not the
    whole bundle.

The solid modeller and the roof tool come from WebAssembly modules the worker loads (m3js.py, roofs.skeleton).

    import browser
    result = browser.run(["--restyle", "examples", "quailoak-s1", "prairie"], "/work/out")
"""
import contextlib
import io
import json
import os
import runpy
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OURS = (HERE, os.path.join(ROOT, "highrise"))
_real_run, _real_popen = subprocess.run, subprocess.Popen


def _forget_our_modules():
    for name, mod in list(sys.modules.items()):
        f = getattr(mod, "__file__", None) or ""
        if name not in ("__main__", "browser", "m3js", "kernel") and f.startswith(OURS):
            del sys.modules[name]


def _run_script(args, cwd=None, env=None, stdout=None, stderr=None, **_kw):
    """`python script.py argv…` in this interpreter; returns the exit code."""
    script = os.path.join(cwd or os.getcwd(), args[1]) if not os.path.isabs(args[1]) else args[1]
    saved = (dict(os.environ), list(sys.argv), os.getcwd(), list(sys.path))
    if env is not None:
        os.environ.clear(); os.environ.update({k: str(v) for k, v in env.items()})
    sys.argv = [script] + [str(a) for a in args[2:]]
    if cwd: os.chdir(cwd)
    sys.path.insert(0, os.path.dirname(script))
    _forget_our_modules()
    out = stdout if hasattr(stdout, "write") else (None if stdout == subprocess.DEVNULL else sys.stdout)
    sink = out if out is not None else io.StringIO()
    code = 0
    t = time.time()
    try:
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink if stderr in (subprocess.STDOUT, None) or hasattr(stderr, "write") else io.StringIO()):
            runpy.run_path(script, run_name="__main__")
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
        if e.code not in (None, 0) and not isinstance(e.code, int): print(e.code, file=sink)
    except Exception as e:                                       # a crash is an exit code, as in a real process
        import traceback
        traceback.print_exc(file=sink); code = 1
    finally:
        os.environ.clear(); os.environ.update(saved[0]); sys.argv = saved[1]; os.chdir(saved[2]); sys.path[:] = saved[3]
        _forget_our_modules()
        if hasattr(out, "flush"):
            try: out.flush()
            except Exception: pass
    print(f"[browser] {os.path.basename(script)} {' '.join(map(str, args[2:4]))} → exit {code} in {time.time() - t:.0f} s", flush=True)
    return code


def _is_py(args):
    return isinstance(args, (list, tuple)) and len(args) >= 2 and str(args[1]).endswith(".py")


def _run(args, *a, check=False, input=None, capture_output=False, text=False, **kw):
    if not _is_py(args):
        return _real_run(args, *a, check=check, input=input, capture_output=capture_output, text=text, **kw)
    buf = io.StringIO() if capture_output else None
    code = _run_script(args, stdout=buf if capture_output else kw.get("stdout"), stderr=kw.get("stderr"), cwd=kw.get("cwd"), env=kw.get("env"))
    if check and code != 0:
        raise subprocess.CalledProcessError(code, args)
    out = buf.getvalue() if buf else None
    return subprocess.CompletedProcess(args, code, out if text or out is None else out.encode(), "")


class _Done:
    """What Popen returns: the script has already run (one at a time in a browser)."""
    def __init__(self, args, **kw):
        self.args = args
        self.returncode = _run_script(args, cwd=kw.get("cwd"), env=kw.get("env"), stdout=kw.get("stdout"), stderr=kw.get("stderr"))
    def poll(self): return self.returncode
    def wait(self, timeout=None): return self.returncode
    def communicate(self, *a, **k): return (None, None)


def _popen(args, *a, **kw):
    return _Done(args, **kw) if _is_py(args) else _real_popen(args, *a, **kw)


class _Response(io.BytesIO):
    def __init__(self, body, status):
        super().__init__(body); self.status = self.code = status
    def getcode(self): return self.status


def _urlopen(req, data=None, timeout=None, **_kw):
    from js import XMLHttpRequest
    if isinstance(req, str):
        url, method, headers, body = req, ("POST" if data else "GET"), {}, data
    else:
        url, method, headers, body = req.full_url, req.get_method(), dict(req.header_items()), req.data if req.data is not None else data
    x = XMLHttpRequest.new()
    x.open(method, url, False)
    for k, v in headers.items():
        if k.lower() not in ("user-agent", "content-length", "host", "connection"):     # a browser sets these itself
            x.setRequestHeader(k, v)
    if body is not None and not any(k.lower() == "content-type" for k in headers):
        x.setRequestHeader("Content-Type", "application/x-www-form-urlencoded")
    x.send(body.decode() if isinstance(body, bytes) else body)
    if x.status >= 400 or x.status == 0:
        raise urllib.error.HTTPError(url, x.status or 599, str(x.statusText or "network error"), None, None)
    return _Response(str(x.responseText).encode("utf-8"), int(x.status))


def install():
    subprocess.run, subprocess.Popen = _run, _popen
    if sys.platform == "emscripten":
        import urllib.error  # noqa: F401
        urllib.request.urlopen = _urlopen
    if HERE not in sys.path: sys.path.insert(0, HERE)
    if ROOT not in sys.path: sys.path.insert(0, ROOT)


def run(argv, out_dir):
    """run_request.py with argv, then the viewer files of what it made. Returns {result, index, areas, files}."""
    install()
    log = io.StringIO()

    class Tee(io.TextIOBase):
        def write(self, s):
            log.write(s); sys.__stdout__.write(s); return len(s)
        def flush(self): sys.__stdout__.flush()
    os.environ["NO_VIEWER"] = "1"
    os.environ.setdefault("MPLBACKEND", "Agg")
    code = _run_script([sys.executable, os.path.join(HERE, "run_request.py")] + list(argv), cwd=HERE, env=dict(os.environ), stdout=Tee())
    result = None
    for line in log.getvalue().splitlines():
        if line.startswith("RESULT "): result = json.loads(line[7:])
    if code != 0 or result is None:
        return {"ok": False, "code": code, "log": log.getvalue()[-6000:]}
    keys = set(result.get("keys") or ([result["key"]] if result.get("key") else []))
    sys.path.insert(0, ROOT)
    _forget_our_modules(); sys.modules.pop("build_viewer", None)
    import build_viewer as BV
    os.makedirs(out_dir, exist_ok=True)
    for d in ("models", "plans", "exports", "areas"): os.makedirs(os.path.join(out_dir, d), exist_ok=True)
    idx, areas = BV.main(only=keys, out=out_dir)
    return {"ok": True, "result": result, "index": idx, "areas": areas}


if __name__ == "__main__":
    # a check on a computer: python browser.py --restyle examples quailoak-s1 prairie   (writes to /tmp/browser-out)
    print(json.dumps(run(sys.argv[1:], "/tmp/browser-out"), default=str)[:2000])
