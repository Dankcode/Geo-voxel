"""Roofs as the lower envelope of sloped planes, in plain Python (2026-11-27: replaces the CGAL straight skeleton).

Merrell et al. (2010, §6) build roofs from the straight skeleton (Aichholzer et al. 1995) and make gables by projecting
hip faces onto the facade plane. Our footprints are rectilinear (unions of lattice cells), and on a rectilinear outline
the straight-skeleton roof has a closed form: every sloped eave edge e (pitch α_e) spans the plane

        z_e(p) = z_0 + tan(α_e) · s_e(p)           (s_e: signed distance from e's line, positive inside),

and the roof is the lowest of them,  z(p) = min_e g_e(p).  On a convex outline g_e = z_e (each edge at its own pitch:
saltbox, shed). On any other outline g_e is tan α times the L∞ distance to the segment e (the straight skeleton of a
rectilinear polygon is its L∞ medial axis), with the parts outside the walls mirrored down into eaves. Each face is
the part of the outline where its g_e is the lowest, cut out with half-planes and polygon unions (shapely); the faces
are planar, meet without gaps, and every one slopes down to its own eave edge.

A vertical edge (α_e = 90°) is no site: it is a gable end, or a wall the roof leans against (a wing against the storey
above, a porch against the house). Its neighbours' planes run on to it (and stop at walls parallel to them: _shadows),
so no face ever drains towards it — water always runs to an eave on the outside of the house. Gables stand only on
the free ends of wings (between two convex corners); a gable beside a reflex corner would leave a level valley.

A roof *programme* (PROGRAMMES) is built as ONE surface, never one stage on top of another's deck: gambrel and mansard
remap the heights above the break to a second pitch; a jerkinhead lifts its end edges' planes to the break (a gable
wall below, a clipped hip above); a Dutch gable is the hip up to the break and the side planes running on to a gablet
wall above it. So an L, T or Z outline gets the same drainage as a rectangle (cf. Kelly & Wonka's procedural
extrusions, which use the same profiles per edge).

All coordinates are in mm in the plan frame (x along the street, y front → back, z up).
"""
import math, os, sys
import shapely
import numpy as np
from shapely.geometry import Point
from shapely.geometry import Polygon, MultiPolygon, LineString
from shapely.ops import unary_union, triangulate as _delaunay

# roof-covering minimum slopes (rise per 12 run): IBC 2018 minimum / NRCA recommended
MIN_SLOPE = {"membrane": (0.25, 0.25), "metal": (0.5, 3.0), "shingle": (2.0, 4.0), "tile": (2.5, 4.0), "slate": (4.0, 4.0)}
LOW_SLOPE_MAX = 3.0          # we call a roof low-slope at or below 3:12 (14.0°); "flat" = membrane at 1/4:12


def rise_per_12(deg): return 12 * math.tan(math.radians(deg))
def deg_from_rise(r): return math.degrees(math.atan(r / 12))


def classify(deg, material):
    r = rise_per_12(deg)
    lo, rec = MIN_SLOPE.get(material, (0, 0))
    family = "flat (membrane)" if r <= 0.5 else "low-slope" if r <= LOW_SLOPE_MAX else "steep-slope"
    return {"rise_per_12": round(r, 2), "family": family, "meets_code_min": r + 1e-9 >= lo, "meets_nrca": r + 1e-9 >= rec}


# ------------------------------------------------------------------------------------------------ the roof surface
def _clip(pts, a, b, c):
    """Convex polygon (point list) ∩ {a x + b y + c ≤ 0} (Sutherland–Hodgman)."""
    out, n = [], len(pts)
    for i in range(n):
        P, Q = pts[i], pts[(i + 1) % n]
        fp, fq = a * P[0] + b * P[1] + c, a * Q[0] + b * Q[1] + c
        if fp <= 0: out.append(P)
        if (fp <= 0) != (fq <= 0):
            t = fp / (fp - fq); out.append((P[0] + t * (Q[0] - P[0]), P[1] + t * (Q[1] - P[1])))
    return out


def _region(box, ineqs):
    """box ∩ every {A ≤ B} for (A, B) planes (a, b, c): a convex Polygon, or None."""
    pts = box
    for A, B in ineqs:
        da, db, dc = A[0] - B[0], A[1] - B[1], A[2] - B[2]
        if abs(da) < 1e-12 and abs(db) < 1e-12:
            if dc > 1e-9: return None
            continue
        pts = _clip(pts, da, db, dc)
        if len(pts) < 3: return None
    q = []
    for p in pts:                                     # clipping through a corner repeats it: drop the near-copies
        if not q or abs(p[0] - q[-1][0]) > 1e-6 or abs(p[1] - q[-1][1]) > 1e-6: q.append(p)
    while len(q) > 1 and abs(q[0][0] - q[-1][0]) <= 1e-6 and abs(q[0][1] - q[-1][1]) <= 1e-6: q.pop()
    if len(q) < 3: return None
    P = Polygon(q)
    if not P.is_valid: P = P.buffer(0)
    return P if P.geom_type == "Polygon" and P.area > 1 else None


def _polys(g):
    if g is None or g.is_empty: return []
    if g.geom_type == "Polygon": return [g]
    return [x for x in getattr(g, "geoms", []) if x.geom_type == "Polygon" and not x.is_empty]


# Every polygon operation snaps to a 0.01 mm grid (GEOS OverlayNG with snap-rounding): it never fails on
# near-degenerate input. That matters in the browser, where a GEOS TopologyException cannot be caught (Pyodide aborts).
GRID = 0.01
def _clean(g):
    """One dimension only (GEOS refuses mixed input): a collection keeps its parts of the highest dimension."""
    if g is None or g.geom_type != "GeometryCollection": return g
    parts = list(g.geoms)
    if not parts: return Polygon()
    d = max(shapely.get_dimensions(p) for p in parts)
    keep = [p for p in parts if shapely.get_dimensions(p) == d and not p.is_empty]
    if not keep: return Polygon()
    return keep[0] if len(keep) == 1 else shapely.union_all(keep, grid_size=GRID)
def _area(g):
    """The polygonal part of a result (slivers of lower dimension dropped)."""
    if g is None or g.geom_type in ("Polygon", "MultiPolygon"): return g
    ps = _polys(g) if g.geom_type == "GeometryCollection" else []
    return MultiPolygon(ps) if len(ps) > 1 else (ps[0] if ps else Polygon())
def _areal(g): return g is not None and g.geom_type in ("Polygon", "MultiPolygon")
def _op2(f, a, b):
    a, b = _clean(a), _clean(b)
    if a.is_empty: return a if f is not shapely.union else b
    if b.is_empty: return Polygon() if f is shapely.intersection else a
    r = f(a, b, grid_size=GRID)
    return _area(r) if _areal(a) and _areal(b) else r
def _I(a, b): return _op2(shapely.intersection, a, b)
def _D(a, b): return _op2(shapely.difference, a, b)
def _U(a, b): return _op2(shapely.union, a, b)
def _UA(gs):
    gs = [_clean(g) for g in gs if g is not None and not g.is_empty]
    if not gs: return Polygon()
    return _area(shapely.union_all(gs, grid_size=GRID)) if all(_areal(g) for g in gs) else shapely.union_all(gs, grid_size=GRID)


