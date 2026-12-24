"""AOI location screening: find the 20 x 20 km box with the densest ship traffic
around Masalembo.

Steps:
1) download 100 x 100 km VV overview images (40 m pixels, bilinear resampling)
   centred on Masalembo for normal-sea dates (Jul-Oct 2026);
2) rough detection of bright targets: pixels > 10 dB above the 31x31 px local mean and
   > -15 dB, outside land and persistent objects;
3) count detections in a 20 x 20 km sliding window and pick the densest.

This is only screening to CHOOSE a location, not the final ship detector (the final
detector uses CFAR at 10 m resolution in stage 03).

Usage:
    python scripts/cari_aoi_ramai.py
"""

from __future__ import annotations

import csv
import io
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import rasterio
import requests
from pyproj import Transformer
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
from s1_download import PROCESS_URL, ROOT, SCENE_TABLE, get_token  # noqa: E402

OUT_DIR = ROOT / "data" / "raw" / "overview"
FIG_DIR = ROOT / "results" / "figures"
TAB_DIR = ROOT / "results" / "tables"

UTM_EPSG = 32750
CENTER_LONLAT = (114.43, -5.55)   # Masalembo Island
HALF_M = 50_000                   # overview 100 x 100 km
RES_M = 40                        # 2500 x 2500 px (Process API limit 2500 px)
AOI_M = 20_000                    # final AOI size
DATES_NORMAL = ["2026-07-12", "2026-07-24", "2026-08-05", "2026-08-17", "2026-08-29",
                "2026-09-10", "2026-09-22", "2026-10-04", "2026-10-16"]

LOCAL_WIN = 31          # 31 px local mean = 1.24 km
CONTRAST_DB = 10        # target > 10 dB above the local mean
MIN_DB = -15            # and absolute value > -15 dB
LAND_DB = -12           # temporal median > -12 dB counts as land
PERSIST_MIN = 3         # detected on >= 3 dates at the same position = fixed object
MAX_LAND_FRAC = 0.15    # final AOI may contain at most 15% land

EVALSCRIPT = """//VERSION=3
function setup() {
  return { input: [{ bands: ["VV", "dataMask"] }], output: { bands: 2, sampleType: "FLOAT32" } };
}
function evaluatePixel(s) { return [s.VV, s.dataMask]; }
"""


def overview_bbox():
    cx, cy = Transformer.from_crs(4326, UTM_EPSG, always_xy=True).transform(*CENTER_LONLAT)
    cx, cy = round(cx / 10) * 10, round(cy / 10) * 10
    return cx - HALF_M, cy - HALF_M, cx + HALF_M, cy + HALF_M


def scene_times() -> dict:
    with SCENE_TABLE.open() as f:
        return {r["date_utc"]: r["time_utc"] for r in csv.DictReader(f)}


def download(token: str, date: str, time_utc: str, bbox) -> Path:
    out = OUT_DIR / f"S1OV_{date.replace('-', '')}_VV.tif"
    if out.exists():
        return out
    t0 = datetime.fromisoformat(f"{date}T{time_utc}") - timedelta(minutes=10)
    t1 = t0 + timedelta(minutes=20)
    n = round(2 * HALF_M / RES_M)
    body = {
        "input": {
            "bounds": {"bbox": list(bbox),
                       "properties": {"crs": f"http://www.opengis.net/def/crs/EPSG/0/{UTM_EPSG}"}},
            "data": [{
                "type": "sentinel-1-grd",
                "dataFilter": {"timeRange": {"from": t0.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                             "to": t1.strftime("%Y-%m-%dT%H:%M:%SZ")},
                               "acquisitionMode": "IW", "polarization": "DV", "resolution": "HIGH"},
                "processing": {"backCoeff": "SIGMA0_ELLIPSOID", "orthorectify": True,
                               "demInstance": "COPERNICUS", "downsampling": "BILINEAR"},
            }],
        },
        "output": {"width": n, "height": n,
                   "responses": [{"identifier": "default", "format": {"type": "image/tiff"}}]},
        "evalscript": EVALSCRIPT,
    }
    r = requests.post(PROCESS_URL, json=body, timeout=600,
                      headers={"Authorization": f"Bearer {token}", "Accept": "image/tiff"})
    r.raise_for_status()
    with rasterio.open(io.BytesIO(r.content)) as src:
        data, profile = src.read().astype(np.float32), src.profile
    vv, mask = data
    vv[mask == 0] = np.nan
    profile.update(count=1, dtype="float32", nodata=np.nan, compress="deflate")
    out.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(out, "w", **profile) as dst:
        dst.write(vv, 1)
    return out


def detect(vv: np.ndarray) -> np.ndarray:
    """Rough mask of bright targets (not the final detector)."""
    valid = np.isfinite(vv)
    lin = np.where(valid, vv, 0.0)
    local = ndi.uniform_filter(lin, LOCAL_WIN) / np.maximum(ndi.uniform_filter(valid.astype(float), LOCAL_WIN), 1e-6)
    db = 10 * np.log10(np.maximum(lin, 1e-10))
    local_db = 10 * np.log10(np.maximum(local, 1e-10))
    return valid & (db > local_db + CONTRAST_DB) & (db > MIN_DB)


