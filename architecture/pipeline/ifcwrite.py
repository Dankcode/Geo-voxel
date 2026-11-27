"""IFC4 export in plain Python (2026-11-27): replaces FreeCAD's Arch objects and importers.exportIFC.

One IfcProject → IfcSite → IfcBuilding → IfcBuildingStorey per level; each element is an IFC entity of its class
(IfcWall, IfcSlab, IfcWindow, IfcDoor, IfcRoof, IfcStair, IfcFurniture, …) with a triangulated body
(IfcTriangulatedFaceSet) and a surface colour. Units: millimetres, as the builders work. The file is written as
STEP text directly, with no library, so the same code runs on a computer and in the browser (Pyodide); IfcOpenShell,
FreeCAD, Blender (Bonsai), Revit and game-engine IFC importers read it (test_kernel.py opens it with IfcOpenShell).

    W = IFCWriter("1108 Park Boulevard", ["Level 1", "Level 2"], [0, 3100])
    W.add(shape, "Wall", storey=0, name="Exterior wall", colour="#e9e1cf")
    W.write("model.ifc")
"""
import time
import uuid

CLASS = {"Wall": "IFCWALL", "Slab": "IFCSLAB", "Column": "IFCCOLUMN", "Beam": "IFCBEAM", "Footing": "IFCFOOTING",
         "Railing": "IFCRAILING", "Stair": "IFCSTAIR", "Roof": "IFCROOF", "Covering": "IFCCOVERING",
         "Window": "IFCWINDOW", "Door": "IFCDOOR", "Furniture": "IFCFURNITURE", "Ramp": "IFCRAMP",
         "Transport Element": "IFCTRANSPORTELEMENT", "BuildingElementProxy": "IFCBUILDINGELEMENTPROXY"}
# IfcWindow and IfcDoor carry four more attributes than the other elements (overall height/width, types)
EXTRA = {"IFCWINDOW": ",$,$,$,$", "IFCDOOR": ",$,$,$,$"}

_B64 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"


def guid():
    """A new IFC GlobalId: a UUID in IFC's 22-character base-64."""
    return _compress(uuid.uuid4().bytes)


def _compress(b):
    num = int.from_bytes(b, "big")
    chars = [_B64[(num >> (6 * i)) & 63] for i in range(22)]
    chars[21] = _B64[(num >> 126) & 3]
    return "".join(reversed(chars))


def _s(text):
    """A STEP string: quotes doubled, non-ASCII as \\X2\\ hex."""
    out = []
    for ch in str(text):
        if ch == "'": out.append("''")
        elif ch == "\\": out.append("\\\\")
        elif 32 <= ord(ch) < 127: out.append(ch)
        else: out.append("\\X2\\%04X\\X0\\" % ord(ch))
    return "'" + "".join(out) + "'"


def _f(x):
    r = repr(round(float(x), 3))
    return r if ("." in r or "e" in r or "E" in r) else r + "."