MIN_FACE = 200.0          # mm²: slivers left by floating-point cuts are dropped


def envelope_faces(outline, terms, shadows=None):
    """outline: the roof's plan polygon; terms[i]: the planes (a, b, c) whose maximum is g_i (z = a x + b y + c);
    shadows[i]: where edge i cannot reach (behind a wall), or None.
    Returns [(edge index, plane, Polygon)]: the planar pieces of z = min_i g_i over the outline."""
    shadows = shadows or [None] * len(terms)
    x0, y0, x1, y1 = outline.bounds
    m = max(x1 - x0, y1 - y0) + 1000.0
    box = [(x0 - m, y0 - m), (x1 + m, y0 - m), (x1 + m, y1 + m), (x0 - m, y1 + m)]
    faces, taken = [], None
    for i, Ti in enumerate(terms):
        if not Ti: continue
        F = outline if shadows[i] is None else _D(outline, shadows[i])
        for j, Tj in enumerate(terms):
            if j == i or not Tj: continue
            # g_i ≤ g_j  ⇔  some plane B of g_j is at least every plane A of g_i  (or edge j cannot reach there)
            parts = [r for r in (_region(box, [(A, B) for A in Ti]) for B in Tj) if r is not None]
            if shadows[j] is not None: parts.append(shadows[j])
            if not parts: F = None; break
            F = _I(F, _UA(parts) if len(parts) > 1 else parts[0])
            if F.is_empty: F = None; break
        if F is None: continue
        if taken is not None: F = _D(F, taken)
        if F.is_empty or F.area < MIN_FACE: continue
        taken = F if taken is None else _U(taken, F)
        for a, A in enumerate(Ti):           # where each of g_i's planes is the highest
            if len(Ti) == 1: sub = F
            else:
                r = _region(box, [(A2, A) for a2, A2 in enumerate(Ti) if a2 != a])
                if r is None: continue
                sub = _I(F, r)
            for P in _polys(sub if sub.is_valid else sub.buffer(0)):
                if P.area >= MIN_FACE: faces.append((i, A, P))
    return faces


def _ear_clip(pts):
    """Triangles (index triples) of a simple counter-clockwise polygon."""
    idx = list(range(len(pts))); tris = []
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1; n = len(idx); found = False
        for k in range(n):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % n]
            A, B, C = pts[i0], pts[i1], pts[i2]
            cr = cross(A, B, C)
            if cr <= 1e-9:
                if abs(cr) <= 1e-9 * max(1.0, abs(B[0]) + abs(B[1])):     # collinear: drop the middle point
                    idx.pop(k); found = True; break
                continue
            inside = False
            for j in idx:
                if j in (i0, i1, i2): continue
                P = pts[j]
                if cross(A, B, P) >= -1e-9 and cross(B, C, P) >= -1e-9 and cross(C, A, P) >= -1e-9: inside = True; break
            if inside: continue
            tris.append((i0, i1, i2)); idx.pop(k); found = True; break
        if not found: return None
    if len(idx) == 3: tris.append(tuple(idx))
    return tris


def triangles_2d(P):
    """Triangles [(p, q, r)] covering a polygon (ear clipping; Delaunay filtered by the polygon for odd shapes)."""
    if not P.interiors:
        pts = list(P.exterior.coords)[:-1]
        if not Polygon(pts).exterior.is_ccw: pts = pts[::-1]
        clean = []
        for q in pts:
            if not clean or math.dist(q, clean[-1]) > 1e-6: clean.append(q)
        if len(clean) > 1 and math.dist(clean[0], clean[-1]) <= 1e-6: clean.pop()
        if len(clean) >= 3:
            t = _ear_clip(clean)
            if t: return [(clean[a], clean[b], clean[c]) for a, b, c in t]
    out = []
    for T in _delaunay(P):
        if P.contains(T.representative_point()):
            out.append(tuple(list(T.exterior.coords)[:3]))
    return out


def plane_of_edge(A, B, t):
    """z = t · (distance inside from the line A→B of a counter-clockwise ring), as (a, b, c)."""
    dx, dy = B[0] - A[0], B[1] - A[1]; L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L
    return (t * nx, t * ny, -t * (A[0] * nx + A[1] * ny))


def _neg(A): return (-A[0], -A[1], -A[2])
def _turn(a, b, c): return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
def _up(A, h): return (A[0], A[1], A[2] + h)


def segment_terms(A, B, t, cap_a=True, cap_b=True, signed=False):
    """t × the L∞ distance to the segment A–B (axis-parallel), as the maximum of up to four planes:
    max(|s|, −τ, τ − L) with s across the segment and τ along it. An end without its cap runs on as a ray (the
    segment's neighbour there is a vertical edge: a gable end, or a wall the roof leans on)."""
    dx, dy = B[0] - A[0], B[1] - A[1]; L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    s = plane_of_edge(A, B, t)
    tau = (t * ux, t * uy, -t * (A[0] * ux + A[1] * uy))
    T = [s] if signed else [s, _neg(s)]      # signed: the plane runs on down outside its line (a clipped hip's rake)
    if cap_a: T.append(_neg(tau))
    if cap_b: T.append((tau[0], tau[1], tau[2] - t * L))
    return T


def zf_plane(A, x, y): return A[0] * x + A[1] * y + A[2]


def _rings(P):
    out = []
    for G in _polys(P):
        out.append(list(G.exterior.coords)[:-1])
        out += [list(h.coords)[:-1] for h in G.interiors]
    return out


def _grow(P, ring, ang, d):
    """The footprint grown by d across its vertical edges (gable rakes, the walls a roof leans on), or P."""
    if not any(a >= 89.9 for a in ang): return P
    Q = offset_edges(ring, [d if a >= 89.9 else 0.0 for a in ang])
    if Q is None: return P
    G = Polygon(Q)
    return G if G.is_valid else P


def _shadows(ring, ang, outline, lift=None):
    """Per sloped edge, the part of the plane its face cannot reach because a vertical edge (a wall the roof leans
    on, a gable) stands between: water on a face runs straight to its own eave, so a face never crosses a wall."""
    n = len(ring)
    x0, y0, x1, y1 = outline.bounds
    far = 4 * (max(x1 - x0, y1 - y0) + 1000.0)
    walls = [(ring[k], ring[(k + 1) % n]) for k in range(n) if (ang[k] >= 89.9 or (lift and lift[k])) and math.dist(ring[k], ring[(k + 1) % n]) >= 1]
    out = []
    for i in range(n):
        if ang[i] >= 89.9 or not walls: out.append(None); continue
        A, B = ring[i], ring[(i + 1) % n]
        L = math.dist(A, B)
        if L < 1: out.append(None); continue
        ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L; nx, ny = -uy, ux          # along, inward
        boxes = []
        for P_, Q_ in walls:
            wx, wy = Q_[0] - P_[0], Q_[1] - P_[1]; wl = math.hypot(wx, wy)
            if abs(wx * ux + wy * uy) / wl < 0.999: continue                   # only walls parallel to the edge cast shadows
            d = (P_[0] - A[0]) * nx + (P_[1] - A[1]) * ny                       # the wall's depth in from the edge
            if d <= 1.0: continue
            a0 = (P_[0] - A[0]) * ux + (P_[1] - A[1]) * uy; a1 = (Q_[0] - A[0]) * ux + (Q_[1] - A[1]) * uy
            a0, a1 = min(a0, a1) + 0.5, max(a0, a1) - 0.5
            if a1 - a0 < 1: continue
            pt = lambda a_, d_: (A[0] + ux * a_ + nx * d_, A[1] + uy * a_ + ny * d_)
            boxes.append(Polygon([pt(a0, d + 0.5), pt(a1, d + 0.5), pt(a1, far), pt(a0, far)]))
        out.append(_UA(boxes) if boxes else None)
    return out


