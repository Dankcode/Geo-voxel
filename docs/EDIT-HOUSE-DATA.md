# Change the house data: your own styles and room sizes

**English** · [简体中文](EDIT-HOUSE-DATA.zh-CN.md)

The generator styles and plans every house from a set of numbers: colours, roof shape and pitch, storey height,
windows, materials, and a target area for each kind of room. This guide shows how to change them in the viewer, save
them, and apply them to a house, step by step.

It works in the published viewer (<https://dankcode.github.io/Geo-voxel/houses/>), with nothing to install: the
generator runs in the page, and the first run downloads it once (about 40 MB, [README → Use it in your browser](../README.md#use-it-in-your-browser)).
It works the same with the viewer on your computer (`npm run app`), only faster. [Where your changes are kept](#where-your-changes-are-kept)
explains the difference.

## The short version

1. Select a house, press **Edit house data**.
2. **Style** tab: pick a style to start from, give your new style a name, change colours, roof and windows.
3. **Room sizes** tab: change the target area of any room kind.
4. Press **Save and restyle this house** (style only) or **Save and regenerate this house** (rooms too).
5. Wait a few minutes; press **Show it here**.

## Step 1 — Open the editor

Pick a house from **☰ Buildings list**, then press **Edit house data** (1) in the toolbar. The button only shows for
houses; high-rises have their own facade choices under **Regenerate…**.

![The Edit house data button](img/guide/data-01-button.jpg)

The panel opens over the model:

![The Edit house data panel](img/guide/data-02-panel.jpg)

| # | What it is |
|---|---|
| 1 | **Start from the style** — the style you begin with. It starts as the selected house's style. Styles you made yourself are at the top, marked *(yours)*. |
| 2 | **Save as a new style called …** (the default) makes a style of your own, so the built-in one stays as it was. **Change … itself** edits that style directly: every house you rebuild in it changes. |
| 3 | **The sketch** — the front of a two-storey house drawn from your numbers. It changes as you type, before anything is saved. |
| 4 | **Style** and **Room sizes** — the two tabs. |

## Step 2 — Change the style

Scroll down the **Style** tab. The fields are grouped as Colours, Shape, Windows and Materials.

![Changing the colours, roof and windows](img/guide/data-03-style.jpg)

1. The sketch follows every change: here blue walls, a red hip roof at 40° and wider windows.
2. A field you changed turns **bold with a dot**.
3. **↺** puts that one field back to the built-in value (the tooltip shows it).
4. The summary at the bottom lists everything you changed so far.

What each field does:

| Group | Field | Range | Notes |
|---|---|---|---|
| Colours | Walls, Trim, Roof | any colour | Trim covers window frames, porch posts, cornices. |
| Colours | Shutters | a colour or *none* | Tick **none** for no shutters. |
| Shape | Roof shape | side gable, front gable, cross gable, hip, low gable, saltbox, shed, mansard, gambrel, A-frame, flat | The roof is built from the footprint with a straight skeleton, so wings get their own roofs. |
| Shape | Roof pitch | 0–72° | Steeper roofs are taller. Under about 18° (4:12) is low for shingles; the side panel names each roof's slope class. |
| Shape | Eave overhang | 0–1.5 m | |
| Shape | Storey height | 2.6–4.5 m | Floor to floor. Changes the stair too (more risers). |
| Shape | Floor above ground | 0–1.5 m | Raised houses stand on piers and get entry steps. |
| Windows | Window type | sash, casement, French, arched, lancet, ribbon, industrial | |
| Windows | Width, Height, Sill height, Spacing | metres | Windows that do not fit a wall are left out. The checks need a window in every habitable room and an escape-size window in every bedroom (IRC R310), so keep sills low and windows big enough. |
| Materials | Wall cladding, Roof material, Porch posts, Porch railing | lists | |

## Step 3 — Change the room sizes (optional)

Open the **Room sizes** tab (1). Each row is a kind of room with its built-in target area and yours.

![Room sizes](img/guide/data-04-rooms.jpg)

Type a new area (2); the row turns bold and the summary (3) lists it.

**These are targets, not exact sizes.** The planner scales all the rooms of a floor together until they fill the
house's footprint, so a bigger bedroom takes space from the other rooms; the house never grows past its map outline.
Room *counts* (how many bedrooms on each floor) are set in **Regenerate…**, not here.

Room sizes only matter when a house is planned again: use **Save and regenerate this house** (or Regenerate, or
generate a new area). A restyle keeps the old rooms.

## Step 4 — Save and apply

![Save and apply](img/guide/data-05-save.jpg)

| # | Button | What happens |
|---|---|---|
| 1 | **Save only** | Writes your file. Nothing is rebuilt; the next house you generate, restyle or regenerate uses it. |
| 2 | **Save and restyle this house** | Saves, then builds the selected house again in your style **with the same rooms**. The quick way to see a style change. |
| 3 | **Save and regenerate this house** | Saves, then **plans the house again** from its footprint with your room sizes, in your style. |
| 4 | **Reset all** | Press twice: empties your file, so every house uses the built-in values again. |

A progress box shows the run (1): about 2 minutes for a restyle in the browser (1 minute with `npm run app`), about
10 minutes per layout for a regenerate. In the browser, the very first run asks before it downloads the generator.
You can keep looking around in the meantime; keep the tab open. Only one request runs at a time.

![The request running](img/guide/data-06-running.jpg)

When it says **Done**, press **Show it here**. The new house is added to the list next to the original (the original
is never overwritten), with its own design checks:

![Before and after: the built-in Craftsman and "My craftsman"](img/guide/data-07-before-after.jpg)

If a check fails (for example a bedroom whose window is too small or too high to escape through), the side panel
says which one; change the value and apply again.

## Where your changes are kept

| Viewer | Your changes | Applying them |
|---|---|---|
| In the browser (GitHub Pages) | this browser's storage; **Download them as house-data.json** at the bottom of the panel keeps a copy | runs in the page; the new house is saved in this browser ([README](../README.md#use-it-in-your-browser)) |
| `npm run app` on your computer | `architecture/data/house-data.json` in your copy of the repository | runs on your computer; the new house is added to `architecture/areas/` |

To move your changes from the browser to the repository, download them and save the file as
`architecture/data/house-data.json`.

## Your file

The file only holds what you changed:

```json
{
 "styles": {
  "my_craftsman": {
   "based_on": "craftsman",
   "name": "My craftsman",
   "walls": "#5d7f94",
   "trim": "#f3ead8",
   "roofc": "#7a3b2b",
   "roof": "hip",
   "pitch": 40,
   "window.w": 1.3
  },
  "cape_cod": { "shutters": "#7a2e2e" }
 },
 "rooms": { "bedroom": 15, "living": 24 }
}
```

- A key under `styles` that is a **built-in style** (`cape_cod` above) changes that style.
- A **new key** (`my_craftsman`) is a new style; it needs `based_on` (the built-in style it starts from) and may have a
  `name` (shown in the lists). Keys are lower-case letters and `_`.
- `rooms` sets target areas in m² for: `living`, `dining`, `kitchen`, `master`, `bedroom`, `bathroom`, `wc`, `study`,
  `utility`, `foyer`, `storage`, `garage`.
- Field names: `walls`, `trim`, `roofc`, `shutters` (`"none"` for none), `roof`, `pitch`, `eave`, `storey`, `raise_`,
  `window.kind`, `window.w`, `window.h`, `window.sill`, `window.spacing`, `cladding`, `roofmat`, `porch.posts`,
  `porch.rail`.

You can edit the file by hand. Every value is checked when it is read: out-of-range numbers are clamped and unknown
keys are skipped, with a note in the log, so a typo cannot break a build. Check what it does with:

```sh
python architecture/pipeline/housedata.py --check
```

`architecture/data/house-data.example.json` is the example above. To share your styles, commit your file: anyone who
pulls it gets them, and the published viewer lists them after `python architecture/build_viewer.py`.

## A copy without the browser generator

A copy of the viewer built without `gen/` (for example `python architecture/build_viewer.py` alone, served as plain
files) cannot generate. Its editor offers **Download house-data.json** (1) and the command to run (2) instead:

![The editor in a copy without the browser generator](img/guide/data-08-static.jpg)

1. Download the file and put it at `architecture/data/house-data.json` in your copy of the repository.
2. Run the command shown (with your `.venv` active), for example:

   ```sh
   python architecture/pipeline/run_request.py --restyle examples quailoak-s1 my_craftsman
   ```

3. Start `npm run app` (or run `python architecture/build_viewer.py` and reload) to see the result.

## Questions

**Do my changes alter houses that are already built?** No. A house keeps the look it was built with until you
restyle or regenerate it.

**I changed a built-in style; how do I get it back?** Press **↺** on each field, or delete that style's entry from
the file, or **Reset all**.

**Can I make high-rise facades this way?** Not yet: high-rises have five facades under **Regenerate…**, set in
`architecture/highrise/highrise/facade.py`.

**Where are the built-in values?** `architecture/pipeline/styles.py` (styles) and `architecture/pipeline/programs.py`
(`BASE`, the room areas). Your file is applied on top of them by `architecture/pipeline/housedata.py`.
