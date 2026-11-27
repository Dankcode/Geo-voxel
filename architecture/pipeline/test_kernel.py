"""Checks for the solid kernel, the IFC writer and the house-data file (2026-11-27).

    python architecture/pipeline/test_kernel.py        (or: python -m pytest architecture/pipeline/test_kernel.py)
"""
import json
import math
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kernel import Part, Vector as V, Rotation, Placement  # noqa: E402


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


def test_box_and_booleans():
    wall = Part.makeBox(4000, 200, 2700, V(0, 0, 0))
    assert close(wall.Volume, 4000 * 200 * 2700)
    door = Part.makeBox(900, 240, 2100, V(500, -20, 0))
    cut = wall.cut(door)
    assert close(cut.Volume, 4000 * 200 * 2700 - 900 * 200 * 2100)
    assert close(wall.common(door).Volume, 900 * 200 * 2100)
    assert close(wall.fuse(Part.makeBox(200, 4000, 2700, V(0, 0, 0))).Volume, 2 * 4000 * 200 * 2700 - 200 * 200 * 2700)
    bb = cut.BoundBox
    assert (bb.XMin, bb.YMax, bb.ZLength) == (0, 200, 2700)


def test_prism_any_direction_and_holes():
    tri = Part.Face(Part.makePolygon([V(0, 0, 0), V(0, 1000, 0), V(0, 500, 600), V(0, 0, 0)]))
    for d in (V(3000, 0, 0), V(-3000, 0, 0)):                     # both ways along the normal
        assert close(tri.extrude(d).Volume, 0.5 * 1000 * 600 * 3000)
    sq = Part.Face(Part.makePolygon([V(0, 0, 0), V(10, 0, 0), V(10, 10, 0), V(0, 10, 0), V(0, 0, 0)]))
    hole = Part.Face(Part.makePolygon([V(2, 2, 0), V(4, 2, 0), V(4, 4, 0), V(2, 4, 0), V(2, 2, 0)]))
    assert close(sq.cut(hole).extrude(V(0, 0, 3)).Volume, (100 - 4) * 3)
    sheared = sq.extrude(V(5, 0, 3))                              # oblique: same volume as the right prism
    assert close(sheared.Volume, 300)


def test_moves_and_placement():
    b = Part.makeBox(100, 10, 10)
    b.rotate(V(0, 0, 0), V(0, 0, 1), 90)
    bb = b.BoundBox
    assert close(bb.XMin, -10, 1e-6) and close(bb.YMax, 100)
    c = Part.makeBox(100, 10, 10).translated(V(5, 0, 0))
    assert close(c.BoundBox.XMin, 5)
    p = Part.makeBox(100, 10, 10)
    p.Placement = Placement(V(0, 0, 50), Rotation(V(1, 0, 0), V(0, 1, 0)))
    bb = p.BoundBox
    assert close(bb.YMax, 100) and close(bb.ZMin, 50)


def test_round_and_lofts():
    cyl = Part.makeCylinder(200, 1000, V(0, 0, 0))
    assert 0.97 < cyl.Volume / (math.pi * 200 ** 2 * 1000) <= 1.0
    cone = Part.makeCone(300, 0, 900, V(0, 0, 0), V(0, 1, 0))
    assert cone.BoundBox.YLength > 899
    sq = lambda r, z: Part.makePolygon([V(-r, -r, z), V(r, -r, z), V(r, r, z), V(-r, r, z), V(-r, -r, z)])
    frustum = Part.makeLoft([sq(10, 0), sq(5, 10)], True)
    assert close(frustum.Volume, 10 / 3 * (400 + 100 + 200))


def test_compound_mesh_and_ifc():
    from ifcwrite import IFCWriter
    comp = Part.makeCompound([Part.makeBox(1000, 1000, 1000), Part.makeBox(1000, 1000, 1000, V(2000, 0, 0))])
    v, f = comp.mesh_arrays()
    assert len(f) == 24 and v.shape[1] == 3
    W = IFCWriter("Test house", ["Level 1", "Level 2"], [0, 3000])
    W.add(Part.makeBox(4000, 200, 2700), "Wall", 0, "Wall", "#e9e1cf")
    W.add(comp, "Furniture", 1, "Boxes", "#8a6446")
    with tempfile.TemporaryDirectory() as d:
        path = W.write(os.path.join(d, "t.ifc"))
        assert open(path).read().startswith("ISO-10303-21;")
        try:
            import ifcopenshell                    # optional: reads the file back as other BIM tools would
        except ImportError:
            return
        m = ifcopenshell.open(path)
        assert len(m.by_type("IfcBuildingStorey")) == 2
        assert len(m.by_type("IfcWall")) == 1 and len(m.by_type("IfcFurniture")) == 1


def test_house_data_file():
    import housedata as HD
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "house-data.json")
        data, notes = HD.save({"styles": {"my_style": {"based_on": "craftsman", "walls": "#ABCDEF", "pitch": 99, "window": {"w": 1.2}},
                                          "Bad Key": {}, "cape_cod": {"shutters": "none"}},
                               "rooms": {"bedroom": 14, "nave": 3, "wc": 0.2}}, path)
        assert data["styles"]["my_style"] == {"based_on": "craftsman", "walls": "#abcdef", "pitch": 72, "window.w": 1.2}
        assert data["styles"]["cape_cod"] == {"shutters": "none"}
        assert "Bad Key" not in data["styles"] and data["rooms"] == {"bedroom": 14.0, "wc": 1.5}
        assert any("pitch clamped" in n for n in notes)
        assert json.load(open(path)) == data


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
