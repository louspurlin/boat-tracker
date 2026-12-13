"""
Boat tracker data collector.

Runs on GitHub Actions every 30 minutes. It listens to the free aisstream.io
feed for a few minutes and saves what it hears to two small files:

  data/positions.json  - the followed boats (from boats.json), with a short track
  data/lakes.json      - every ship currently heard on the Great Lakes

The API key comes from the AISSTREAM_API_KEY secret and is never written
to any file.
"""
import asyncio
import json
import os
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

import websockets

ROOT = Path(__file__).resolve().parent.parent
BOATS_FILE = ROOT / "boats.json"
POS_FILE = ROOT / "data" / "positions.json"
LAKES_FILE = ROOT / "data" / "lakes.json"
TYPES_FILE = ROOT / "data" / "shiptypes.json"

URL = "wss://stream.aisstream.io/v0/stream"
LISTEN_SECONDS = int(os.environ.get("LISTEN_SECONDS", "360"))

WORLD = [[[-90, -180], [90, 180]]]
GREAT_LAKES = [[[41.0, -92.6], [49.6, -75.4]]]

TRACK_MAX_POINTS = 60          # per followed boat
TRACK_MAX_DAYS = 7
TRACK_MIN_MOVE_DEG = 0.01      # ~0.6 nm: skip near-duplicate points
LAKES_KEEP_HOURS = 6           # drop lake ships not heard for this long

POSITION_TYPES = ["PositionReport", "StandardClassBPositionReport", "ExtendedClassBPositionReport"]
STATIC_TYPES = ["ShipStaticData", "StaticDataReport"]

NAV_STATUS = {
    0: "Underway, motoring", 1: "At anchor", 2: "Not under command", 3: "Restricted",
    4: "Constrained by draft", 5: "Moored", 6: "Aground", 7: "Fishing",
    8: "Underway, sailing",
}


def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, separators=(",", ":"), sort_keys=True) + "\n")


