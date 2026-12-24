"""Create a square 20 x 20 km AOI (in UTM) and save it as EPSG:4326 GeoJSON.

Usage:
    python scripts/make_aoi.py --lon 114.5576 --lat -5.2161 --size-km 20   # the group's AOI

The box is built in UTM zone 50S (EPSG:32750) so its sides are exactly 20 km,
then the corners are converted to WGS84 lon/lat for storage.
"""

import argparse
import json
from pathlib import Path

from pyproj import Transformer

UTM_EPSG = 32750  # UTM zone 50S, covers 114-120 E


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lon", type=float, default=114.5576, help="AOI centre longitude (default: the group's AOI)")
    ap.add_argument("--lat", type=float, default=-5.2161, help="AOI centre latitude (default: the group's AOI)")
    ap.add_argument("--size-km", type=float, default=20.0)
    ap.add_argument("--out", default="aoi/aoi.geojson")
    args = ap.parse_args()

    to_utm = Transformer.from_crs(4326, UTM_EPSG, always_xy=True)
    to_wgs = Transformer.from_crs(UTM_EPSG, 4326, always_xy=True)

    cx, cy = to_utm.transform(args.lon, args.lat)
    # round to multiples of 10 m so the pixel grid is clean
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
                "name": "Masalembo corridor",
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
    print(f"AOI saved to {args.out}")
    print(f"UTM bbox (EPSG:{UTM_EPSG}): {xmin:.0f} {ymin:.0f} {xmax:.0f} {ymax:.0f}")


if __name__ == "__main__":
    main()