def surface(outline, ring, ang, cap_h=None, lift=None, planar=False):
    """The roof over `outline` from the eave edges of `ring` (angles `ang`), heights relative to the ring's plate.
    Returns (faces [(edge, plane, Polygon)], deck Polygon or None): with cap_h, faces stop at that height and the
    deck is the part of the outline above it.

    A convex outline (a rectangle) takes the lowest of its sloped edges' planes, each at its own pitch (saltbox,
    shed). Any other outline is rectilinear with one pitch t: the roof is t × the signed L∞ distance to the outline
    (its straight skeleton); the eaves outside the walls are the mirror image (_grow decides which side is inside).
    lift[i] (mm): edge i's plane starts that high on its line — a gable wall up to there, a clipped hip above
    (jerkinhead); for the rest of the roof such an edge is a gable."""
    n = len(ring)
    lift = lift or [0.0] * n
    lifted = [bool(x) for x in lift]
    ang_v = [90.0 if lifted[i] else a for i, a in enumerate(ang)]     # the walls as the other edges see them
    P = Polygon(ring)
    sl = [i for i in range(n) if ang[i] < 89.9]
    if not sl: return [], None
    if planar or P.convex_hull.area - P.area < 1.0:
        terms = [[_up(plane_of_edge(ring[i], ring[(i + 1) % n], math.tan(math.radians(ang[i]))), lift[i])] if ang[i] < 89.9 else [] for i in range(n)]
        faces = envelope_faces(outline, terms)
    else:
        # one pitch on a rectilinear outline: t × the L∞ distance to the nearest sloped edge (its straight skeleton);
        # vertical edges are no sites at all, and their sloped neighbours run on across them as rays
        t = math.tan(math.radians(min(ang[i] for i in sl)))
        terms = []
        for i in range(n):
            if ang[i] >= 89.9: terms.append([]); continue
            A, B = ring[i], ring[(i + 1) % n]
            if math.dist(A, B) < 1: terms.append([]); continue
            # an end runs on as a ray only past a gable at a convex corner (outside the walls); at a reflex corner it
            # would run on through the house and pull a valley across it
            ca = ang_v[i - 1] < 89.9 or _turn(ring[i - 1], A, B) < 0
            cb = ang_v[(i + 1) % n] < 89.9 or _turn(A, B, ring[(i + 2) % n]) < 0
            terms.append([_up(T, lift[i]) for T in segment_terms(A, B, t, cap_a=ca, cap_b=cb, signed=lifted[i])])
        raw = envelope_faces(outline, terms, _shadows(ring, ang, outline, lift))
        inside = _grow(P, ring, ang_v, 400.0)        # the roof rises inside the walls (and over rakes), falls over the eaves
        faces = []
        for e, A, Q in raw:
            for G in _polys(_I(Q, inside)):
                if G.area >= MIN_FACE: faces.append((e, A, G))
            for G in _polys(_D(Q, inside)):
                if G.area >= MIN_FACE: faces.append((e, _neg(A), G))
    if cap_h is None: return faces, None
    below, deck = [], []
    for i, A, Q0 in faces:
        x0, y0, x1, y1 = Q0.bounds
        m = max(x1 - x0, y1 - y0) + 1000.0
        box = [(x0 - m, y0 - m), (x1 + m, y0 - m), (x1 + m, y1 + m), (x0 - m, y1 + m)]
        lo = _region(box, [(A, (0.0, 0.0, cap_h))]); hi = _region(box, [((0.0, 0.0, cap_h), A)])
        for Q in _polys(_I(Q0, lo) if lo is not None else None):
            if Q.area >= MIN_FACE: below.append((i, A, Q))
        for Q in _polys(_I(Q0, hi) if hi is not None else None):
            if Q.area >= MIN_FACE: deck.append(Q)
    D = _UA(deck).buffer(0.5, join_style=2).buffer(-0.5, join_style=2) if deck else None
    return below, (D if D is not None and not D.is_empty else None)


def _on_line(p, q, A, B, tol=2.0):
    """Is segment p–q on segment A–B's line and within it?"""
    dx, dy = B[0] - A[0], B[1] - A[1]; L = math.hypot(dx, dy)
    if L < 1: return False
    for r in (p, q):
        if abs((r[0] - A[0]) * dy - (r[1] - A[1]) * dx) / L > tol: return False
        t = ((r[0] - A[0]) * dx + (r[1] - A[1]) * dy) / (L * L)
        if t < -tol / L or t > 1 + tol / L: return False
    return True


def gable_walls(faces, ring, ang, z_base):
    """Vertical faces along the gable (90°) edges of `ring`: from z_base up to the roof's profile on that edge."""
    out = []
    n = len(ring)
    for i in range(n):
        if ang[i] < 89.9: continue
        A, B = ring[i], ring[(i + 1) % n]
        for _e, Pl, P in faces:
            cs = list(P.exterior.coords)
            for k in range(len(cs) - 1):
                p, q = cs[k], cs[k + 1]
                if math.dist(p, q) < 1 or not _on_line(p, q, A, B): continue
                zp, zq = zf_plane(Pl, *p), zf_plane(Pl, *q)
                if max(zp, zq) - z_base < 30: continue
                quad = [(p[0], p[1], z_base), (q[0], q[1], z_base), (q[0], q[1], max(zq, z_base)), (p[0], p[1], max(zp, z_base))]
                out.append(quad)
    return out


class _Mesh:
    """Vertices shared by position (to 0.1 mm) and faces as vertex-index lists."""
    def __init__(self):
        self.V, self.F, self.ix = [], [], {}
    def v(self, p):
        k = (round(p[0], 1), round(p[1], 1), round(p[2], 1))
        if k not in self.ix: self.ix[k] = len(self.V); self.V.append(k)
        return self.ix[k]
    def tri(self, a, b, c):
        ia, ib, ic = self.v(a), self.v(b), self.v(c)
        if len({ia, ib, ic}) == 3: self.F.append([ia, ib, ic])
    def arrays(self):
        return np.array(self.V, float).reshape(-1, 3), self.F


