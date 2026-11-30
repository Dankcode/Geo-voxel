# Generate houses anywhere: your OpenStreetMap key

[中文](GENERATE-A-PLACE.zh-CN.md) · [README](../README.md)

The bundled examples and the Baton Rouge map work without anything else. To generate the houses of **any other place**,
the generator reads that place's buildings and streets from [OpenStreetMap](https://www.openstreetmap.org) through an
*Overpass server*. The public Overpass servers are free, but they are shared by everyone, often busy, and meant for
light use only. So **Request generation** for a new place asks for **your own key** for a hosted Overpass server.

The steps below use [Overpass.ch](https://overpass.ch): its free plan needs no credit card, gives 10,000 queries a month
(a new place takes one), and the same key also covers place search. Any other Overpass server that takes a key works
too (step 2).

| What | Where |
|---|---|
| The key | your Overpass.ch account → API keys |
| Where you paste it | **Map generator → OpenStreetMap key** (browser), or `GEO_OSM_KEY` (command line) |
| What it is used for | reading the buildings and streets around the place you pick, and finding a place by name |
| Where it is kept | in your browser only (or your terminal); it is sent only to the server you chose |

## 1. Get a free key

1. Open **<https://overpass.ch/signup>**. Sign up with Google (1), or with your e-mail and a password (2), then confirm
   your e-mail address.
2. In your account, open the **API keys** page (<https://overpass.ch/dashboard/keys>) and create a key. Copy it.

![Overpass.ch: Create your account](img/guide/place-01-signup.jpg)

> **Limit the key to the viewer's address** (optional, safer). Overpass.ch can limit a key to some websites. If you
> do, add every address you open the viewer from: `https://dankcode.github.io` for the online viewer, and
> `http://localhost:5180` for `npm run app`. A key used from any other address is refused (HTTP 403).

## 2. Paste it in the Map generator

1. Open the viewer and the **Map generator** tab (1).
2. The **OpenStreetMap key** box is open at the top of the panel while no key is saved. Keep **Overpass.ch** as the
   server (2), or pick another one (see below).
3. Paste your key into **API key** (3). **Show** reveals it, so you can check that all of it was pasted.
4. Press **Save and test** (4). **Get a free key ↗** (5) opens the sign-up page.

![The OpenStreetMap key box in the Map generator](img/guide/place-02-key.jpg)

The test sends one tiny query. When it says **✓ The key works**, the box's title says **key saved ✓** (1, 2), and the
box can be closed; it stays saved in this browser.

![The key is saved and works](img/guide/place-03-saved.jpg)

**Other servers.** In **Server**:

| Choice | When |
|---|---|
| **Overpass.ch** | the default: a free plan, and its key also searches for places by name |
| **Geofabrik** | if you have a paid Geofabrik Overpass account |
| **Another server** | any Overpass server that takes a key in its address. Type its URL with `{key}` where the key goes, e.g. `https://overpass.nextgis.com/{key}/api/interpreter`. The [list of Overpass servers](https://wiki.openstreetmap.org/wiki/Overpass_API#Public_Overpass_API_instances) shows each server's address |
| **Public servers, no key** | for a quick look only. Generation works when a public server answers, but they are often busy |

## 3. Pick a place and generate

1. Type an address, a place name or `latitude, longitude` and press **Go** (1). With an Overpass.ch key, place search
   uses it too; otherwise it uses OpenStreetMap's own search.
2. The map loads that place's buildings from your server. Click the map (2) to centre the area; the houses inside turn
   red.
3. Set the radius (3): 1 to 2 blocks (one block is about 110 m).
4. Pick a style for the area (4), or one per house in the list.

![Sellwood, Portland: 77 houses within 1.5 blocks](img/guide/place-04-area.jpg)

5. Press **Request generation** (1). In the browser it asks first (the one-time download of about 40 MB is explained in
   the [README](../README.md#use-it-in-your-browser)); press **Start in this browser** (2), or **Run it on my computer
   instead**.

![Request generation, then Start in this browser](img/guide/place-05-request.jpg)

6. The progress box shows the four steps (1). The first lines of the log (2) are the place being read through your key:
   *2986 buildings, 221 streets* here. Then each house is planned, checked and modelled: about 10–30 minutes per house in
   the browser (the 4 nearest the centre), about 4 with the install (up to 12 houses). Keep the tab open; press **Show
   it here** when it is done.

![Running: the place was read through your key, now planning](img/guide/place-06-running.jpg)

The new houses appear in the **Buildings list** under the new area, and under **Map generator → Generated areas**.

![1225 Southeast Spokane Street, Portland: generated from its OpenStreetMap footprint](img/guide/place-09-result.jpg)

Your key is never written into the log, the houses' files or the address bar.

## On the command line

Put the key in the terminal once, then run the request (with `.venv` active):

```sh
export GEO_OSM_KEY=your-key                         # Windows PowerShell: $env:GEO_OSM_KEY="your-key"
cd architecture/pipeline
python run_request.py --lat 45.4652 --lon -122.6530 --blocks 1.5
```

With `GEO_OSM_KEY` set, the generator uses Overpass.ch. For another server, set `GEO_OSM_SERVER` (or pass
`--osm-server`) to its URL with `{key}` where the key goes:

```sh
export GEO_OSM_SERVER='https://overpass.geofabrik.de/{key}/api/interpreter'
```

`--osm-key` also takes the key, but then it stays in your shell history; the environment variable is safer. Without
a key the public servers are tried in turn.

When the viewer runs under `npm run app`, **Request generation** passes the key saved in the browser to the
generator on your computer. When the viewer only shows a command to copy, it adds `--osm-server` to it and tells you to
set `GEO_OSM_KEY` first.

## When it does not work

| What you see | What to do |
|---|---|
| **Add your OpenStreetMap key first** when you press Request generation | The place is outside the bundled map and no key is saved. Paste it in the box that opened (1), press **Save and test**, then Request generation again (2). |
| **✗ The server refused the key (HTTP 401)** | The key is wrong or incomplete: press **Show** and compare it with the one in your account, or create a new key. |
| **✗ … (HTTP 403)** | The key is limited to other websites: add this viewer's address to it (step 1). |
| **The key works, but you have reached the server's rate limit** | The free plan allows 30 queries a minute: wait a minute. |
| **✗ No answer from the server** | You are offline, the server is down, or a custom URL is wrong. Check the URL, then try again. |
| `OpenStreetMap server refused the key` in a terminal | The same, for `GEO_OSM_KEY`: check it with `echo $GEO_OSM_KEY`. |
| `… needs your API key: set GEO_OSM_KEY` | `GEO_OSM_SERVER` has `{key}` in it, but no key is set in this terminal. |
| The map stays empty at a new place | The server did not answer, or the place has no buildings mapped in OpenStreetMap. The message under the map says which. |

![Request generation without a key: the box opens and asks for it](img/guide/place-07-needed.jpg)

![A refused key: the box says key refused](img/guide/place-08-refused.jpg)

## About the data

The buildings, streets and addresses come from OpenStreetMap, © OpenStreetMap contributors, under the
[Open Database Licence](https://www.openstreetmap.org/copyright). Keep that credit when you publish houses generated
from it. The place shown in this guide is Sellwood in Portland, Oregon.
