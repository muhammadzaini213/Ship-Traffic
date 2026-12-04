"""Penyaringan lokasi AOI: mencari kotak 20 x 20 km dengan lalu lintas kapal terpadat
di sekitar Masalembo.

Langkah:
1) unduh citra overview VV 100 x 100 km (piksel 40 m, resampling bilinear) yang
   berpusat di Masalembo untuk tanggal-tanggal laut normal (Jul-Okt 2026);
2) deteksi kasar target terang: piksel > 10 dB di atas rerata lokal 31x31 px dan
   > -15 dB, di luar daratan dan objek persisten;
3) hitung jumlah deteksi dalam jendela geser 20 x 20 km, pilih yang terpadat.

Ini hanya penyaringan untuk MEMILIH lokasi, bukan detektor kapal final (detektor final
memakai CFAR di resolusi 10 m pada tahap 03).

Pemakaian:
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
CENTER_LONLAT = (114.43, -5.55)   # Pulau Masalembo
HALF_M = 50_000                   # overview 100 x 100 km
RES_M = 40                        # 2500 x 2500 px (batas Process API 2500 px)
AOI_M = 20_000                    # ukuran AOI final
DATES_NORMAL = ["2026-07-12", "2026-07-24", "2026-08-05", "2026-08-17", "2026-08-29",
                "2026-09-10", "2026-09-22", "2026-10-04", "2026-10-16"]

LOCAL_WIN = 31          # rerata lokal 31 px = 1,24 km
CONTRAST_DB = 10        # target > 10 dB di atas rerata lokal
MIN_DB = -15            # dan nilai mutlak > -15 dB
LAND_DB = -12           # median temporal > -12 dB dianggap daratan
PERSIST_MIN = 3         # terdeteksi di >= 3 tanggal pada posisi sama = objek tetap
MAX_LAND_FRAC = 0.15    # AOI final maksimal 15% daratan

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
    """Mask target terang kasar (bukan detektor final)."""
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
    print(f"liputan semua tanggal: {covered_all.mean()*100:.1f}% overview")

    med_db = 10 * np.log10(np.maximum(np.nanmedian(stack, axis=0), 1e-10))
    land = ndi.binary_dilation(med_db > LAND_DB, iterations=5)   # buffer 200 m
    dets = np.stack([detect(v) & ~land for v in stack])
    persist = ndi.binary_dilation(dets, structure=np.ones((1, 5, 5))).sum(axis=0) >= PERSIST_MIN
    persist = ndi.binary_dilation(persist, iterations=2)

    # titik deteksi (centroid komponen) per tanggal
    points = []
    for k, d in enumerate(DATES_NORMAL):
        m = dets[k] & ~persist
        lab, n = ndi.label(m)
        for (r, c) in ndi.center_of_mass(m, lab, range(1, n + 1)):
            points.append((d, r, c))
    print(f"total deteksi kasar (9 tanggal): {len(points)}")

    H, W = med_db.shape
    count = np.zeros((H, W))
    for _, r, c in points:
        count[int(r), int(c)] += 1

    # jendela geser 20 x 20 km, langkah 1 km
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

    # 3 jendela terpadat yang tidak saling tumpang tindih
    to_wgs = Transformer.from_crs(UTM_EPSG, 4326, always_xy=True)
    chosen = []
    for n_, r, c in cands:
        if all(abs(r - r2) >= w or abs(c - c2) >= w for _, r2, c2 in chosen):
            chosen.append((n_, r, c))
        if len(chosen) == 3:
            break

    # AOI lama (pusat Masalembo) sebagai pembanding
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
    axes[0].set_title(f"Median VV 9 tanggal (Jul–Okt 2026) + {len(points)} deteksi kasar")
    im = axes[1].imshow(dens / dens.max(), cmap="magma")
    axes[1].set_title("Kepadatan deteksi relatif (Gaussian ~1 km)")
    fig.colorbar(im, ax=axes[1], shrink=0.7)
    for ax in axes:
        for i, (n_, r, c) in enumerate(chosen):
            ax.add_patch(Rectangle((c, r), w, w, fill=False, color="cyan", lw=2))
            ax.text(c + 5, r + 25, f"#{i+1} ({int(n_)})", color="cyan", fontsize=11, weight="bold")
        ax.add_patch(Rectangle((c_old, r_old), w, w, fill=False, color="yellow", lw=1.5, ls="--"))
        ax.text(c_old + 5, r_old + w - 10, "AOI lama", color="yellow", fontsize=10)
        ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle("Penyaringan lokasi AOI 20×20 km di area 100×100 km sekitar Masalembo (piksel 40 m)")
    fig.text(0.99, 0.01, "Contains modified Copernicus Sentinel data 2026", ha="right", fontsize=8, color="0.4")
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / "01b_penyaringan_aoi.png", dpi=130, bbox_inches="tight")
    print("figure:", FIG_DIR / "01b_penyaringan_aoi.png")


if __name__ == "__main__":
    main()