class IFCWriter:
    def __init__(self, building_name, storey_names, elevations_mm):
        self.lines, self.n = [], 0
        e = self._e
        origin = e("IFCCARTESIANPOINT((0.,0.,0.))")
        self.axis = e(f"IFCAXIS2PLACEMENT3D({origin},$,$)")
        units = e("IFCUNITASSIGNMENT((" + ",".join([e("IFCSIUNIT(*,.LENGTHUNIT.,.MILLI.,.METRE.)"),
                                                     e("IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.)"),
                                                     e("IFCSIUNIT(*,.VOLUMEUNIT.,$,.CUBIC_METRE.)"),
                                                     e("IFCSIUNIT(*,.PLANEANGLEUNIT.,$,.RADIAN.)")]) + "))")
        ctx = e(f"IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,{self.axis},$)")
        self.body = e(f"IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,{ctx},$,.MODEL_VIEW.,$)")
        project = e(f"IFCPROJECT('{guid()}',$,{_s(building_name)},$,$,$,$,({ctx}),{units})")
        lp_site = e(f"IFCLOCALPLACEMENT($,{self.axis})")
        site = e(f"IFCSITE('{guid()}',$,'Site',$,$,{lp_site},$,$,.ELEMENT.,$,$,$,$,$)")
        lp_bld = e(f"IFCLOCALPLACEMENT({lp_site},{self.axis})")
        self.building = e(f"IFCBUILDING('{guid()}',$,{_s(building_name)},$,$,{lp_bld},$,$,.ELEMENT.,$,$,$)")
        e(f"IFCRELAGGREGATES('{guid()}',$,$,$,{project},({site}))")
        e(f"IFCRELAGGREGATES('{guid()}',$,$,$,{site},({self.building}))")
        self.storeys = []
        for name, z in zip(storey_names, elevations_mm):
            lp = e(f"IFCLOCALPLACEMENT({lp_bld},{self.axis})")
            self.storeys.append(e(f"IFCBUILDINGSTOREY('{guid()}',$,{_s(name)},$,$,{lp},$,$,.ELEMENT.,{_f(z)})"))
        if self.storeys:
            e(f"IFCRELAGGREGATES('{guid()}',$,$,$,{self.building},({','.join(self.storeys)}))")
        self.contained = {}
        self.styles = {}
        self.count = 0

    def _e(self, text):
        self.n += 1
        self.lines.append(f"#{self.n}={text};")
        return f"#{self.n}"

    def _style(self, colour):
        if colour not in self.styles:
            r, g, b = (int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
            rgb = self._e(f"IFCCOLOURRGB($,{_f(r)},{_f(g)},{_f(b)})")
            shading = self._e(f"IFCSURFACESTYLESHADING({rgb},$)")
            self.styles[colour] = self._e(f"IFCSURFACESTYLE({_s(colour)},.BOTH.,({shading}))")
        return self.styles[colour]

    def add(self, shape, ifc, storey=None, name=None, colour="#cccccc"):
        """One element; `shape` is a kernel.Shape in mm, in building coordinates."""
        v, t = shape.mesh_arrays()
        if not len(t):
            return None
        e = self._e
        pts = e("IFCCARTESIANPOINTLIST3D((" + ",".join(f"({_f(x)},{_f(y)},{_f(z)})" for x, y, z in v) + "))")
        fs = e(f"IFCTRIANGULATEDFACESET({pts},$,$,(" + ",".join(f"({a + 1},{b + 1},{c + 1})" for a, b, c in t) + "),$)")
        e(f"IFCSTYLEDITEM({fs},({self._style(colour)}),$)")
        rep = e(f"IFCSHAPEREPRESENTATION({self.body},'Body','Tessellation',({fs}))")
        pds = e(f"IFCPRODUCTDEFINITIONSHAPE($,$,({rep}))")
        cls = CLASS.get(ifc, "IFCBUILDINGELEMENTPROXY")
        host = self.storeys[storey] if self.storeys and storey is not None and 0 <= storey < len(self.storeys) else self.building
        el = e(f"{cls}('{guid()}',$,{_s(name or ifc)},$,$,$,{pds},$,${EXTRA.get(cls, '')})")
        self.contained.setdefault(host, []).append(el)
        self.count += 1
        return el

    def text(self):
        for host, els in self.contained.items():
            self._e(f"IFCRELCONTAINEDINSPATIALSTRUCTURE('{guid()}',$,$,$,({','.join(els)}),{host})")
        self.contained = {}
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
        head = ["ISO-10303-21;", "HEADER;", "FILE_DESCRIPTION(('ViewDefinition [ReferenceView]'),'2;1');",
                f"FILE_NAME('model.ifc','{stamp}',(''),(''),'Map Interior Generator','Map Interior Generator','');",
                "FILE_SCHEMA(('IFC4'));", "ENDSEC;", "DATA;"]
        return "\n".join(head + self.lines + ["ENDSEC;", "END-ISO-10303-21;", ""])

    def write(self, path):
        with open(path, "w", encoding="ascii") as fh:
            fh.write(self.text())
        return path
