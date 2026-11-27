"""Your house data (2026-11-27): the one file you edit to change how houses are styled and planned.

    architecture/data/house-data.json        (or the file named by $HOUSE_DATA)

It holds only what you changed; everything else keeps the built-in values of styles.py and programs.py:

    {
      "styles": {
        "my_craftsman": {"based_on": "craftsman", "name": "My craftsman", "walls": "#6f8a9a", "pitch": 30},
        "cape_cod":     {"shutters": "#7a2e2e"}
      },
      "rooms": {"bedroom": 14, "living": 24}
    }

styles  – a key that is a built-in style changes that style; a new key makes a new style from `based_on`.
          The fields you can set are FIELDS below (colours, roof shape and pitch, storey height, windows, materials).
rooms   – target areas in m² for each room kind (programs.BASE). They are targets, not exact sizes: the planner scales
          all the rooms of a floor together to fill the footprint, so a bigger bedroom takes space from the others.

The viewer's **Edit house data** panel writes this file for you (npm run app), or downloads it to put here yourself.
Every value is checked and clamped to its range when it is read, so a typo cannot break a build.
Changes apply to the next house you generate, restyle or regenerate; houses already built keep their old look.

    python housedata.py --dump [file|-]     the editor's data: fields, every style's current values, room sizes
    python housedata.py --save [file|-]     check a house-data JSON (stdin with -) and write it to the data file
    python housedata.py --check             print what the data file changes
"""
import copy
import json
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.environ.get("HOUSE_DATA") or os.path.join(_HERE, "..", "data", "house-data.json")

ROOFS = {   # shown name: (roof grammar, roof programme for the straight skeleton)
    "side_gable": ("side_gable", "side_gable"), "front_gable": ("front_gable", "front_gable"),
    "cross_gable": ("cross_gable", "cross_gable"), "hip": ("hip", "hip"), "low_gable": ("low_gable", "low_gable"),
    "saltbox": ("saltbox", "saltbox"), "shed": ("shed", "shed"), "mansard": ("mansard", "mansard"),
    "gambrel": ("gambrel", "gambrel"), "a_frame": ("a_frame", "a_frame"), "flat": ("flat", "flat"),
}
# field: (group, label, kind, low/options, high, step, unit)
FIELDS = {
    "walls":    ("Colours", "Walls", "colour", None, None, None, ""),
    "trim":     ("Colours", "Trim", "colour", None, None, None, ""),
    "roofc":    ("Colours", "Roof", "colour", None, None, None, ""),
    "shutters": ("Colours", "Shutters (blank: none)", "colour?", None, None, None, ""),
    "roof":     ("Shape", "Roof shape", "enum", list(ROOFS), None, None, ""),
    "pitch":    ("Shape", "Roof pitch", "number", 0, 72, 1, "°"),
    "eave":     ("Shape", "Eave overhang", "number", 0, 1.5, 0.05, "m"),
    "storey":   ("Shape", "Storey height", "number", 2.6, 4.5, 0.1, "m"),
    "raise_":   ("Shape", "Floor above ground", "number", 0, 1.5, 0.05, "m"),
    "window.kind":    ("Windows", "Window type", "enum", ["sash", "casement", "french", "arched", "lancet", "ribbon", "industrial"], None, None, ""),
    "window.w":       ("Windows", "Window width", "number", 0.5, 3.2, 0.05, "m"),
    "window.h":       ("Windows", "Window height", "number", 0.8, 3.0, 0.05, "m"),
    "window.sill":    ("Windows", "Sill height", "number", 0.3, 1.2, 0.05, "m"),
    "window.spacing": ("Windows", "Window spacing", "number", 1.6, 4.0, 0.1, "m"),
    "cladding": ("Materials", "Wall cladding", "enum", ["clapboard", "brick", "shingle", "stucco", "stone", "render", "board_batten", "concrete", "metal"], None, None, ""),
    "roofmat":  ("Materials", "Roof material", "enum", ["shingle", "metal", "slate", "tile", "membrane"], None, None, ""),
    "porch.posts": ("Materials", "Porch posts", "enum", ["square", "round", "turned", "tapered", "column", "steel"], None, None, ""),
    "porch.rail":  ("Materials", "Porch railing", "bool", None, None, None, ""),
}
ROOMS = {   # room kind: (label, low, high) in m²
    "living": ("Living room", 8, 60), "dining": ("Dining room", 6, 40), "kitchen": ("Kitchen", 5, 40),
    "master": ("Main bedroom", 9, 40), "bedroom": ("Bedroom", 7, 30), "bathroom": ("Bathroom", 3, 15),
    "wc": ("WC", 1.5, 6), "study": ("Study", 5, 25), "utility": ("Utility / laundry", 2.5, 12),
    "foyer": ("Entry foyer", 3, 20), "storage": ("Storage", 3, 30), "garage": ("Garage", 18, 60),
}
KEY = re.compile(r"^[a-z][a-z_]{1,30}$")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def _get(d, f):
    a, _, b = f.partition(".")
    return d.get(a, {}).get(b) if b else d.get(a)


