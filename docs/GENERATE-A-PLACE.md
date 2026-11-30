# Generate houses anywhere: your OpenStreetMap key

[中文](GENERATE-A-PLACE.zh-CN.md) · [README](../README.md)

The bundled examples and the Baton Rouge map need nothing else. For **any other place**, the generator reads its
buildings and streets from [OpenStreetMap](https://www.openstreetmap.org) through an *Overpass server*. The public
servers are shared, often busy and meant for light use, so a new place needs **your own key**. This guide uses
[Overpass.ch](https://overpass.ch): free, no credit card, 10,000 queries a month (one per place), and the same key also
searches for places by name. The key stays in your browser (or terminal) and is sent only to that server.

## 1. Get a free key

Open **<https://overpass.ch/signup>** and sign up with Google (1) or your e-mail (2). Confirm your e-mail, open
**API keys** (<https://overpass.ch/dashboard/keys>), create a key and copy it.

![Overpass.ch: Create your account](img/guide/place-01-signup.jpg)

If you limit the key to some websites, include `https://dankcode.github.io` (the online viewer) and
`http://localhost:5180` (`npm run app`).

## 2. Save it in the viewer

Open **Map generator** (1). In the **OpenStreetMap key** box at the top, keep **Overpass.ch** as the server (2), paste
the key (3) and press **Save and test** (4). **✓ The key works** (5) means you are done; the box then says
**key saved ✓** and can be closed.

![The key pasted, saved and tested](img/guide/place-02-key.jpg)

Other servers: **Geofabrik** (paid), **Another server** for any Overpass server with the key in its address (type the
URL with `{key}` where the key goes, e.g. `https://overpass.nextgis.com/{key}/api/interpreter`; see the
[list of servers](https://wiki.openstreetmap.org/wiki/Overpass_API#Public_Overpass_API_instances)), or **Public servers,
no key** for a quick look.

## 3. Pick a place and generate

Type an address, a place name or `latitude, longitude` and press **Go** (1). The map loads that place through your
key. Click it to centre the area (2), set the radius (3) and the style (4).

![Sellwood, Portland: 77 houses within 1.5 blocks](img/guide/place-03-area.jpg)

Press **Request generation** (1), then **Start in this browser** (or run it on your computer). The progress box shows
the four steps (2); the first lines of the log (3) are the place being read through your key. Planning takes about
10–30 minutes per house in the browser (the 4 nearest), about 4 with the install (up to 12). Press **Show it here**
when it is done.

![Running: the place was read through your key](img/guide/place-04-running.jpg)

![1225 Southeast Spokane Street, Portland, from its OpenStreetMap footprint](img/guide/place-05-result.jpg)

## On the command line

```sh
export GEO_OSM_KEY=your-key                         # Windows PowerShell: $env:GEO_OSM_KEY="your-key"
cd architecture/pipeline
python run_request.py --lat 45.4652 --lon -122.6530 --blocks 1.5
```

With `GEO_OSM_KEY` set the generator uses Overpass.ch; for another server set `GEO_OSM_SERVER` (or `--osm-server`) to
its URL with `{key}`. Under `npm run app` the viewer passes the saved key to your computer by itself.

## When it does not work

| What you see | What to do |
|---|---|
| **Add your OpenStreetMap key first** | The place is outside the bundled map and no key is saved: do step 2, then press Request generation again. |
| **✗ The server refused the key (HTTP 401)** | The key is wrong or incomplete: press **Show** and compare it with your account. |
| **✗ … (HTTP 403)** | The key is limited to other websites: add this viewer's address to it. |
| **… reached the server's rate limit** | The free plan allows 30 queries a minute: wait a minute. |
| **✗ No answer from the server** | Offline, the server is down, or a custom URL is wrong. |
| `OpenStreetMap server refused the key` (terminal) | Check `GEO_OSM_KEY` with `echo $GEO_OSM_KEY`. |

The buildings, streets and addresses are © OpenStreetMap contributors, under the
[Open Database Licence](https://www.openstreetmap.org/copyright); keep that credit when you publish houses made from them.
