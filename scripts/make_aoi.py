"""Membuat AOI persegi 20 x 20 km (dalam UTM) dan menyimpannya sebagai GeoJSON EPSG:4326.

Pemakaian:
    python scripts/make_aoi.py --lon 114.5576 --lat -5.2161 --size-km 20   # AOI kelompok

Kotak dibentuk di UTM zona 50S (EPSG:32750) agar sisi-sisinya tepat 20 km,
lalu sudut-sudutnya diubah ke lon/lat WGS84 untuk disimpan.
"""

import argparse
import json
from pathlib import Path

from pyproj import Transformer

UTM_EPSG = 32750  # UTM zona 50S, mencakup 114-120 BT


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lon", type=float, default=114.5576, help="bujur pusat AOI (bawaan: AOI kelompok)")
    ap.add_argument("--lat", type=float, default=-5.2161, help="lintang pusat AOI (bawaan: AOI kelompok)")
    ap.add_argument("--size-km", type=float, default=20.0)
    ap.add_argument("--out", default="aoi/aoi.geojson")
    args = ap.parse_args()

    to_utm = Transformer.from_crs(4326, UTM_EPSG, always_xy=True)
    to_wgs = Transformer.from_crs(UTM_EPSG, 4326, always_xy=True)

    cx, cy = to_utm.transform(args.lon, args.lat)
    # bulatkan ke kelipatan 10 m agar grid piksel rapi
    cx, cy = round(cx / 10) * 10, round(cy / 10) * 10
    h = args.size_km * 1000 / 2
    xmin, ymin, xmax, ymax = cx - h, cy - h, cx + h, cy + h

    ring = [to_wgs.transform(x, y) for x, y in
            [(xmin, ymin), (xmax, ymin), (xmax, ymax), (xmin, ymax), (xmin, ymin)]]
    ring = [[round(lon, 6), round(lat, 6)] for lon, lat in ring]

    fc = {
        "type": "FeatureCollection",
        "name": "aoi_masalembo",
        "features": [{
            "type": "Feature",
            "properties": {
                "name": "Koridor Masalembo",
                "size_km": args.size_km,
                "center_lon": args.lon,
                "center_lat": args.lat,
                "utm_epsg": UTM_EPSG,
                "utm_bbox": [xmin, ymin, xmax, ymax],
            },
            "geometry": {"type": "Polygon", "coordinates": [ring]},
        }],
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(fc, indent=2))
    print(f"AOI disimpan ke {args.out}")
    print(f"UTM bbox (EPSG:{UTM_EPSG}): {xmin:.0f} {ymin:.0f} {xmax:.0f} {ymax:.0f}")


if __name__ == "__main__":
    main()