def _set(d, f, v):
    a, _, b = f.partition(".")
    if b:
        d[a] = dict(d.get(a) or {}); d[a][b] = v
    else:
        d[a] = v


def _clean_value(f, v):
    _g, _l, kind, lo, hi, step, _u = FIELDS[f]
    if kind == "colour":
        return v.lower() if isinstance(v, str) and HEX.match(v) else None
    if kind == "colour?":
        if v in (None, "", "none"): return "none"
        return v.lower() if isinstance(v, str) and HEX.match(v) else None
    if kind == "enum":
        return v if v in lo else None
    if kind == "bool":
        return bool(v) if isinstance(v, (bool, int)) else None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    if x != x: return None
    return round(min(hi, max(lo, x)), 3)


def clean(data, known_styles=None):
    """A house-data dict with only valid keys and values (clamped); notes lists what was dropped or clamped."""
    out, notes = {"styles": {}, "rooms": {}}, []
    if not isinstance(data, dict):
        return out, ["not a JSON object"]
    for k, s in (data.get("styles") or {}).items():
        if not (isinstance(k, str) and KEY.match(k)) or not isinstance(s, dict):
            notes.append(f"style {k!r}: the key must be lower-case letters and _, 2–31 long"); continue
        e = {}
        if "based_on" in s:
            if known_styles is None or s["based_on"] in known_styles: e["based_on"] = s["based_on"]
            else: notes.append(f"style {k}: unknown based_on {s['based_on']!r}")
        if isinstance(s.get("name"), str) and s["name"].strip():
            e["name"] = s["name"].strip()[:40]
        for f in FIELDS:
            a, _, b = f.partition(".")
            if f in s: v = s[f]
            elif b and isinstance(s.get(a), dict) and b in s[a]: v = s[a][b]
            else: continue
            cv = _clean_value(f, v)
            if cv is None: notes.append(f"style {k}: {f} = {v!r} is not valid"); continue
            if FIELDS[f][2] == "number" and abs(cv - float(v)) > 1e-9: notes.append(f"style {k}: {f} clamped to {cv}")
            e[f] = cv
        if known_styles is not None and k not in known_styles and "based_on" not in e:
            notes.append(f"style {k}: a new style needs based_on"); continue
        out["styles"][k] = e
    for k, v in (data.get("rooms") or {}).items():
        if k not in ROOMS: notes.append(f"room {k!r}: not a house room kind"); continue
        try: x = float(v)
        except (TypeError, ValueError): notes.append(f"room {k}: {v!r} is not a number"); continue
        lo, hi = ROOMS[k][1], ROOMS[k][2]
        cx = round(min(hi, max(lo, x)), 1)
        if cx != x: notes.append(f"room {k}: clamped to {cx} m²")
        out["rooms"][k] = cx
    return out, notes


