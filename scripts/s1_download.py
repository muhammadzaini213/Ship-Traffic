"""Sentinel-1 GRD image acquisition from the Copernicus Data Space Ecosystem (CDSE).

Two steps:

1) search   — find Sentinel-1 IW GRDH scenes that intersect the AOI through the CDSE
               OData catalogue (no login), then write data/scene_table.csv.

       python scripts/s1_download.py search --start 2026-07-01 --end 2026-12-31

2) download — download the AOI crop (float32 GeoTIFF, linear sigma0, VV & VH)
               for every date in the scene table through the Sentinel Hub Process API
               on CDSE. Needs an OAuth client (see .env.example).

       python scripts/s1_download.py download            # all dates in the table
       python scripts/s1_download.py download --dates 2026-09-10 2026-09-22

Output: data/raw/S1_YYYYMMDD_VV.tif and data/raw/S1_YYYYMMDD_VH.tif
(linear sigma0 backscatter values, pixels outside coverage = NaN), on a
UTM 50S grid (EPSG:32750) with 10 m pixels.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import rasterio
import requests

ROOT = Path(__file__).resolve().parents[1]
AOI_PATH = ROOT / "aoi" / "aoi.geojson"
SCENE_TABLE = ROOT / "data" / "scene_table.csv"
RAW_DIR = ROOT / "data" / "raw"

ODATA_URL = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"
TOKEN_URL = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
PROCESS_URL = "https://sh.dataspace.copernicus.eu/api/v1/process"

PIXEL_SIZE_M = 10
SCENE_COLUMNS = [
    "mission", "product_id", "date_utc", "time_utc", "processing_level",
    "orbit_direction", "polarization", "band", "pixel_size_m", "crs",
    "cloud_pct_note",
]

EVALSCRIPT = """//VERSION=3
function setup() {
  return {
    input: [{ bands: ["VV", "VH", "dataMask"] }],
    output: { bands: 3, sampleType: "FLOAT32" }
  };
}
function evaluatePixel(s) {
  return [s.VV, s.VH, s.dataMask];
}
"""


# ---------------------------------------------------------------- utilities
def load_aoi() -> dict:
    if not AOI_PATH.exists():
        sys.exit(f"AOI not found: {AOI_PATH}. Run scripts/make_aoi.py first.")
    return json.loads(AOI_PATH.read_text())["features"][0]


def aoi_wkt(feature: dict) -> str:
    ring = feature["geometry"]["coordinates"][0]
    return "POLYGON((" + ",".join(f"{x} {y}" for x, y in ring) + "))"


def load_env() -> None:
    """Read a simple .env (KEY=VALUE) at the repo root if present."""
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


# ---------------------------------------------------------------- search
def cmd_search(args: argparse.Namespace) -> None:
    feature = load_aoi()
    flt = (
        "Collection/Name eq 'SENTINEL-1' "
        "and contains(Name,'IW_GRDH') "
        f"and OData.CSC.Intersects(area=geography'SRID=4326;{aoi_wkt(feature)}') "
        f"and ContentDate/Start gt {args.start}T00:00:00.000Z "
        f"and ContentDate/Start lt {args.end}T23:59:59.999Z"
    )
    params = {"$filter": flt, "$orderby": "ContentDate/Start asc",
              "$top": "200", "$expand": "Attributes"}
    r = requests.get(ODATA_URL, params=params, timeout=60)
    r.raise_for_status()
    products = r.json().get("value", [])

    rows, seen = [], set()
    for p in products:
        name = p["Name"]
        if name.endswith("_COG.SAFE"):  # COG-format duplicate of the same product
            continue
        start = datetime.fromisoformat(p["ContentDate"]["Start"].replace("Z", "+00:00"))
        key = start.strftime("%Y%m%d")
        if key in seen:  # if two frames cut the AOI, one row per date is enough
            continue
        seen.add(key)
        attrs = {a["Name"]: a.get("Value") for a in p.get("Attributes", [])}
        rows.append({
            "mission": name[:3],
            "product_id": name.removesuffix(".SAFE"),
            "date_utc": start.strftime("%Y-%m-%d"),
            "time_utc": start.strftime("%H:%M:%S"),
            "processing_level": "L1 GRD (IW, GRDH) -> sigma0 ellipsoid, orthorectified (Sentinel Hub)",
            "orbit_direction": attrs.get("orbitDirection", ""),
            "polarization": "VV+VH",
            "band": "VV;VH",
            "pixel_size_m": PIXEL_SIZE_M,
            "crs": "EPSG:32750",
            "cloud_pct_note": "N/A (SAR penetrates clouds)",
        })

    SCENE_TABLE.parent.mkdir(parents=True, exist_ok=True)
    with SCENE_TABLE.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SCENE_COLUMNS)
        w.writeheader()
        w.writerows(rows)

    print(f"{len(rows)} scenes written to {SCENE_TABLE.relative_to(ROOT)}")
    for row in rows:
        print(f"  {row['date_utc']} {row['time_utc']}  {row['orbit_direction']:<10} {row['product_id']}")


# ---------------------------------------------------------------- download
def get_token() -> str:
    load_env()
    cid, secret = os.environ.get("CDSE_CLIENT_ID"), os.environ.get("CDSE_CLIENT_SECRET")
    if not cid or not secret:
        sys.exit("CDSE_CLIENT_ID / CDSE_CLIENT_SECRET are not set. Copy .env.example to .env and fill it in.")
    r = requests.post(TOKEN_URL, data={
        "grant_type": "client_credentials", "client_id": cid, "client_secret": secret,
    }, timeout=60)
    if r.status_code != 200:
        sys.exit(f"Failed to get a token ({r.status_code}): {r.text[:300]}")
    return r.json()["access_token"]


def read_scene_table() -> list[dict]:
    if not SCENE_TABLE.exists():
        sys.exit("scene_table.csv does not exist yet. Run the 'search' command first.")
    with SCENE_TABLE.open() as f:
        return list(csv.DictReader(f))


def download_one(token: str, feature: dict, date: str, time_utc: str, overwrite: bool) -> None:
    tag = date.replace("-", "")
    out_vv, out_vh = RAW_DIR / f"S1_{tag}_VV.tif", RAW_DIR / f"S1_{tag}_VH.tif"
    if out_vv.exists() and out_vh.exists() and not overwrite:
        print(f"  {date}: already exists, skipped")
        return

    props = feature["properties"]
    xmin, ymin, xmax, ymax = props["utm_bbox"]
    epsg = props["utm_epsg"]
    width = round((xmax - xmin) / PIXEL_SIZE_M)
    height = round((ymax - ymin) / PIXEL_SIZE_M)

    t0 = datetime.fromisoformat(f"{date}T{time_utc}") - timedelta(minutes=10)
    t1 = t0 + timedelta(minutes=20)

    body = {
        "input": {
            "bounds": {
                "bbox": [xmin, ymin, xmax, ymax],
                "properties": {"crs": f"http://www.opengis.net/def/crs/EPSG/0/{epsg}"},
            },
            "data": [{
                "type": "sentinel-1-grd",
                "dataFilter": {
                    "timeRange": {"from": t0.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                  "to": t1.strftime("%Y-%m-%dT%H:%M:%SZ")},
                    "acquisitionMode": "IW",
                    "polarization": "DV",
                    "resolution": "HIGH",
                },
                "processing": {
                    "backCoeff": "SIGMA0_ELLIPSOID",
                    "orthorectify": True,
                    "demInstance": "COPERNICUS",
                },
            }],
        },
        "output": {
            "width": width,
            "height": height,
            "responses": [{"identifier": "default", "format": {"type": "image/tiff"}}],
        },
        "evalscript": EVALSCRIPT,
    }
    r = requests.post(PROCESS_URL, json=body, timeout=300, headers={
        "Authorization": f"Bearer {token}", "Accept": "image/tiff",
    })
    if r.status_code != 200:
        print(f"  {date}: FAILED ({r.status_code}) {r.text[:300]}")
        return

    with rasterio.open(io.BytesIO(r.content)) as src:
        data = src.read().astype(np.float32)
        profile = src.profile

    vv, vh, mask = data
    valid = mask > 0
    vv[~valid] = np.nan
    vh[~valid] = np.nan
    coverage = valid.mean() * 100

    profile.update(count=1, dtype="float32", nodata=np.nan, compress="deflate")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for arr, path, pol in ((vv, out_vv, "VV"), (vh, out_vh, "VH")):
        with rasterio.open(path, "w", **profile) as dst:
            dst.write(arr, 1)
            dst.update_tags(polarization=pol, quantity="sigma0_linear",
                            acquisition_utc=f"{date}T{time_utc}",
                            attribution="Contains modified Copernicus Sentinel data 2026")
    print(f"  {date}: OK  {width}x{height}px, coverage {coverage:.1f}%  -> {out_vv.name}, {out_vh.name}")


def cmd_download(args: argparse.Namespace) -> None:
    feature = load_aoi()
    scenes = read_scene_table()
    if args.dates:
        scenes = [s for s in scenes if s["date_utc"] in set(args.dates)]
        missing = set(args.dates) - {s["date_utc"] for s in scenes}
        if missing:
            print(f"Warning: dates not in the scene table: {sorted(missing)}")
    if not scenes:
        sys.exit("No scenes to download.")

    token = get_token()
    print(f"Downloading {len(scenes)} dates to {RAW_DIR.relative_to(ROOT)}/")
    for s in scenes:
        download_one(token, feature, s["date_utc"], s["time_utc"], args.overwrite)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="find scenes and write scene_table.csv")
    s.add_argument("--start", default="2026-07-01")
    s.add_argument("--end", default="2026-12-31")
    s.set_defaults(func=cmd_search)

    d = sub.add_parser("download", help="download the AOI crop per date")
    d.add_argument("--dates", nargs="*", help="YYYY-MM-DD; default: all in the scene table")
    d.add_argument("--overwrite", action="store_true")
    d.set_defaults(func=cmd_download)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