def mesh_of(faces, z0, walls=(), deck=None, deck_z=None):
    M = _Mesh()
    for _e, A, P in faces:
        for p, q, r in triangles_2d(P):
            pts = [(x, y, z0 + zf_plane(A, x, y)) for x, y in (p, q, r)]
            a, b, c = pts
            # every roof triangle faces up
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0: b, c = c, b
            M.tri(a, b, c)
    if deck is not None:
        for P in _polys(deck):
            for p, q, r in triangles_2d(P):
                a, b, c = [(x, y, z0 + deck_z) for x, y in (p, q, r)]
                if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0: b, c = c, b
                M.tri(a, b, c)
    for quad in walls:
        a, b, c, d = [(x, y, z0 + z) for x, y, z in quad]
        M.tri(a, b, c); M.tri(a, c, d)
    return M.arrays()


def remove_jogs(poly, T=2000.0, max_add=0.40, forbid=None):
    """Merge slopes that face the same way (2026-11-27). A short edge (≤ T) between two parallel eaves facing the same
    way is a step: one slope would stick out a little past the other and throw its own small ridge. The recessed eave
    is pushed out to the other's line (only ever adding area: a longer overhang there, the wall rises to the roof), so
    both are one slope. Cheapest steps first; a push never enters `forbid` (the storey above, a lower roof); total
    added area ≤ max_add of the original."""
    if poly.geom_type != "Polygon" or poly.interiors: return poly
    A0 = poly.area; P = poly
    for _ in range(40):
        pts = ring_of(P); n = len(pts)
        if n <= 4: break
        cands = []
        for i in range(n):
            a, b, c_, d = (np.array(pts[(i + k) % n], float) for k in range(4))   # edges ab, bc (the step), cd
            e1, e2, e3 = b - a, c_ - b, d - c_
            L2 = np.linalg.norm(e2)
            if L2 < 1 or L2 > T or np.linalg.norm(e1) < 1 or np.linalg.norm(e3) < 1: continue
            u1, u3 = e1 / np.linalg.norm(e1), e3 / np.linalg.norm(e3)
            if u1 @ u3 < 0.999: continue                                       # not a step (ab ∥ cd, same direction)
            nrm = np.array([u1[1], -u1[0]])                                     # outward normal of a CCW ring
            off1, off3 = nrm @ a, nrm @ c_
            if off1 < off3:     # ab is recessed: push it out to cd's line
                cand = [tuple(a + (off3 - off1) * nrm), tuple(b + (off3 - off1) * nrm)]; idx = ((i) % n, (i + 1) % n); add = (off3 - off1) * np.linalg.norm(e1)
            else:               # cd is recessed: push it out to ab's line
                cand = [tuple(c_ + (off1 - off3) * nrm), tuple(d + (off1 - off3) * nrm)]; idx = ((i + 2) % n, (i + 3) % n); add = (off1 - off3) * np.linalg.norm(e3)
            cands.append((add, idx, cand))
        done = False
        for add, idx, cand in sorted(cands, key=lambda t: t[0]):
            q = list(pts); q[idx[0]], q[idx[1]] = cand
            Q = Polygon(q)
            if not Q.is_valid: Q = Q.buffer(0)
            if Q.geom_type != "Polygon" or Q.area < P.area - 1 or Q.area > A0 * (1 + max_add): continue
            if forbid is not None and _I(_D(Q, P), forbid).area > 1.0: continue
            U = _U(Q, P)
            if U.geom_type != "Polygon" or U.interiors: continue
            P = Polygon(_simplify(list(U.exterior.coords)[:-1])); done = True; break
        if not done: break
    return P


def ring_of(poly):
    """Exterior ring without the closing point, counter-clockwise, collinear points removed."""
    pts = list(poly.exterior.coords)[:-1]
    if not Polygon(pts).exterior.is_ccw: pts = pts[::-1]
    return _simplify(pts)


def _simplify(pts):
    out = []
    n = len(pts)
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-6: out.append(b)
    return out


def edge_normal(a, b):
    """Outward unit normal of edge a→b of a counter-clockwise ring."""
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
    return (dy / L, -dx / L)


def side(a, b):
    """front (outward normal −y), back (+y), left (−x), right (+x), or 'oblique'."""
    nx, ny = edge_normal(a, b)
    if abs(ny) > 0.99: return "front" if ny < 0 else "back"
    if abs(nx) > 0.99: return "left" if nx < 0 else "right"
    return "oblique"


def offset_edges(ring, d):
    """Move edge i outward by d[i] and rebuild the ring from consecutive line intersections (rectilinear-safe)."""
    n = len(ring); lines = []
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]; nx, ny = edge_normal(a, b)
        lines.append(((a[0] + nx * d[i], a[1] + ny * d[i]), (b[0] - a[0], b[1] - a[1])))
    out = []
    for i in range(n):
        (p, u), (q, v) = lines[i - 1], lines[i]
        den = u[0] * v[1] - u[1] * v[0]
        if abs(den) < 1e-9: out.append((q[0], q[1])); continue
        t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / den
        out.append((p[0] + u[0] * t, p[1] + u[1] * t))
    P = Polygon(out)
    if not P.is_valid or abs(P.area) < 1: return None
    # every edge must keep its direction (no edge flipped by a large neighbouring offset)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]; c, e = out[i], out[(i + 1) % n]
        if (b[0] - a[0]) * (e[0] - c[0]) + (b[1] - a[1]) * (e[1] - c[1]) <= 0: return None
    return out


def _split_at(ring, W):
    """The ring with extra vertices where the wall polygon W's corners lie on its edges (so an edge that is partly
    against W and partly outside is two edges)."""
    pts = []
    for P in _polys(W):
        pts += list(P.exterior.coords)[:-1]
        for h in P.interiors: pts += list(h.coords)[:-1]
    out, n = [], len(ring)
    for i in range(n):
        A, B = ring[i], ring[(i + 1) % n]
        dx, dy = B[0] - A[0], B[1] - A[1]; L2 = dx * dx + dy * dy
        out.append(A)
        if L2 < 1: continue
        L = math.sqrt(L2); cut = []
        for p in pts:
            if abs((p[0] - A[0]) * dy - (p[1] - A[1]) * dx) / L > 1.0: continue
            t = ((p[0] - A[0]) * dx + (p[1] - A[1]) * dy) / L2
            if 1.0 / L < t < 1 - 1.0 / L: cut.append(t)
        for t in sorted(set(round(t, 9) for t in cut)):
            out.append((A[0] + t * dx, A[1] + t * dy))
    return out


def _abutting(ring, W, probe=100.0):
    """Edges with the wall polygon W just outside them (the roof leans on that wall)."""
    out = []
    for i in range(len(ring)):
        a, b = ring[i], ring[(i + 1) % len(ring)]
        if math.dist(a, b) < 1: out.append(False); continue
        nx, ny = edge_normal(a, b)
        m = Point((a[0] + b[0]) / 2 + nx * probe, (a[1] + b[1]) / 2 + ny * probe)
        out.append(bool(W.contains(m)))
    return out