def clean_heading(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if v < 0 or v >= 360 else round(v)


def clean_speed(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if v < 0 or v > 60 else round(v, 1)


def parse(msg):
    """Turn one aisstream message into a flat dict, or None."""
    kind = msg.get("MessageType")
    meta = msg.get("MetaData") or {}
    body = (msg.get("Message") or {}).get(kind) or {}
    mmsi = str(meta.get("MMSI") or body.get("UserID") or "")
    if not mmsi:
        return None
    name = (meta.get("ShipName") or "").strip() or None
    if kind in POSITION_TYPES:
        lat = body.get("Latitude", meta.get("latitude"))
        lon = body.get("Longitude", meta.get("longitude"))
        if lat is None or lon is None or abs(lat) > 90 or abs(lon) > 180:
            return None
        nav = body.get("NavigationalStatus")
        return {
            "kind": "pos", "mmsi": mmsi, "name": name,
            "lat": round(lat, 5), "lon": round(lon, 5),
            "sog": clean_speed(body.get("Sog")),
            "cog": clean_heading(body.get("Cog")),
            "hdg": clean_heading(body.get("TrueHeading")),
            "nav": nav if kind == "PositionReport" else None,
            "cls": "A" if kind == "PositionReport" else "B",
            "t": now_iso(),
        }
    if kind == "ShipStaticData":
        return {"kind": "static", "mmsi": mmsi, "name": (body.get("Name") or name or "").strip() or None,
                "type": body.get("Type")}
    if kind == "StaticDataReport":
        rb = body.get("ReportB") or {}
        ra = body.get("ReportA") or {}
        return {"kind": "static", "mmsi": mmsi,
                "name": (ra.get("Name") or name or "").strip() or None,
                "type": rb.get("ShipType") if rb.get("Valid", True) else None}
    return None


async def listen(label, boxes, mmsi_filter, handle, seconds):
    sub = {"APIKey": os.environ["AISSTREAM_API_KEY"], "BoundingBoxes": boxes,
           "FilterMessageTypes": POSITION_TYPES + STATIC_TYPES}
    if mmsi_filter:
        sub["FiltersShipMMSI"] = mmsi_filter[:50]
    deadline = time.monotonic() + seconds
    count = 0
    attempts = 0
    while time.monotonic() < deadline and attempts < 4:
        attempts += 1
        try:
            async with websockets.connect(URL, open_timeout=20, ping_interval=20, max_size=2**22) as ws:
                await ws.send(json.dumps(sub))
                while True:
                    left = deadline - time.monotonic()
                    if left <= 0:
                        break
                    try:
                        raw = await asyncio.wait_for(ws.recv(), timeout=min(left, 60))
                    except asyncio.TimeoutError:
                        continue
                    data = json.loads(raw)
                    if "error" in data:
                        print(f"[{label}] aisstream error: {data['error']}", file=sys.stderr)
                        return count
                    rec = parse(data)
                    if rec:
                        handle(rec)
                        count += 1
        except Exception as e:  # network hiccup: reconnect and keep listening
            print(f"[{label}] connection problem ({e!r}); retrying", file=sys.stderr)
            await asyncio.sleep(5)
    print(f"[{label}] {count} messages")
    return count


def main():
    if not os.environ.get("AISSTREAM_API_KEY"):
        sys.exit("AISSTREAM_API_KEY is not set (add it under Settings > Secrets > Actions).")

    config = load(BOATS_FILE, {"boats": []})
    followed = [str(b["mmsi"]) for b in config.get("boats", []) if b.get("mmsi")]
    positions = load(POS_FILE, {"boats": {}})
    lakes = load(LAKES_FILE, {"ships": {}})
    types = load(TYPES_FILE, {})

    fleet = positions.setdefault("boats", {})
    ships = lakes.setdefault("ships", {})
    heard = {"followed": 0, "lakes": 0}

    def on_followed(rec):
        if rec["mmsi"] not in followed:
            return
        if rec["kind"] == "static":
            return
        b = fleet.setdefault(rec["mmsi"], {"track": []})
        for k in ("lat", "lon", "sog", "cog", "hdg", "nav", "cls", "t"):
            b[k] = rec[k]
        if rec.get("name"):
            b["aisName"] = rec["name"]
        tr = b["track"]
        if not tr or abs(tr[-1][0] - rec["lat"]) + abs(tr[-1][1] - rec["lon"]) > TRACK_MIN_MOVE_DEG:
            tr.append([rec["lat"], rec["lon"], rec["t"]])
        heard["followed"] += 1

    def on_lakes(rec):
        m = rec["mmsi"]
        if rec["kind"] == "static":
            entry = types.setdefault(m, {})
            if rec.get("type") is not None:
                entry["type"] = rec["type"]
            if rec.get("name"):
                entry["name"] = rec["name"]
            return
        s = ships.setdefault(m, {})
        s.update({k: rec[k] for k in ("lat", "lon", "sog", "cog", "hdg", "nav", "cls", "t")})
        if rec.get("name"):
            s["name"] = rec["name"]
        heard["lakes"] += 1

    async def run():
        jobs = [listen("great-lakes", GREAT_LAKES, None, on_lakes, LISTEN_SECONDS)]
        if followed:
            jobs.append(listen("followed", WORLD, followed, on_followed, LISTEN_SECONDS))
        await asyncio.gather(*jobs)

    asyncio.run(run())

    # Tidy: trim tracks, drop lake ships not heard recently, attach types.
    cutoff = (datetime.now(timezone.utc) - timedelta(days=TRACK_MAX_DAYS)).isoformat()
    for b in fleet.values():
        b["track"] = [p for p in b.get("track", []) if p[2] >= cutoff[:19]][-TRACK_MAX_POINTS:]
    lake_cut = (datetime.now(timezone.utc) - timedelta(hours=LAKES_KEEP_HOURS)).isoformat()[:19]
    for m in list(ships):
        if ships[m].get("t", "") < lake_cut:
            del ships[m]
            continue
        info = types.get(m, {})
        if info.get("type") is not None:
            ships[m]["type"] = info["type"]
        if info.get("name") and not ships[m].get("name"):
            ships[m]["name"] = info["name"]
    # Keep the type cache from growing forever: only ships seen on the lakes recently.
    if len(types) > 3000:
        types = {m: v for m, v in types.items() if m in ships}

    stamp = now_iso()
    positions["updated"] = stamp
    positions["heard"] = heard["followed"]
    lakes["updated"] = stamp
    lakes["heard"] = heard["lakes"]
    save(POS_FILE, positions)
    save(LAKES_FILE, lakes)
    save(TYPES_FILE, types)
    print(f"Saved. Followed-boat messages: {heard['followed']}, Great Lakes messages: {heard['lakes']}, "
          f"ships on the lakes: {len(ships)}")


if __name__ == "__main__":
    main()
