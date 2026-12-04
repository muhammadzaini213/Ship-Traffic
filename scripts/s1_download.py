"""Akuisisi citra Sentinel-1 GRD dari Copernicus Data Space Ecosystem (CDSE).

Dua langkah:

1) search   — mencari scene Sentinel-1 IW GRDH yang memotong AOI lewat katalog
               OData CDSE (tanpa login) lalu menulis data/scene_table.csv.

       python scripts/s1_download.py search --start 2026-07-01 --end 2026-12-31

2) download — mengunduh potongan AOI (GeoTIFF float32, sigma0 linear, VV & VH)
               untuk setiap tanggal di scene table lewat Sentinel Hub Process API
               di CDSE. Butuh OAuth client (lihat .env.example).

       python scripts/s1_download.py download            # semua tanggal di tabel
       python scripts/s1_download.py download --dates 2026-09-10 2026-09-22

Keluaran: data/raw/S1_YYYYMMDD_VV.tif dan data/raw/S1_YYYYMMDD_VH.tif
(nilai backscatter sigma0 linear, piksel di luar liputan = NaN), di grid
UTM 50S (EPSG:32750) dengan piksel 10 m.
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


# ---------------------------------------------------------------- utilitas
def load_aoi() -> dict:
    if not AOI_PATH.exists():
        sys.exit(f"AOI tidak ditemukan: {AOI_PATH}. Jalankan scripts/make_aoi.py dulu.")
    return json.loads(AOI_PATH.read_text())["features"][0]


def aoi_wkt(feature: dict) -> str:
    ring = feature["geometry"]["coordinates"][0]
    return "POLYGON((" + ",".join(f"{x} {y}" for x, y in ring) + "))"


def load_env() -> None:
    """Membaca .env sederhana (KEY=VALUE) di root repo bila ada."""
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
        if name.endswith("_COG.SAFE"):  # duplikat format COG dari produk yang sama
            continue
        start = datetime.fromisoformat(p["ContentDate"]["Start"].replace("Z", "+00:00"))
        key = start.strftime("%Y%m%d")
        if key in seen:  # bila AOI terpotong dua frame, cukup satu baris per tanggal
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
            "cloud_pct_note": "N/A (SAR menembus awan)",
        })

    SCENE_TABLE.parent.mkdir(parents=True, exist_ok=True)
    with SCENE_TABLE.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SCENE_COLUMNS)
        w.writeheader()
        w.writerows(rows)

    print(f"{len(rows)} scene ditulis ke {SCENE_TABLE.relative_to(ROOT)}")
    for row in rows:
        print(f"  {row['date_utc']} {row['time_utc']}  {row['orbit_direction']:<10} {row['product_id']}")


# ---------------------------------------------------------------- download
def get_token() -> str:
    load_env()
    cid, secret = os.environ.get("CDSE_CLIENT_ID"), os.environ.get("CDSE_CLIENT_SECRET")
    if not cid or not secret:
        sys.exit("CDSE_CLIENT_ID / CDSE_CLIENT_SECRET belum diisi. Salin .env.example ke .env lalu isi.")
    r = requests.post(TOKEN_URL, data={
        "grant_type": "client_credentials", "client_id": cid, "client_secret": secret,
    }, timeout=60)
    if r.status_code != 200:
        sys.exit(f"Gagal mengambil token ({r.status_code}): {r.text[:300]}")
    return r.json()["access_token"]


def read_scene_table() -> list[dict]:
    if not SCENE_TABLE.exists():
        sys.exit("scene_table.csv belum ada. Jalankan perintah 'search' dulu.")
    with SCENE_TABLE.open() as f:
        return list(csv.DictReader(f))


def download_one(token: str, feature: dict, date: str, time_utc: str, overwrite: bool) -> None:
    tag = date.replace("-", "")
    out_vv, out_vh = RAW_DIR / f"S1_{tag}_VV.tif", RAW_DIR / f"S1_{tag}_VH.tif"
    if out_vv.exists() and out_vh.exists() and not overwrite:
        print(f"  {date}: sudah ada, dilewati")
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
        print(f"  {date}: GAGAL ({r.status_code}) {r.text[:300]}")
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
    print(f"  {date}: OK  {width}x{height}px, liputan {coverage:.1f}%  -> {out_vv.name}, {out_vh.name}")


def cmd_download(args: argparse.Namespace) -> None:
    feature = load_aoi()
    scenes = read_scene_table()
    if args.dates:
        scenes = [s for s in scenes if s["date_utc"] in set(args.dates)]
        missing = set(args.dates) - {s["date_utc"] for s in scenes}
        if missing:
            print(f"Peringatan: tanggal tidak ada di scene table: {sorted(missing)}")
    if not scenes:
        sys.exit("Tidak ada scene untuk diunduh.")

    token = get_token()
    print(f"Mengunduh {len(scenes)} tanggal ke {RAW_DIR.relative_to(ROOT)}/")
    for s in scenes:
        download_one(token, feature, s["date_utc"], s["time_utc"], args.overwrite)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="cari scene dan tulis scene_table.csv")
    s.add_argument("--start", default="2026-07-01")
    s.add_argument("--end", default="2026-12-31")
    s.set_defaults(func=cmd_search)

    d = sub.add_parser("download", help="unduh potongan AOI per tanggal")
    d.add_argument("--dates", nargs="*", help="YYYY-MM-DD; default semua di scene table")
    d.add_argument("--overwrite", action="store_true")
    d.set_defaults(func=cmd_download)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