# ------------------------------------------------------------------------------------------------ programmes
def wing_end(P, a, b):
    """Is edge a-b the end of a wing? The wing behind it (swept inward until it leaves the outline) is at least as
    deep as the edge is long — a long eave of an L/T/Z stays sloped, so its roof never drains onto the next wing."""
    L = math.dist(a, b)
    if L < 1.0: return False
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, ny = (-uy, ux) if P.exterior.is_ccw else (uy, -ux)          # inward normal
    deep = float("inf")
    for f in (0.25, 0.5, 0.75):
        x, y = a[0] + (b[0] - a[0]) * f + nx * 1.0, a[1] + (b[1] - a[1]) * f + ny * 1.0
        ray = LineString([(x, y), (x + nx * 1e6, y + ny * 1e6)])
        hit = _I(ray, P.exterior)
        pts = [g for g in getattr(hit, "geoms", [hit]) if not g.is_empty]
        d = min((math.hypot(q.x - x, q.y - y) for g in pts for q in ([g] if g.geom_type == "Point" else [Point(c) for c in g.coords])), default=0.0)
        deep = min(deep, d)
    return deep >= 0.9 * L


def stage_angles(ring, stage, abut=None):
    """Per-edge angle for one stage: base pitch, per-side overrides, gable sides at 90°, abutting edges at 90°."""
    ang = []
    P = Polygon(ring)
    bent = P.convex_hull.area - P.area > 1.0          # an L, T or Z: gables only on the ends of its wings
    for i in range(len(ring)):
        a, b = ring[i], ring[(i + 1) % len(ring)]
        sd = side(a, b)
        x = stage.get("sides", {}).get(sd, stage["angle"])
        g = stage.get("gable")
        # a gable stands between two convex corners (a free end); next to a reflex corner it would leave the valley
        # beside it level, so that end stays hipped
        convex = _turn(ring[i - 1], a, b) > 0 and _turn(a, b, ring[(i + 2) % len(ring)]) > 0
        end = not bent or (convex and wing_end(P, a, b))
        if g == "x" and sd in ("left", "right") and end: x = 90.0
        if g == "y" and sd in ("front", "back") and end: x = 90.0
        if g == "front" and sd != "front": x = 90.0                       # shed rising from the front
        if abut is not None and abut[i]: x = 90.0
        ang.append(float(x))
    return ang


def merrell_gables(ring, angles, fixed=None):
    """Merrell 2010 §6: hip faces without a horizontal top edge become gables. A hip end whose face peaks in a point
    (and whose two neighbours still slope) is set to 90°: its neighbours' planes then run on to the gable wall.
    fixed: edges that stay as they are (walls the roof leans on)."""
    P = Polygon(ring)
    try: faces, _ = surface(P, ring, angles)
    except Exception: return list(angles)
    n = len(ring)
    # which edge each face belongs to: the ring edge its piece lies along (faces of the convex case carry it already)
    owner = []
    for e, A, Q in faces:
        best, bl = None, 1.0
        for i in range(n):
            if angles[i] >= 89.9: continue
            ln = _I(LineString([ring[i], ring[(i + 1) % n]]), Q.boundary).length    # shares the eave line
            if ln > bl: bl, best = ln, i
        owner.append(best)
    out = list(angles)
    cands = []
    for i in range(n):
        if angles[i] >= 89.9 or (fixed and fixed[i]): continue
        L = math.dist(ring[i], ring[(i + 1) % n])
        if L < 2500: continue                          # a gable narrower than 2.5 m would be a gablet, not a gable
        # an end of a wing: narrower than the two eaves beside it (a long eave never turns into a gable wall)
        Lp, Ln = math.dist(ring[i - 1], ring[i]), math.dist(ring[(i + 1) % n], ring[(i + 2) % n])
        if L > 0.8 * min(Lp, Ln): continue
        if _turn(ring[i - 1], ring[i], ring[(i + 1) % n]) <= 0 or _turn(ring[i], ring[(i + 1) % n], ring[(i + 2) % n]) <= 0: continue
        tops, zt = set(), -1e18
        for (e, A, Q), o in zip(faces, owner):
            if o != i: continue
            for x, y in list(Q.exterior.coords)[:-1]:
                z = zf_plane(A, x, y)
                if z > zt + 1e-3: zt, tops = z, {(round(x, 0), round(y, 0))}
                elif abs(z - zt) <= 1e-3: tops.add((round(x, 0), round(y, 0)))
        if len(tops) == 1: cands.append((L, i))       # the face peaks in a point: a hip end → gable candidate
    for L, i in sorted(cands, reverse=True):
        # a gable sits between two sloped eaves: both neighbours must still slope
        if out[(i - 1) % n] < 89.9 and out[(i + 1) % n] < 89.9: out[i] = 90.0
    if sum(1 for a in out if a < 89.9) < 2: return list(angles)      # a pyramid stays hipped
    return out


PROGRAMMES = {
    # name: list of stages; angle in degrees, h = stage height limit (mm), gable = which sides stay vertical
    "hip":          lambda p: [dict(angle=p)],
    "pyramid":      lambda p: [dict(angle=p)],
    "side_gable":   lambda p: [dict(angle=p, gable="x")],
    "front_gable":  lambda p: [dict(angle=p, gable="y")],
    "cross_gable":  lambda p: [dict(angle=p, gable="auto")],            # Merrell's triangle-face rule on any outline
    "steep_gable":  lambda p: [dict(angle=p, gable="auto")],
    "low_gable":    lambda p: [dict(angle=p, gable="auto")],
    "saltbox":      lambda p: [dict(angle=p, gable="x", sides={"front": p, "back": max(12, p * 0.55)})],
    "shed":         lambda p: [dict(angle=p, gable="front")],
    "dutch_gable":  lambda p: [dict(angle=p, h=1300), dict(angle=p, gable="x")],          # hip below, gablet above
    "jerkinhead":   lambda p: [dict(angle=p, gable="x", h=2200), dict(angle=p)],          # gable below, clipped hip above
    "mansard":      lambda p: [dict(angle=72, h=2600), dict(angle=12)],                   # steep lower slope, low cap
    "gambrel":      lambda p: [dict(angle=62, gable="x", h=2000), dict(angle=24, gable="x")],
    "a_frame":      lambda p: [dict(angle=max(p, 58), gable="auto")],
    "flat":         lambda p: [dict(angle=1.19)],                                         # 1/4:12 tapered insulation
}


def _split_at_h(faces, lim):
    """Faces cut at height lim: (below, above) lists of (edge, plane, Polygon)."""
    below, above = [], []
    for i, A, Q0 in faces:
        x0, y0, x1, y1 = Q0.bounds
        m = max(x1 - x0, y1 - y0) + 1000.0
        box = [(x0 - m, y0 - m), (x1 + m, y0 - m), (x1 + m, y1 + m), (x0 - m, y1 + m)]
        lo = _region(box, [(A, (0.0, 0.0, lim))]); hi = _region(box, [((0.0, 0.0, lim), A)])
        for dst, r in ((below, lo), (above, hi)):
            if r is None: continue
            for Q in _polys(_I(Q0, r)):
                if Q.area >= MIN_FACE: dst.append((i, A, Q))
    return below, above


