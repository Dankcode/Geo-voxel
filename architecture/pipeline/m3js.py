"""manifold3d's Python API, on manifold-3d's WebAssembly build (2026-11-27), for the pipeline running in a browser.

In the browser the pipeline runs in Pyodide, which has no manifold3d wheel; the page loads the official manifold-3d
WebAssembly module instead and hands it over as globalThis.MANIFOLD (app/public/houses/assets/gen-worker.js). This
module offers the part of manifold3d that kernel.py uses (cube, cylinder, sphere, hull_points, batch_boolean, transform,
translate, Booleans, volume, bounding_box, to_mesh, CrossSection.extrude), so kernel.py runs unchanged:

    try: import manifold3d as m3
    except ImportError: import m3js as m3
"""
import numpy as np
from js import MANIFOLD                      # the manifold-3d module, set up by the worker
from pyodide.ffi import to_js

_M, _CS = MANIFOLD.Manifold, MANIFOLD.CrossSection


class OpType:
    Add, Subtract, Intersect = "add", "subtract", "intersect"


class FillRule:
    EvenOdd, NonZero, Positive, Negative = "EvenOdd", "NonZero", "Positive", "Negative"


class _Mesh:
    def __init__(self, v, t):
        self.vert_properties, self.tri_verts = v, t


class Manifold:
    __slots__ = ("j",)

    def __init__(self, j=None):
        self.j = j if j is not None else _M.union(to_js([]))

    # --- constructors
    @staticmethod
    def cube(size):
        return Manifold(_M.cube(to_js([float(x) for x in size])))

    @staticmethod
    def cylinder(h, r1, r2=-1.0, segments=0):
        return Manifold(_M.cylinder(float(h), float(r1), float(r2), int(segments)))

    @staticmethod
    def sphere(r, segments=0):
        return Manifold(_M.sphere(float(r), int(segments)))

    @staticmethod
    def hull_points(pts):
        return Manifold(_M.hull(to_js(np.asarray(pts, float).tolist())))

    @staticmethod
    def batch_boolean(ms, op):
        js = to_js([m.j for m in ms])
        if op == OpType.Add:
            return Manifold(_M.union(js))
        if op == OpType.Subtract:
            return Manifold(_M.difference(js))
        return Manifold(_M.intersection(js))

    # --- moves
    def transform(self, M):
        M = np.asarray(M, float)                 # 3 × 4, row-major → 4 × 4 column-major
        col = [M[0, 0], M[1, 0], M[2, 0], 0, M[0, 1], M[1, 1], M[2, 1], 0, M[0, 2], M[1, 2], M[2, 2], 0, M[0, 3], M[1, 3], M[2, 3], 1]
        return Manifold(self.j.transform(to_js([float(x) for x in col])))

    def translate(self, v):
        return Manifold(self.j.translate(to_js([float(x) for x in v])))

    # --- Booleans
    def __add__(self, o): return Manifold(self.j.add(o.j))
    def __sub__(self, o): return Manifold(self.j.subtract(o.j))
    def __xor__(self, o): return Manifold(self.j.intersect(o.j))

    # --- queries
    def is_empty(self):
        return bool(self.j.isEmpty())

    def volume(self):
        return float(self.j.volume())

    def bounding_box(self):
        b = self.j.boundingBox()
        lo, hi = list(b.min), list(b.max)
        return (lo[0], lo[1], lo[2], hi[0], hi[1], hi[2])

    def to_mesh(self):
        m = self.j.getMesh()
        n = int(m.numProp)
        v = np.asarray(m.vertProperties.to_py(), np.float64).reshape(-1, n)
        t = np.asarray(m.triVerts.to_py(), np.uint32).reshape(-1, 3)
        return _Mesh(v, t)


class CrossSection:
    __slots__ = ("j",)

    def __init__(self, polys, fill=FillRule.Positive):
        self.j = _CS.new(to_js([[[float(x), float(y)] for x, y in p] for p in polys]), fill)

    def is_empty(self):
        return bool(self.j.isEmpty())

    def area(self):
        return float(self.j.area())

    def extrude(self, h):
        return Manifold(self.j.extrude(float(h)))
