# Boat tracker

A full-screen map of sailing YouTube boats for Dad's coffee-table tablet.
Everything here is free: GitHub hosts the page, and the page fetches ship positions itself from
[Open Waters AIS](https://openwaters.io/ais/) (free for personal use, no account or key needed).

**Page address:** https://louspurlin.github.io/boat-tracker/

| File | What it does |
|---|---|
| `index.html` | The page itself (map, labels, card, settings). It asks Open Waters AIS for positions every 5 minutes. |
| `boats.json` | The list of boats to follow. Edit this to add a boat. |
| `maps/` | The coastline drawings for each set of waters. |
| `tools/makemaps.mjs` | Draws the coastlines into `maps/`. Only needed again if the map files are lost. |
| `.github/workflows/collect.yml` | "Build maps": runs `tools/makemaps.mjs` when started by hand from the Actions tab. No schedule. |

---

## Set up the Fire HD 10

1. On the tablet, open the Silk browser and go to **fully-kiosk.com**. In the download box, tap **Get APK file** for Fully Kiosk Browser.
2. When the tablet asks, allow Silk to install unknown apps, then install and open Fully.
3. Set the **Start URL** to `https://louspurlin.github.io/boat-tracker/`.
4. Recommended Fully settings:
   - **Device Management → Keep Screen On**: on. **Screen Orientation**: Landscape.
   - **Web Auto Reload → Auto reload on network reconnect**: on.
   - **Kiosk Mode** (optional, part of the paid licence): stops anyone leaving the app by accident.
5. Leave it plugged in on its stand.

Settings changed on the tablet (waters, theme, boats on or off, added boats, pinned ships) are saved on the tablet itself.

---

## Good to know

**Nothing to keep running.** There is no updater or key. The tablet fetches positions directly, so nothing pauses after 60 days.

**"Data is stale" note.** Shows in amber under the date if the tablet couldn't refresh positions for over an hour (for example Wi-Fi is down or Open Waters is offline). It keeps retrying every 5 minutes.

**Why most boats show "last seen".** Open Waters hears boats through volunteer and government receivers on shore. A boat mid-ocean, in the Arctic or at a remote anchorage can go days or weeks without being heard, so the map shows its last known position and the date. The Great Lakes view is the lively one.

**Adding a boat.** Either add it on the tablet (Settings → name + 9-digit MMSI), or for every screen: open `boats.json` on GitHub, click the pencil, copy one of the blocks, change `name`, `channel` and `mmsi`, and commit. You can find a boat's MMSI by searching its name on vesselfinder.com or marinetraffic.com.

**Data credit.** Positions are © their sources via Open Waters AIS (https://openwaters.io/ais/), free for non-commercial personal use. The credit line in the bottom-right corner of the map covers this.

## About the boats

| Boat | Channel | MMSI | Note |
|---|---|---|---|
| Delos | Sailing SV Delos | 367414630 | Not heard by Open Waters yet |
| Zatara | Sailing Zatara | 368135120 | |
| Nahoa | Sailing Nahoa | 211600910 | German flag, Lagoon 410 |
| Uma | Sailing Uma | 316039039 | |
| Parlay | Sailing Parlay Revival | 512008566 | Broadcasts as "PARLEY" |
| Lumi | Alluring Arctic Sailing | 230174360 | Finnish flag; not heard by Open Waters yet |
| Doodles | Sailing Doodles | — | Between boats; old MMSI 338398653 left off in case the raffled boat has a new owner |
| Tessie | Erik Aanderaa | — | No public AIS number found; shows last reported spot (Svalbard, Jul 2026) |
| Tula's | Tula's Endless Summer | — | No public AIS number found |
| Sam Holmes | Sam Holmes Sailing | — | No public AIS number found |

Numbers came from public ship-tracking listings (mostly Cruising Earth's YouTube-boat pages). Boats change hands and re-flag, so if a boat shows up somewhere odd, check its number on vesselfinder.com.