def infill_walls(faces, walls0, ring):
    """Where one merged slope spans a jog, the recessed wall stands under the roof: it rises from its plate (z 0) to
    the roof. Only walls of `walls0` that are not on the roof ring's own edges (those are eaves or gables)."""
    if walls0 is None: return []
    n = len(ring); out = []
    for g in _polys(walls0):
        cs = ring_of(g); m = len(cs)
        for k in range(m):
            A, B = cs[k], cs[(k + 1) % m]
            if any(_on_line(A, B, ring[i], ring[(i + 1) % n], tol=2.0) for i in range(n)): continue
            seg = LineString([A, B])
            for _e, Pl, P in faces:
                hit = _I(seg, P)
                for h in getattr(hit, "geoms", [hit]):
                    if h.is_empty or h.geom_type != "LineString" or h.length < 1: continue
                    p, q = h.coords[0], h.coords[-1]
                    zp, zq = zf_plane(Pl, *p), zf_plane(Pl, *q)
                    if max(zp, zq) < 30: continue
                    out.append([(p[0], p[1], 0.0), (q[0], q[1], 0.0), (q[0], q[1], max(zq, 0.0)), (p[0], p[1], max(zp, 0.0))])
    return out


def step_walls(faces, region, z_base):
    """Vertical faces where `faces` (inside `region`) stand above z_base on the region's boundary (a Dutch gablet)."""
    out = []
    edges = []
    for g in _polys(region):
        for r in [g.exterior] + list(g.interiors):
            cs = list(r.coords); edges += list(zip(cs, cs[1:]))
    for _e, Pl, P in faces:
        cs = list(P.exterior.coords)
        for k in range(len(cs) - 1):
            p, q = cs[k], cs[k + 1]
            if math.dist(p, q) < 1: continue
            if not any(_on_line(p, q, A, B, tol=1.0) for A, B in edges): continue
            zp, zq = zf_plane(Pl, *p), zf_plane(Pl, *q)
            if max(zp, zq) - z_base < 30: continue
            out.append([(p[0], p[1], z_base), (q[0], q[1], z_base), (q[0], q[1], max(zq, z_base)), (p[0], p[1], max(zp, z_base))])
    return out


def _roof_one(ring, stages, ab, prog_here, programme, pitch, eave, rake, W, cap_h, z0, pieces, info, fallbacks, walls0=None):
    """The whole programme over one wall ring, as ONE surface: every stage is the same lower envelope with its
    heights remapped (gambrel, mansard), its ends lifted (jerkinhead) or its ends dropped above the break (Dutch
    gable). No stage ever builds on another stage's deck, so a wing of an L or Z keeps draining to its own eaves."""
    s1 = stages[0]
    ang = stage_angles(ring, s1, ab)
    if s1.get("gable") == "auto": ang = merrell_gables(ring, ang, fixed=ab)
    if prog_here == "flat": ang = [1.19] * len(ring)
    if not any(a < 89.9 for a in ang):               # nothing slopes (all walls): fall back to a low hip
        ang = [a if (ab is None or not ab[i]) else 90.0 for i, a in enumerate([max(12.0, min(pitch, 30.0))] * len(ring))]
        fallbacks.append("all edges vertical → hip")
        if not any(a < 89.9 for a in ang): return
    planar = False
    if s1.get("gable") == "front" and Polygon(ring).convex_hull.area - Polygon(ring).area > 1.0:
        # a shed over an L/T/Z: ONE plane rising from the front line the whole house stands behind; every other
        # edge (a recessed front too) is a wall run up to that plane, so no part of it can drain inward
        def behind(i):
            A_ = plane_of_edge(ring[i], ring[(i + 1) % len(ring)], 1.0)
            return all(zf_plane(A_, *q) >= -1.0 for q in ring)
        keep = [i for i in range(len(ring)) if ang[i] < 89.9 and behind(i)]
        if keep:
            ang = [a if i in keep else 90.0 for i, a in enumerate(ang)]; planar = True
    # eaves: each sloped edge moves out by d_i = Δz / tan α_i, so every eave is at the same height, Δz under the wall
    # plate; gable (90°) edges get a small rake; edges against a wall stay on it
    ref = min([a for a in ang if a < 89.9] or [pitch])
    dz = eave * math.tan(math.radians(min(ref, 40))) if eave > 0 else 0.0   # steep stages keep a short overhang
    d = [0.0 if (ab is not None and ab[i]) else (rake if a >= 89.9 else dz / math.tan(math.radians(a))) for i, a in enumerate(ang)]
    er = offset_edges(ring, d) if eave > 0 else ring
    if er is None: er, dz = ring, 0.0; fallbacks.append("no eave")
    outline = Polygon(er)
    if not outline.is_valid: outline = outline.buffer(0)
    if W is not None: outline = _D(outline, W)
    h = s1.get("h") if prog_here != "flat" and len(stages) > 1 else None
    lim = (h - dz) if h is not None else ((cap_h - dz) if cap_h else None)
    walls, deck, wall_ang = [], None, ang
    if h is None:                                          # one stage (a wing may stop at a flat deck)
        faces, deck = surface(outline, ring, ang, cap_h=lim, planar=planar)
        shown = [ang]
    else:
        s2 = stages[1]
        if s1.get("gable") == s2.get("gable") and not s1.get("sides") and not s2.get("sides"):
            # gambrel, mansard: the same sites all the way up, a second pitch above the break
            faces, _ = surface(outline, ring, ang)
            lo, hi = _split_at_h(faces, lim)
            r = math.tan(math.radians(s2["angle"])) / math.tan(math.radians(s1["angle"]))
            faces = lo + [(i, (A[0] * r, A[1] * r, A[2] * r + lim * (1 - r)), Q) for i, A, Q in hi]
            shown = [ang, [a if a >= 89.9 else s2["angle"] for a in ang]]
        elif s1.get("gable") and not s2.get("gable"):
            # jerkinhead: gable walls up to the break, a clipped hip from there (the ends' planes start at lim)
            ang2 = stage_angles(ring, s2, ab)
            ends = [ang[i] >= 89.9 and ang2[i] < 89.9 for i in range(len(ring))]
            a2 = [ang2[i] if ends[i] else ang[i] for i in range(len(ring))]
            faces, _ = surface(outline, ring, a2, lift=[lim + dz if e else 0.0 for e in ends])
            shown = [ang, ang2]
        else:
            # Dutch gable: a hip up to the break; above it the sides run on to a gablet wall
            ang2 = stage_angles(ring, s2, ab)
            if not any(a < 89.9 for a in ang2): ang2 = ang
            hip, D = surface(outline, ring, ang, cap_h=lim)
            top, _ = surface(outline, ring, ang2)
            faces = list(hip)
            if D is not None:
                for i, A, Q in top:
                    for G in _polys(_I(Q, D)):
                        if G.area >= MIN_FACE: faces.append((i, A, G))
                walls += step_walls([f for f in faces[len(hip):]], D, lim)
            shown = [ang, ang2]
    if not faces and deck is None: return
    walls = gable_walls(faces, er, wall_ang, -dz) + walls + infill_walls(faces, walls0, ring)
    V, F = mesh_of(faces, z0, walls, deck=deck, deck_z=lim)
    role = "roof_flat" if (prog_here == "flat" and programme != "flat") else "roof"
    pieces.append((role, V, F))
    for k, a_ in enumerate(shown):
        info.append({"stage": k, "angles": sorted(set(round(x, 1) for x in a_)), "h": stages[k].get("h") if k < len(stages) else None,
                     "flat_void": role == "roof_flat", "deck": deck is not None and k == len(shown) - 1})