def load(path=None):
    p = path or PATH
    if not os.path.exists(p):
        return {"styles": {}, "rooms": {}}
    try:
        with open(p, encoding="utf-8") as fh:
            raw = json.load(fh)
    except Exception as e:
        print(f"[house data] {p} is not valid JSON ({e}); using the built-in values", file=sys.stderr)
        return {"styles": {}, "rooms": {}}
    import styles as _S
    data, notes = clean(raw, known_styles=set(_S.BUILTIN))
    for n in notes:
        print(f"[house data] {n}", file=sys.stderr)
    return data


def apply_styles(STYLES):
    """Called by styles.py: your style changes on top of the built-in grammars."""
    data = load()
    for k, e in data["styles"].items():
        base = copy.deepcopy(STYLES.get(k) or STYLES[e["based_on"]])
        for f, v in e.items():
            if f in ("based_on", "name"): continue
            if f == "roof":
                base["roof"], base["roof_program"] = ROOFS[v]
            elif f == "shutters":
                base["shutters"] = None if v == "none" else v
            else:
                _set(base, f, v)
        if "name" in e: base["name"] = e["name"]
        base["custom"] = True
        STYLES[k] = base


def apply_rooms(BASE):
    """Called by programs.py: your room sizes (m²) instead of the built-in targets."""
    for k, v in load()["rooms"].items():
        BASE[k] = v


def save(raw, path=None):
    import styles as _S
    data, notes = clean(raw, known_styles=set(_S.BUILTIN))
    data = {"styles": data["styles"], "rooms": data["rooms"]}
    p = path or PATH
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False); fh.write("\n")
    return data, notes


def dump():
    """Everything the viewer's editor needs: the fields, each style's current values, the room sizes."""
    import styles as S
    import programs as PR
    styles = {}
    for k in sorted(S.STYLES):
        st = S.style_for({"style": k, "archetype": "two_storey_house", "storeys": 2})
        v = {f: _get(st, f) for f in FIELDS}
        v["roof"] = next((n for n, pair in ROOFS.items() if pair == (st["roof"], st["roof_program"])),
                         next((n for n, pair in ROOFS.items() if pair[1] == st["roof_program"]), "hip"))
        v["shutters"] = v["shutters"] or "none"
        styles[k] = dict(values=v, builtin=k in S.BUILTIN, name=S.STYLES[k].get("name"),
                         defaults={f: _get(S.BUILTIN[k], f) for f in FIELDS} if k in S.BUILTIN else None)
    rooms = {k: dict(label=ROOMS[k][0], min=ROOMS[k][1], max=ROOMS[k][2], value=PR.BASE.get(k), default=PR.BUILTIN_BASE.get(k))
             for k in ROOMS}
    fields = {f: dict(group=g, label=l, kind=kind, options=lo if kind == "enum" else None, min=lo if kind == "number" else None,
                      max=hi, step=step, unit=u) for f, (g, l, kind, lo, hi, step, u) in FIELDS.items()}
    return dict(file=os.path.relpath(os.path.abspath(PATH), os.path.join(_HERE, "..", "..")), data=load(), fields=fields,
                styles=styles, rooms=rooms)


if __name__ == "__main__":
    sys.path.insert(0, _HERE)
    a = sys.argv[1:]
    if a[:1] == ["--dump"]:
        out = json.dumps(dump(), ensure_ascii=False)
        if len(a) > 1 and a[1] != "-":
            open(a[1], "w", encoding="utf-8").write(out)
        else:
            print(out)
    elif a[:1] == ["--save"]:
        src = sys.stdin.read() if len(a) < 2 or a[1] == "-" else open(a[1], encoding="utf-8").read()
        data, notes = save(json.loads(src))
        print(json.dumps({"ok": True, "saved": PATH, "data": data, "notes": notes}, ensure_ascii=False))
    elif a[:1] == ["--check"]:
        d = load()
        print(json.dumps(d, indent=1, ensure_ascii=False))
    else:
        print(__doc__)
