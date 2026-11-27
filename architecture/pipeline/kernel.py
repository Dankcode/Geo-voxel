"""Solid-modelling kernel for the building pipeline (2026-11-27): replaces FreeCAD.

The builders (bim.py, furniture.py, highrise/bim.py) only ever used a small part of FreeCAD's `Part` module: boxes,
cylinders, cones, planar polygons extruded along a vector, convex lofts, Boolean cut / fuse / common, moves and
rotations, and tessellation for the viewer mesh. This module offers exactly that subset, under the same names, on top
of manifold3d (pip, Apache-2.0), so the call sites read as they did:

    from kernel import Part, Vector as V, Rotation, Placement
    wall = Part.makeBox(4000, 200, 2700, V(0, 0, 0)).cut(Part.makeBox(900, 240, 2100, V(500, -20, 0)))

Units are whatever the caller uses (the pipeline works in mm). IFC export lives in ifcwrite.py.
"""
import math

try:
    import manifold3d as m3
except ImportError:                          # in the browser (Pyodide): the manifold-3d WebAssembly module
    import m3js as m3
import numpy as np

TOL = 25.0          # chord tolerance (mm) for curved surfaces, as FreeCAD's tessellate(25) used


class Vector:
    __slots__ = ("x", "y", "z")

    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = float(x), float(y), float(z)

    def __iter__(self):
        return iter((self.x, self.y, self.z))

    def __getitem__(self, i):
        return (self.x, self.y, self.z)[i]

    def __add__(self, o): return Vector(self.x + o[0], self.y + o[1], self.z + o[2])
    def __sub__(self, o): return Vector(self.x - o[0], self.y - o[1], self.z - o[2])
    def __mul__(self, k): return Vector(self.x * k, self.y * k, self.z * k)
    __rmul__ = __mul__
    def __neg__(self): return Vector(-self.x, -self.y, -self.z)
    def __repr__(self): return f"Vector({self.x}, {self.y}, {self.z})"

    @property
    def Length(self):
        return math.sqrt(self.x ** 2 + self.y ** 2 + self.z ** 2)


def _a(v):
    return np.array([float(v[0]), float(v[1]), float(v[2])])


def _axis_angle(axis, deg):
    a = _a(axis); a = a / (np.linalg.norm(a) or 1.0)
    t = math.radians(deg); c, s = math.cos(t), math.sin(t); x, y, z = a
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


class Rotation:
    """Rotation(axis, degrees), or Rotation(from_vector, to_vector) as in FreeCAD."""

    def __init__(self, a=None, b=None):
        if a is None:
            self.R = np.eye(3)
        elif isinstance(b, (int, float)):
            self.R = _axis_angle(a, b)
        else:
            u = _a(a); u /= np.linalg.norm(u); v = _a(b); v /= np.linalg.norm(v)
            ax = np.cross(u, v); s = np.linalg.norm(ax); c = float(u @ v)
            if s < 1e-12:
                if c > 0:
                    self.R = np.eye(3)
                else:                                       # half turn about any axis normal to u
                    p = np.cross(u, [1, 0, 0]) if abs(u[0]) < 0.9 else np.cross(u, [0, 1, 0])
                    self.R = _axis_angle(p, 180)
            else:
                self.R = _axis_angle(ax, math.degrees(math.atan2(s, c)))


class Placement:
    def __init__(self, base=None, rotation=None):
        self.Base = base if base is not None else Vector()
        self.Rotation = rotation or Rotation()

    def matrix(self):
        return np.hstack([self.Rotation.R, _a(self.Base).reshape(3, 1)])


def _segments(r):
    """Facets round a circle of radius r: chords no longer than ~80 mm (a 400 mm column gets 16), 12 to 48."""
    return int(min(48, max(12, math.ceil(2 * math.pi * r / 80.0))))


def _orient(m, pnt, direction):
    """A solid built along +Z at the origin, turned to `direction` and moved to `pnt`."""
    R = Rotation(Vector(0, 0, 1), direction).R if direction is not None else np.eye(3)
    return m.transform(np.hstack([R, _a(pnt or (0, 0, 0)).reshape(3, 1)]))