def roof(region, programme, pitch, z_plate, eave, rake=120, abut=None, material="shingle", cap_h=None, walls=None):
    """Roof over one region polygon (mm). abut: the walls this roof leans on (a Polygon: the storey above for a
    wing, the house for a porch) — edges against them stay vertical and take no eave. cap_h: a flat deck at that
    height above the eave (a wing stays under the upper floor's windows).
    Returns dict(pieces=[(role, V, F)], stages, classify, governing_angle, fallbacks)."""
    polys = [region] if isinstance(region, Polygon) else list(region.geoms)
    W = abut.buffer(0.5, join_style=2) if abut is not None and not abut.is_empty else None
    pieces, info, fallbacks = [], [], []
    for P in polys:
        if P.area < 1e5: continue
        ring = ring_of(P)
        ab = None
        if W is not None:
            ring = _split_at(ring, W)
            ab = _abutting(ring, W)
            if not any(ab): ab = None
        prog_here = programme
        if ab is not None and all(ab):                      # enclosed by the storey above (a void): flat roof
            prog_here = "flat"; ab = None
        stages = PROGRAMMES[prog_here](pitch if prog_here != "flat" else 0)
        _roof_one(ring, stages, ab, prog_here, programme, pitch, eave, rake, W, cap_h, z_plate, pieces, info, fallbacks, walls)
    sloped = [a for st_ in info if not st_.get("flat_void") for a in st_["angles"] if a < 89.9]
    governing = min(sloped) if sloped else pitch                       # the shallowest sloped plane governs the covering
    out = {"pieces": pieces, "stages": info, "classify": classify(governing, material), "governing_angle": governing, "fallbacks": fallbacks}
    if any(st_.get("flat_void") for st_ in info): out["flat_parts"] = classify(1.19, "membrane")
    return out


def split_faces(V, F):
    """Split an extrusion mesh into sloped roof faces, vertical faces (gable walls / mansard cheeks), bottom."""
    slope, vert, bottom = [], [], []
    zmin = V[:, 2].min()
    for f in F:
        P = V[f]; n = np.cross(P[1] - P[0], P[2] - P[0]); L = np.linalg.norm(n)
        if L < 1e-9: continue
        n = n / L
        if abs(n[2]) < 1e-3: vert.append(f)
        elif n[2] < 0 and np.allclose(P[:, 2], zmin, atol=1e-3): bottom.append(f)
        else: slope.append(f)
    return slope, vert, bottom


# ------------------------------------------------------------------------------------------------ whole building
def cells_poly(mask, c):
    from shapely.geometry import box as sbox
    ys, xs = np.nonzero(mask)
    if not len(ys): return None
    return unary_union([sbox(x * c, y * c, (x + 1) * c, (y + 1) * c) for y, x in zip(ys, xs)]).buffer(0.5, join_style=2).buffer(-0.5, join_style=2)


def _wall_poly(mask, c):
    """The walls a roof may lean on, as a polygon (cells of `mask`), or None."""
    return cells_poly(mask, c) if mask.any() else None


def LOWER_CAP(slab):
    """2026-11-02: a lower roof that meets an upper wall stops 150 mm under the upper windows' sills (sill 900 mm above
    the upper floor), so the upper floor keeps its windows (Merrell §6 drops a window a lower roof obstructs; before,
    lower roofs rose 2.3 m up the upper walls and buried 5 of ~15 upper windows per design). A deep wing gets a hip
    with a flat deck at that height."""
    return slab + 900 - 150 if os.environ.get("PAPER", "1") == "1" else None


