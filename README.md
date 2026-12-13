# Boat tracker — setup guide

A full-screen map of sailing YouTube boats for Dad's coffee-table tablet.
Everything here is free: GitHub hosts the page and runs the updater, and aisstream.io supplies the AIS data.

**What's in this folder**

| File | What it does |
|---|---|
| `index.html` | The page itself (map, labels, card, settings). |
| `boats.json` | The list of boats to follow. Edit this to add a boat. |
| `maps/` | The coastline drawings for each set of waters (built automatically by the first updater run). |
| `data/` | Positions saved by the updater. Starts empty. |
| `collector/collect.py` | The updater. GitHub runs it every 30 minutes. |
| `tools/makemaps.mjs` | Draws the coastlines into `maps/`. The updater runs it once, when `maps/` is missing. |
| `.github/workflows/collect.yml` | The updater's schedule. |

---

## 1–3. Repository, files and schedule

Done for you on Dec 13, 2026: the public repository `louspurlin/boat-tracker` holds all the files above, including the updater's schedule.

## 4. Add your aisstream.io key as a secret

1. At aisstream.io, sign in and open **API Keys → Create New API Key**. Copy the key.
2. In the repository: **Settings → Secrets and variables → Actions → New repository secret**.
3. Name: `AISSTREAM_API_KEY`. Secret: paste the key. Click **Add secret**.

The key stays inside GitHub. It is never written into the page or the data files.

## 5. Run the updater once

1. Open the **Actions** tab. If GitHub asks, click **I understand my workflows, go ahead and enable them**.
2. Click **Collect boat positions** on the left, then **Run workflow → Run workflow**.
3. It takes about 8 minutes and should end with a green tick. The first run also draws the coastlines into `maps/`. Open `data/positions.json` and `data/lakes.json`: they now hold data.
   - A red ✗ usually means the secret's name is misspelled. Click the failed run to read the message.

After this it runs on its own about every 30 minutes. GitHub sometimes runs scheduled jobs late or skips one at busy times; the page allows for that.

## 6. Turn on the web page

1. **Settings → Pages**. Under **Build and deployment**, set Source to **Deploy from a branch**, Branch to **main** and folder **/ (root)**, then **Save**.
2. After a minute or two the address appears at the top of that page:
   `https://louspurlin.github.io/boat-tracker/`
3. Open it in any browser to test. Tap the sliders icon (top right) for settings.

## 7. Set up the Fire HD 10

1. On the tablet, open the Silk browser and go to **fully-kiosk.com**. In the download box, tap **Get APK file** for Fully Kiosk Browser.
2. When the tablet asks, allow Silk to install unknown apps, then install and open Fully.
3. Set the **Start URL** to your page address from step 6.
4. Recommended Fully settings:
   - **Device Management → Keep Screen On**: on. **Screen Orientation**: Landscape.
   - **Web Auto Reload → Auto reload on network reconnect**: on.
   - **Kiosk Mode** (optional, part of the paid licence): stops anyone leaving the app by accident.
5. Leave it plugged in on its stand.

Settings changed on the tablet (waters, theme, boats on or off) are saved on the tablet itself.

---

## Keeping it running

**The 60-day rule.** GitHub pauses scheduled jobs in public repositories after 60 days with no activity. When that happens, the map shows *"Data is stale"* in amber under the date. To restart: **Actions → Collect boat positions → Enable workflow**, then **Run workflow**. Setting a calendar reminder every 7 weeks to open the Actions tab and click **Run workflow** keeps it from pausing.

**Adding a boat.** Open `boats.json` on GitHub, click the pencil, copy one of the blocks, change `name`, `channel` and `mmsi` (the boat's 9-digit AIS number, findable by searching the boat name on marinetraffic.com or vesselfinder.com) and commit. Up to 50 boats.

**Why a boat shows "last seen".** aisstream.io hears boats through volunteer receivers on shore. A boat mid-ocean, in the Arctic or at a remote anchorage may go days or weeks without being heard. The map keeps its last known position and shows the date.

## About the boats

| Boat | Channel | MMSI | Note |
|---|---|---|---|
| Delos | Sailing SV Delos | 367414630 | |
| Zatara | Sailing Zatara | 368135120 | |
| Nahoa | Sailing Nahoa | 211600910 | German flag, Lagoon 410 |
| Uma | Sailing Uma | 316039039 | |
| Parlay | Sailing Parlay Revival | 512008566 | |
| Lumi | Alluring Arctic Sailing | 230174360 | Finnish flag |
| Doodles | Sailing Doodles | — | Between boats; old MMSI 338398653 left off in case the raffled boat has a new owner |
| Tessie | Erik Aanderaa | — | No public AIS number found; shows last reported spot (Svalbard, Jul 2026) |
| Tula's | Tula's Endless Summer | — | No public AIS number found |
| Sam Holmes | Sam Holmes Sailing | — | No public AIS number found |

Numbers came from public ship-tracking listings (mostly Cruising Earth's YouTube-boat pages). Boats change hands and re-flag, so if a boat shows up somewhere odd, check its number on vesselfinder.com.
