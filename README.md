# Map Interior Generator

**English** · [简体中文](README.zh-CN.md)

**Real map data → buildings you can walk into.** Pick a place on the map and the generator plans the houses in it
from their OpenStreetMap outlines: rooms, floor plans, doors, windows, stairs, roof and furniture, all checked against
building-code rules. You get a 3D model (IFC4), blueprints and a JSON file per building for game engines.

*Formerly Geo-voxel. Floor plans follow Merrell, Schkufza & Koltun, Computer-Generated Residential Building Layouts
(SIGGRAPH Asia 2010). No AI model is involved: the same input always gives the same building.*

![The viewer: a generated two-storey house, its rooms and its design checks](docs/img/guide/tour-01-overview.jpg)

## Contents

- [Use it in your browser](#use-it-in-your-browser) — nothing to install, generation included
- [Install](#install) — faster generation on your own computer
- [How to use it](#how-to-use-it) — a tour in screenshots
- [Generate any place](docs/GENERATE-A-PLACE.md) — your free OpenStreetMap key, step by step
- [Change the house data](#change-the-house-data) — your own styles and room sizes
- [Export](#export) · [Command line](#command-line) · [Learn more](#learn-more)

## Use it in your browser

Open **<https://dankcode.github.io/Geo-voxel/houses/>** in Chrome, Edge, Firefox or Safari on a computer (phones work
for viewing). Everything works there, including **Request generation**, **Regenerate** and **Edit house data**: the
generator runs inside the page, on your own computer.

The first time you generate something, the page asks (1), then downloads about **40 MB** once: Python for the web
([Pyodide](https://pyodide.org)) with numpy, scipy and shapely, and the generator. Press **Start in this browser** (2),
or **Run it on my computer instead** (3) for the [install](#install). Keep the tab open while it runs.

![Generate it in this browser? The first run says how much it downloads](docs/img/guide/browser-01-ask.jpg)

| Request | In the browser | With the [install](#install) |
|---|---|---|
| Restyle a house, or apply **Edit house data** | about 2 minutes | about 1 minute |
| Regenerate a house (plan its rooms again) | about 10 minutes per layout, up to 3 layouts | about 4 minutes per layout |
| A new area | the 4 nearest houses, one after another | up to 12 houses |

Buildings made in the browser are saved **in that browser** and listed with the others (1). The **Save / export** bar
downloads their files, including the **IFC model** (2). **Map generator → Made in this browser → Remove them from this
browser** deletes them.

![A house made in the browser, with its IFC download](docs/img/guide/browser-03-done.jpg)

**A place outside the bundled map** needs your own OpenStreetMap key, free at Overpass.ch:
**[docs/GENERATE-A-PLACE.md](docs/GENERATE-A-PLACE.md)** ([中文](docs/GENERATE-A-PLACE.zh-CN.md)) shows every step. The map
query for that place is the only thing the page sends out.

## Install

Optional: the browser does everything. Install it to generate about twice as fast, to plan areas of up to 12 houses,
or to change the code. You need **Python 3.10+** and **Node.js 20+**; everything else comes from pip and npm. Nothing
is compiled.

```sh
git clone https://github.com/Dankcode/Geo-voxel && cd Geo-voxel

python3 -m venv .venv && source .venv/bin/activate      # Windows: use WSL
pip install -r architecture/requirements.txt

npm install
npm run app                                             # opens http://localhost:5180/houses/
```

`npm run app` finds the Python in `.venv/` by itself (or set `GEO_VOXEL_PYTHON=/path/to/python`). Keep its terminal
open: the viewer's **Request generation**, **Regenerate** and **Edit house data** buttons run the generator through it.

FreeCAD and Blender are not needed. The models are built with [manifold3d](https://github.com/elalish/manifold) and
written as IFC4 files that FreeCAD, Blender (Bonsai) and any BIM tool open.

## How to use it

The numbers in the screenshot above:

| # | Control | What it does |
|---|---|---|
| 1 | **☰ Buildings list** | every generated building, grouped by area |
| 2 | **Buildings / Map generator** | switch between the 3D viewer and the map where you request new areas |
| 3 | **Exterior / Level 1 / Level 2** | cut the building open at a floor |
| 4 | **Furniture / Shell only** | show or hide the furniture |
| 5 | **Regenerate…** | plan this house again: storeys, rooms per floor, garage, style |
| 6 | **Edit house data** | change the styles and room sizes the generator uses ([below](#change-the-house-data)) |
| 7 | **3D model / Blueprint** | the model, or every floor plan as a drawing |
| 8 | the side panel | what the map said about the building, its design checks, and every room with its size |
| 9 | **Save / export** | download the building's files ([Export](#export)) |

Drag to orbit, right-drag to pan, scroll to zoom.

### 1. Pick a building and look inside

Press **☰ Buildings list** and click a building: three example houses in five or six styles each, two generated
streets in Baton Rouge, and Chinese high-rise blocks. **Level 1 / Level 2** (1) cut the house open at that floor;
**Shell only** hides the furniture; **Blueprint** draws every floor plan (point at a room for its name and size).

![Level 1 cut open, with its furniture](docs/img/guide/tour-03-level1.jpg)

### 2. Generate a new area

1. In **Map generator**, type an address, a place name or `latitude, longitude` (1) and press **Go**. Outside the bundled
   Baton Rouge map this needs your saved OpenStreetMap key ([how to get one](docs/GENERATE-A-PLACE.md)).
2. Click the map (2) to centre the area; the houses inside turn red. Set the radius (3), 1 to 2 blocks of about 110 m.
3. Pick a style for the area (4), or one per house in the list, and press **Request generation**. Press **Show it here**
   when it is done.

![Sellwood, Portland: an area of 77 houses picked on the map](docs/img/guide/place-03-area.jpg)

The map decides each house's type (ranch, bungalow, cottage, shotgun, townhouse or two-storey house) and style, and its
rooms come from its own footprint.

### 3. Regenerate a house

Select a house and press **Regenerate…**. Set the **Storeys** (1) and **Style** (2), and the bedrooms, bathrooms,
studies and WCs **on each floor** (3). **Regenerate** (4) plans the house again from its footprint; **Restyle only**
(5) keeps the rooms and changes the walls, roof, windows, porch and trim. The original stays on the list.

![The Regenerate panel](docs/img/guide/tour-06-regenerate.jpg)

![2116 Quail Oak Drive: one floor plan in six styles](docs/img/same-plan-styles.jpg)

### 4. High-rise apartments

The list also holds Chinese residential slabs of 10–34 storeys with 2, 4 or 6 flats a floor. Step through the floors
with the floor picker (1) or the **[** and **]** keys; **Regenerate…** sets the storeys, flats per floor, flat size,
bedrooms and one of five facades.

![Floor 4 of the 24-storey slab, cut open](docs/img/guide/tour-07-highrise.jpg)

## Change the house data

Every house is styled and planned from a set of numbers: wall, trim and roof colours, roof shape and pitch, storey
height, window sizes, materials, and a target area for each kind of room. **Edit house data** lets you change them
without touching code, with a live sketch, and apply the result to the selected house:

![Edit house data: a new style made from Craftsman, with its sketch](docs/img/guide/data-03-style.jpg)

Your changes are saved in one small file, `architecture/data/house-data.json`, which you can also edit by hand.
**Step-by-step guide: [docs/EDIT-HOUSE-DATA.md](docs/EDIT-HOUSE-DATA.md)** ([中文](docs/EDIT-HOUSE-DATA.zh-CN.md)).

## Export

The **Save / export** bar under the model downloads:

| Button | What you get |
|---|---|
| Game export | `building-export@1` JSON: rooms, doors (which rooms they join, which way they face), windows, stairs, furniture, garage |
| Blueprint data | every floor's rooms, walls, doors, windows and furniture outlines, in metres |
| 3D model mesh | the triangles the viewer draws |

The IFC4 model of each building is written on your computer when you generate it:
`architecture/areas/<area>/deliver/bim/<key>.ifc` (houses) and `architecture/highrise/buildings/<id>/<id>.ifc`
(high-rises). Open it in FreeCAD (BIM workbench), Blender (Bonsai add-on) or any BIM tool, or turn it into glTF with
`IfcConvert house.ifc house.glb`. [docs/INTEGRATE.md](docs/INTEGRATE.md) shows how to use the files in a game engine.

## Command line

The viewer's buttons run these; you can too (with `.venv` active):

```sh
export GEO_OSM_KEY=your-key                                               # a place outside the bundled map: docs/GENERATE-A-PLACE.md
cd architecture/pipeline
python run_request.py --lat 30.4380 --lon -91.1700 --blocks 1.5          # the houses around a point
python run_request.py --restyle examples quailoak-s1 prairie              # same plan, another style
python run_request.py --regenerate examples stanford-s3 --rooms '{"1": {"bedroom": 4}}'   # new plan, new counts
python run_request.py --highrise hr24-140 --dwellings 4 --style art_deco  # a high-rise
python housedata.py --check                                               # what your house data changes
```

AI agents (Claude Code, Codex, Cursor…) can run the same commands for you, e.g. *"Generate the houses within 1.5
blocks of 30.438, −91.170 and restyle the first one as prairie."*

## Repository layout

| Path | What it is |
|---|---|
| `architecture/pipeline/` | the house generator (Python): planning, checks, 3D model (`kernel.py`), IFC (`ifcwrite.py`), exports |
| `architecture/highrise/` | the Chinese high-rise generator |
| `architecture/data/` | bundled map data, and your `house-data.json` |
| `architecture/areas/` | generated areas: plans, IFC models, blueprints, exports |
| `architecture/viewer/` | the viewer's source; `architecture/build_viewer.py` builds it into `app/public/houses/` |
| `app/` | `npm run app`: serves the viewer and runs the generator for its buttons (`run-bridge.js`) |
| `architecture/build_browser.py` | packs the generator for the browser (`app/public/houses/gen/`); `architecture/pipeline/browser.py` runs it there |
| `docs/` | findings, integration notes, this guide's screenshots |

The voxel map builder that used to live here (Place Builder, `engine/`, `src/`) moved out on 2026-11-27; voxel-tactics
converts this generator's exports. Commit `a36cd10` is the last version with it.

## Learn more

| Topic | Read |
|---|---|
| Generating houses anywhere (your OpenStreetMap key) | [docs/GENERATE-A-PLACE.md](docs/GENERATE-A-PLACE.md) |
| Changing styles and room sizes | [docs/EDIT-HOUSE-DATA.md](docs/EDIT-HOUSE-DATA.md) |
| How the houses are planned (cost function, checks, styles) | [architecture/README.md](architecture/README.md) |
| High-rise apartments and the Chinese codes they follow | [architecture/highrise/README.md](architecture/highrise/README.md) |
| What is new compared with the paper | [docs/FINDINGS.md](docs/FINDINGS.md) |
| Using the outputs in games, BIM and your own project | [docs/INTEGRATE.md](docs/INTEGRATE.md) |

Generated interiors are plausible and code-checked, not surveys of the real buildings. Say so wherever you show them.

## Troubleshooting

| Problem | Fix |
|---|---|
| The buttons show a command instead of running | This copy of the viewer has no browser generator (`gen/` was not built: `npm run app:build`). Run the command in the repository folder, or start `npm run app`. |
| The first browser run stops at step 1 or 2 | The download was blocked or cut off (a firewall, or no connection to the site). Reload and try again; on a slow connection the 40 MB can take a few minutes. |
| **Add your OpenStreetMap key first**, or the key is refused | Get a free key and save it under **Map generator → OpenStreetMap key**: [docs/GENERATE-A-PLACE.md](docs/GENERATE-A-PLACE.md#when-it-does-not-work). |
| A browser run is slow | Expected for planning (about 10 minutes per layout). Keep the tab in front: some browsers slow background tabs. For speed, use the install. |
| `Missing requirements … the Python package … is missing` | `npm run app` found the wrong Python: activate `.venv` first or set `GEO_VOXEL_PYTHON`. |
| A request runs for a long time | Planning and checking take a few minutes per house; the progress box shows the log. Only one request runs at a time. |
| My style change does not show | Changes apply to houses you generate, restyle or regenerate after saving; press **Save and restyle this house**. |

## Data and licence

Code: MIT ([LICENSE](LICENSE)). Map data © OpenStreetMap contributors (ODbL); see [DATA.md](DATA.md). Pyodide
(MPL-2.0) and manifold3d (Apache-2.0) are downloaded separately.