def roof_plan(plan, st, slab=200):
    """Every roof of a building: the main roof over the top storey (the style's programme), lower roofs over the
    parts of a storey the storey above does not cover (same programme, edges against the upper wall vertical), and
    porch roofs on multi-storey houses (lean-to against the house). Pure geometry, shared by every builder."""
    rooms = plan["program"]["rooms"]
    labels = [np.array(L) for L in plan["labels"]]; S = len(labels)
    c = plan["cell"] * 1000; Hs = st["storey"] * 1000; R0 = st["raise_"] * 1000
    zf = lambda s: R0 + s * Hs
    indoor = [np.vectorize(lambda v: v > 0 and not rooms[v - 1].get("open_air"))(L).astype(bool) for L in labels]
    porch = [np.vectorize(lambda v: v > 0 and bool(rooms[v - 1].get("open_air")))(L).astype(bool) for L in labels]
    prog = st.get("roof_program") or st["roof"]
    mat = st.get("roofmat", "shingle"); mat = "membrane" if prog == "flat" else ("metal" if mat == "metal" else "tile" if mat == "tile" else "slate" if mat == "slate" else "shingle")
    eave = st["eave"] * 1000; pitch = st["pitch"]
    out = []
    # audit fix R7: on multi-storey houses a porch that adjoins the single-storey wing goes under the wing's roof
    # (as on one-storey houses); only porches against two-storey walls get their own lean-to
    porch_wing = np.zeros_like(porch[0])
    if S > 1 and porch[0].any():
        from scipy import ndimage
        wing0 = indoor[0] & ~indoor[1]; op = porch[0] & ~indoor[1]
        lab_, n_ = ndimage.label(op)
        grow = ndimage.binary_dilation(wing0)
        for k in range(1, n_ + 1):
            comp = lab_ == k
            if (comp & grow).sum() >= 2: porch_wing |= comp
    for s in range(S):
        top = indoor[s] | (porch[s] if S == 1 else (porch_wing if s == 0 else False))
        above = indoor[s + 1] if s + 1 < S else np.zeros_like(top)
        region = top & ~above
        if not region.any(): continue
        poly = cells_poly(region, c)
        if poly is None: continue
        main = s == S - 1
        walls0 = poly                         # the storey's own walls, before the roof outline is filled and merged
        if prog != "flat":
            # audit fix R3: notches narrower than the two eave overhangs would be closed by the eave offset and leave
            # the notch walls poking through the roof: fill them (never into the storey above; soffit under them)
            dmax = eave * 1.6 + 200
            Pc = poly.buffer(dmax, join_style=2).buffer(-dmax, join_style=2)
            if above.any():
                Ab = cells_poly(above, c)
                if Ab is not None: Pc = _D(Pc, Ab.buffer(1, join_style=2))
            if Pc.geom_type == "Polygon" and poly.area + 1e4 < Pc.area < poly.area * 1.15: poly = Pc
            # merged slopes: a jog up to 2 m in the outline would throw its own small hip ridge up the slope; the roof
            # spans it with one plane instead — the eave over the recessed wall reaches further out, and the wall
            # rises to meet it (infill) — never over a lower roof or the storey above
            # never over the storey above, nor up against its walls (a lower roof there would sit under its windows)
            Fb = cells_poly(above, c).buffer(900, join_style=2) if above.any() else None
            parts = []
            gs = _polys(poly)
            for k_, g in enumerate(gs):                              # each separate wing on its own
                others = [h for j_, h in enumerate(gs) if j_ != k_]
                fb = _UA([x for x in [Fb] + [h.buffer(300, join_style=2) for h in others] if x is not None]) if (Fb is not None or others) else None
                Pj = remove_jogs(g, forbid=fb)
                ok = Pj.geom_type == "Polygon" and g.area + 1e4 < Pj.area < g.area * 1.42 and len(Pj.exterior.coords) < len(g.exterior.coords)
                parts.append(Pj if ok else g)
            poly = parts[0] if len(parts) == 1 else MultiPolygon(parts)
        z_plate = zf(s) + Hs - slab
        pr = prog if prog in PROGRAMMES else ("side_gable" if "gable" in prog else "hip")
        if not main and pr in ("mansard", "gambrel", "dutch_gable", "jerkinhead", "a_frame"): pr = "hip"      # lower wings: simple roof
        # fixed gable sides only make sense on a rectangle: on L / T outlines and on wings, gables come from
        # Merrell's triangle-face rule instead, so each wing gets gables on its own short ends
        rect = poly.area / max(1.0, (poly.bounds[2] - poly.bounds[0]) * (poly.bounds[3] - poly.bounds[1])) > 0.97 and poly.geom_type == "Polygon"
        if pr in ("side_gable", "front_gable", "saltbox") and (not rect or not main): pr = "cross_gable"
        r = roof(poly, pr, pitch if pr != "flat" else 0, z_plate, eave if pr != "flat" else 0, abut=None if main else _wall_poly(above, c), material=mat, cap_h=None if main else (LOWER_CAP(slab) or Hs - 600), walls=walls0)
        # sanity cap: no roof may rise above what its narrowest span allows (h ≤ 1.6 · (w/2) · tan α_max)
        if pr != "flat":
            bx = poly.bounds; span = min(bx[2] - bx[0], bx[3] - bx[1])
            amax = max([a for st_ in r["stages"] for a in st_["angles"] if a < 89.9] or [pitch])
            hmax = 1.6 * span / 2 * math.tan(math.radians(min(amax, 75))) + eave
            if max(float(V[:, 2].max()) for _, V, _ in r["pieces"]) - z_plate > hmax:
                r = roof(poly, "hip", pitch, z_plate, eave, abut=None if main else _wall_poly(above, c), material=mat, cap_h=None if main else (LOWER_CAP(slab) or Hs - 600), walls=walls0); pr = "hip"; r["capped"] = True
        # proportion rule (ours): roof height ≤ 1.4 × storey height; lower the pitch, α' = atan(tan α · 1.4·H_s / H_r),
        # but never below the covering's NRCA-recommended slope
        if pr not in ("flat", "mansard", "gambrel") and not r.get("capped"):
            Hr = max(float(V[:, 2].max()) for _, V, _ in r["pieces"]) - z_plate
            if Hr > 1.4 * Hs:
                a2 = math.degrees(math.atan(math.tan(math.radians(pitch)) * 1.4 * Hs / Hr))
                a2 = max(a2, deg_from_rise(MIN_SLOPE.get(mat, (0, 4.0))[1]))
                if a2 < pitch - 0.5:
                    r = roof(poly, pr, a2, z_plate, eave, abut=None if main else _wall_poly(above, c), material=mat, cap_h=None if main else (LOWER_CAP(slab) or Hs - 600), walls=walls0); r["pitch_lowered"] = (pitch, round(a2, 1))
        out.append(dict(storey=s, kind="main" if main else "wing", programme=pr, poly=poly, z_plate=z_plate, **r))
    if S > 1 and porch[0].any():
        # audit fix R2: only the part of the porch the upper storey does not cover gets a roof (under an
        # overhang the upper floor is the porch ceiling), and it leans on walls of either storey
        open_porch = porch[0] & ~indoor[1] & ~porch_wing
        poly = cells_poly(open_porch, c) if open_porch.any() else None
        if poly is not None and poly.area < 1.5e6: poly = None          # slivers under 1.5 m² stay unroofed (eave covers them)
        if poly is not None:
            pp = 20.0                     # ≥ 4:12 (18.4°) so shingles meet the NRCA recommendation
            flat_style = prog == "flat"
            r = roof(poly, "flat" if flat_style else "hip", 0 if flat_style else pp, zf(0) + Hs - slab - 500, 0 if flat_style else 300,
                     abut=None if flat_style else _wall_poly(indoor[0] | indoor[1], c), material="membrane" if flat_style else mat)
            zpl = zf(0) + Hs - slab - 500; rec = dict(storey=0, kind="porch", programme="flat" if flat_style else "lean-to", poly=poly, z_plate=zpl, **r)
            # audit fix R7: the porch roof must stay ≥ 150 mm under any eave that overhangs it — first drop its
            # plate (not below door head + 300), then flatten it (≥ 3:12 standing-seam metal)
            if not flat_style:
                xs_ = np.arange(poly.bounds[0] + 150, poly.bounds[2], 300); ys_ = np.arange(poly.bounds[1] + 150, poly.bounds[3], 300)
                pts = [(x, y) for x in xs_ for y in ys_ if poly.contains(Point(x, y))]
                def excess(rr):
                    e = 0.0
                    for x, y in pts:
                        zo = height_at(out, x, y); zp_ = height_at([rr], x, y)
                        if zo is not None and zp_ is not None: e = max(e, zp_ - (zo - 150))
                    return e
                e = excess(rec); floor_z = zf(0) + 2400; pp2 = pp
                while e > 1 and (zpl - e >= floor_z or pp2 > 14.1):
                    if zpl - e >= floor_z: zpl -= e
                    else: pp2 = max(14.0, pp2 - 2.0)
                    r = roof(poly, "hip", pp2, zpl, 300, abut=_wall_poly(indoor[0] | indoor[1], c), material=mat if pp2 >= 18.4 else "metal")
                    rec = dict(storey=0, kind="porch", programme="lean-to", poly=poly, z_plate=zpl, **r); e = excess(rec)
                if pp2 < pp or zpl < zf(0) + Hs - slab - 500: rec["adjusted"] = dict(pitch=round(pp2, 1), z_plate=round(zpl), residual_mm=round(e))
                if pp2 < 18.4: rec["material"] = "metal"
            out.append(rec)
    return out


def height_at(roof_list, x, y, storey=None):
    """Highest roof surface above (x, y) (mm), or None: used to keep upper-storey windows above lower roofs."""
    best = None
    for R in roof_list:
        if storey is not None and R["storey"] != storey: continue
        for role, V, F in R["pieces"]:
            for f in F:
                if len(f) != 3: continue
                P = V[f]
                n = np.cross(P[1] - P[0], P[2] - P[0])
                if n[2] <= 1e-9: continue
                # barycentric point-in-triangle in plan
                (x1, y1), (x2, y2), (x3, y3) = P[0, :2], P[1, :2], P[2, :2]
                det = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
                if abs(det) < 1e-9: continue
                l1 = ((y2 - y3) * (x - x3) + (x3 - x2) * (y - y3)) / det
                l2 = ((y3 - y1) * (x - x3) + (x1 - x3) * (y - y3)) / det
                l3 = 1 - l1 - l2
                if min(l1, l2, l3) < -1e-9: continue
                z = l1 * P[0, 2] + l2 * P[1, 2] + l3 * P[2, 2]
                if best is None or z > best: best = z
    return best