class Shape:
    """A solid, or a compound of solids (kept apart until a Boolean needs them joined)."""

    def __init__(self, m=None, parts=None):
        self._m = m
        self._parts = parts          # list of Shape, for compounds
        self._local = None           # geometry before the first Placement was set

    # --- geometry
    @property
    def m(self):
        if self._m is None:
            ms = [p.m for p in (self._parts or []) if not p.isNull()]
            self._m = m3.Manifold.batch_boolean(ms, m3.OpType.Add) if len(ms) > 1 else (ms[0] if ms else m3.Manifold())
        return self._m

    def _leaves(self):
        if self._parts is None:
            return [self]
        out = []
        for p in self._parts:
            out += p._leaves()
        return out

    def isNull(self):
        if self._parts is not None:
            return all(p.isNull() for p in self._parts)
        return self._m is None or self._m.is_empty()

    @property
    def Volume(self):
        if self._parts is not None:
            return sum(p.Volume for p in self._parts)
        return 0.0 if self.isNull() else self._m.volume()

    @property
    def BoundBox(self):
        return BoundBox(*self.m.bounding_box())

    # --- Booleans
    def cut(self, o): return Shape(self.m - o.m)
    def fuse(self, o): return Shape(self.m + o.m)
    def common(self, o): return Shape(self.m ^ o.m)

    # --- moves (in place, as FreeCAD's)
    def _apply(self, M):
        if self._parts is not None:
            for p in self._parts:
                p._apply(M)
            self._m = None if self._m is None else self._m.transform(M)
        elif self._m is not None:
            self._m = self._m.transform(M)

    def translate(self, v):
        self._apply(np.hstack([np.eye(3), _a(v).reshape(3, 1)]))
        return self

    def translated(self, v):
        return self.copy().translate(v)

    def rotate(self, center, axis, deg):
        R = _axis_angle(axis, deg); c = _a(center)
        self._apply(np.hstack([R, (c - R @ c).reshape(3, 1)]))
        return self

    def copy(self):
        if self._parts is not None:
            return Shape(self._m, [p.copy() for p in self._parts])
        return Shape(self._m)

    @property
    def Placement(self):
        return getattr(self, "_pl", Placement())

    @Placement.setter
    def Placement(self, pl):
        if self._local is None:
            self._local = self.copy()
        g = self._local.copy(); g._apply(pl.matrix())
        self._m, self._parts, self._pl = g._m, g._parts, pl

    # --- meshes
    def mesh_arrays(self):
        """(vertices float64 (n, 3), triangles uint32 (m, 3)) of every solid, without joining a compound."""
        vs, fs, n = [], [], 0
        for leaf in self._leaves():
            if leaf.isNull():
                continue
            mm = leaf._m.to_mesh()
            v = np.asarray(mm.vert_properties, np.float64)[:, :3]; f = np.asarray(mm.tri_verts, np.uint32)
            vs.append(v); fs.append(f + n); n += len(v)
        if not vs:
            return np.zeros((0, 3)), np.zeros((0, 3), np.uint32)
        return np.vstack(vs), np.vstack(fs)

    def tessellate(self, _tol=TOL):
        v, f = self.mesh_arrays()
        return [Vector(*p) for p in v], [tuple(int(i) for i in t) for t in f]


class BoundBox:
    def __init__(self, x0, y0, z0, x1, y1, z1):
        self.XMin, self.YMin, self.ZMin, self.XMax, self.YMax, self.ZMax = x0, y0, z0, x1, y1, z1
        self.XLength, self.YLength, self.ZLength = x1 - x0, y1 - y0, z1 - z0


class Wire:
    def __init__(self, pts):
        P = [_a(p) for p in pts]
        if len(P) > 1 and np.allclose(P[0], P[-1]):
            P = P[:-1]
        self.pts = np.array(P)


class Face:
    """A planar polygon (with holes); extrude() turns it into a prism along any vector, sheared if need be."""

    def __init__(self, wire, holes=None):
        self.outer = wire.pts if isinstance(wire, Wire) else Wire(wire).pts
        self.holes = holes or []

    def cut(self, other):                                 # used to punch holes in a planar face
        return Face(Wire(self.outer), self.holes + [other.outer])

    def extrude(self, vec):
        P = self.outer
        n = np.zeros(3)                                   # Newell normal
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            n += [(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]), (a[0] - b[0]) * (a[1] + b[1])]
        n /= (np.linalg.norm(n) or 1.0)
        e = P[1] - P[0]; U = e - (e @ n) * n; U /= (np.linalg.norm(U) or 1.0)
        W = np.cross(n, U)
        d = _a(vec)
        if np.cross(U, W) @ d < 0:                        # keep the map's determinant positive
            W = -W
        o = P[0]
        to2 = lambda Q: [((q - o) @ U, (q - o) @ W) for q in Q]
        cs = m3.CrossSection([to2(P)] + [to2(h) for h in self.holes], m3.FillRule.EvenOdd)
        if cs.is_empty():
            return Shape(m3.Manifold())
        M = np.column_stack([U, W, d, o])                 # (u, w, t) → o + u·U + w·W + t·d
        return Shape(cs.extrude(1.0).transform(M))


class _Part:
    """The Part functions the builders call."""
    Vector = Vector
    Shape = Shape
    Face = Face

    @staticmethod
    def makeBox(dx, dy, dz, pnt=None, direction=None):
        if dx <= 0 or dy <= 0 or dz <= 0:
            return Shape(m3.Manifold())
        return Shape(_orient(m3.Manifold.cube((dx, dy, dz)), pnt, direction))

    @staticmethod
    def makeCylinder(r, h, pnt=None, direction=None, angle=360):
        return Shape(_orient(m3.Manifold.cylinder(h, r, r, _segments(r)), pnt, direction))

    @staticmethod
    def makeCone(r1, r2, h, pnt=None, direction=None, angle=360):
        return Shape(_orient(m3.Manifold.cylinder(h, r1, max(r2, 0.0), _segments(max(r1, r2))), pnt, direction))

    @staticmethod
    def makeSphere(r, pnt=None):
        return Shape(m3.Manifold.sphere(r, _segments(r)).translate(tuple(_a(pnt or (0, 0, 0)))))

    @staticmethod
    def makePolygon(pts):
        return Wire(pts)

    @staticmethod
    def makeCompound(shapes):
        return Shape(parts=[s.copy() for s in shapes if s is not None])

    @staticmethod
    def makeLoft(wires, solid=True, ruled=True):
        """Every loft the builders make is convex (frustums, a plant crown): its hull."""
        pts = np.vstack([w.pts for w in wires])
        return Shape(m3.Manifold.hull_points(pts))

    @staticmethod
    def makeShell(faces):
        return faces

    @staticmethod
    def makeSolid(faces):
        """A closed set of planar faces; the builders only close convex ones (bay roofs): their hull."""
        pts = np.vstack([f.outer for f in faces])
        return Shape(m3.Manifold.hull_points(pts))


Part = _Part()