def main() -> None:
    times = scene_times()
    bbox = overview_bbox()
    token = get_token()
    paths = []
    for d in DATES_NORMAL:
        print(f"overview {d} ...", flush=True)
        paths.append(download(token, d, times[d], bbox))

    stack = []
    for p in paths:
        with rasterio.open(p) as src:
            stack.append(src.read(1))
            transform = src.transform
    stack = np.stack(stack)
    covered_all = np.isfinite(stack).all(axis=0)
    print(f"coverage on all dates: {covered_all.mean()*100:.1f}% of the overview")

    med_db = 10 * np.log10(np.maximum(np.nanmedian(stack, axis=0), 1e-10))
    land = ndi.binary_dilation(med_db > LAND_DB, iterations=5)   # 200 m buffer
    dets = np.stack([detect(v) & ~land for v in stack])
    persist = ndi.binary_dilation(dets, structure=np.ones((1, 5, 5))).sum(axis=0) >= PERSIST_MIN
    persist = ndi.binary_dilation(persist, iterations=2)

    # detection points (component centroids) per date
    points = []
    for k, d in enumerate(DATES_NORMAL):
        m = dets[k] & ~persist
        lab, n = ndi.label(m)
        for (r, c) in ndi.center_of_mass(m, lab, range(1, n + 1)):
            points.append((d, r, c))
    print(f"total rough detections (9 dates): {len(points)}")

    H, W = med_db.shape
    count = np.zeros((H, W))
    for _, r, c in points:
        count[int(r), int(c)] += 1

    # 20 x 20 km sliding window, 1 km step
    w = AOI_M // RES_M
    step = 1000 // RES_M
    ii = np.pad(count, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    land_raw = med_db > LAND_DB
    il = np.pad(land_raw.astype(float), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    ic = np.pad((~covered_all).astype(float), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    box = lambda I, r, c: I[r + w, c + w] - I[r, c + w] - I[r + w, c] + I[r, c]
    cands = []
    for r in range(0, H - w + 1, step):
        for c in range(0, W - w + 1, step):
            if box(ic, r, c) > 0 or box(il, r, c) / w**2 > MAX_LAND_FRAC:
                continue
            cands.append((box(ii, r, c), r, c))
    cands.sort(reverse=True)

    # the 3 densest non-overlapping windows
    to_wgs = Transformer.from_crs(UTM_EPSG, 4326, always_xy=True)
    chosen = []
    for n_, r, c in cands:
        if all(abs(r - r2) >= w or abs(c - c2) >= w for _, r2, c2 in chosen):
            chosen.append((n_, r, c))
        if len(chosen) == 3:
            break

    # old AOI (centred on Masalembo) for comparison
    r_old = c_old = (H - w) // 2
    rows = []
    for name, (n_, r, c) in [*((f"usulan_{i+1}", ch) for i, ch in enumerate(chosen)),
                             ("aoi_lama_pulau", (box(ii, r_old, c_old), r_old, c_old))]:
        x, y = transform * (c + w / 2, r + w / 2)
        lon, lat = to_wgs.transform(x, y)
        rows.append({"nama": name, "deteksi_9_tanggal": int(n_), "rerata_per_tanggal": round(n_ / 9, 1),
                     "pusat_lon": round(lon, 4), "pusat_lat": round(lat, 4),
                     "fraksi_daratan_%": round(box(il, r, c) / w**2 * 100, 1)})
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    with (TAB_DIR / "01b_penyaringan_aoi.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    for row in rows:
        print(row)

    # figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    dens = ndi.gaussian_filter(count, 25)  # ~1 km
    fig, axes = plt.subplots(1, 2, figsize=(16, 8))
    axes[0].imshow(med_db, cmap="gray", vmin=-28, vmax=-2)
    rr = [p[1] for p in points]; cc = [p[2] for p in points]
    axes[0].scatter(cc, rr, s=6, c="red")
    axes[0].set_title(f"VV median of 9 dates (Jul–Oct 2026) + {len(points)} rough detections")
    im = axes[1].imshow(dens / dens.max(), cmap="magma")
    axes[1].set_title("Relative detection density (Gaussian ~1 km)")
    fig.colorbar(im, ax=axes[1], shrink=0.7)
    for ax in axes:
        for i, (n_, r, c) in enumerate(chosen):
            ax.add_patch(Rectangle((c, r), w, w, fill=False, color="cyan", lw=2))
            ax.text(c + 5, r + 25, f"#{i+1} ({int(n_)})", color="cyan", fontsize=11, weight="bold")
        ax.add_patch(Rectangle((c_old, r_old), w, w, fill=False, color="yellow", lw=1.5, ls="--"))
        ax.text(c_old + 5, r_old + w - 10, "old AOI", color="yellow", fontsize=10)
        ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle("Screening for a 20×20 km AOI in the 100×100 km area around Masalembo (40 m pixels)")
    fig.text(0.99, 0.01, "Contains modified Copernicus Sentinel data 2026", ha="right", fontsize=8, color="0.4")
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / "01b_penyaringan_aoi.png", dpi=130, bbox_inches="tight")
    print("figure:", FIG_DIR / "01b_penyaringan_aoi.png")


if __name__ == "__main__":
    main()
