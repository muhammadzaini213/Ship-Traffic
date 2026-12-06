"""Kesepakatan antar-pelabel: bandingkan label independen pelabel kedua dengan kebenaran dasar utama.

Contoh:
    python scripts/kesepakatan_pelabel.py ground_truth/ground_truth_athif.csv
    python scripts/kesepakatan_pelabel.py ground_truth/ground_truth_athif.csv ground_truth/ground_truth_terra.csv

Setiap berkas pelabel kedua harus dibuat dengan alat labeling pada citra AOI kelompok, memakai berkas terpisah
(--csv/--progress) supaya pelabelan buta. Titik dicocokkan ke titik kebenaran dasar pada tanggal yang sama dalam
C.MATCH_TOL_PX piksel; titik di zona tepi C.EDGE_MASK_PX diabaikan seperti pada evaluasi, kecuali\nbila pasangannya di luar zona tepi.

Titik bukan_kapal tiap pelabel adalah sampel laut acak yang tidak saling berimpit, sehingga Cohen's kappa tidak
dapat dihitung. Ukuran yang dipakai: kesepakatan positif (positive specific agreement) pada kelas kapal,
PSA = 2 x kapal_sama / (kapal_utama + kapal_pelabel_kedua).

Cek AOI: kapal yang ditandai pelabel kedua harus tampak terang pada citra kelompok. Bila sebagian besar titik
kapalnya tidak terang (kontras puncak < 10 dB terhadap median tanggal), berkas itu kemungkinan dibuat pada AOI lain.

Keluaran:
    results/tables/03_kesepakatan_pelabel.csv   ringkasan per pelabel kedua
    results/tables/03_beda_pelabel.csv          setiap kapal yang tidak disepakati
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_DIR))

from src import config as C  # noqa: E402
from src.io_utils import read_geotiff  # noqa: E402

UKURAN = 2000          # piksel per sisi citra AOI 20 x 20 km
AMBANG_TERANG_DB = 10  # kontras puncak minimum agar titik kapal dianggap jatuh pada objek terang


def di_tepi(df):
    e = C.EDGE_MASK_PX
    return (df.row < e) | (df.col < e) | (df.row >= UKURAN - e) | (df.col >= UKURAN - e)


def kontras_puncak(df):
    """Kontras puncak VV (dB) dalam jendela 11 x 11 px di setiap titik, relatif terhadap median tanggalnya."""
    cache, out = {}, []
    for _, r in df.iterrows():
        d = r.date.replace("-", "")
        if d not in cache:
            vv, _, _ = read_geotiff(str(REPO_DIR / C.RAW_DATA_DIR / f"S1_{d}_VV.tif"))
            cache[d] = (vv, np.nanmedian(vv))
        vv, med = cache[d]
        w = vv[max(r.row - 5, 0):r.row + 6, max(r.col - 5, 0):r.col + 6]
        out.append(10 * np.log10(np.nanmax(w) / med))
    return np.array(out)


def cocokkan(a, b):
    """Pasangkan setiap titik a ke titik b terdekat pada tanggal yang sama (<= MATCH_TOL_PX), satu-satu."""
    pasangan, dipakai = {}, set()
    kandidat = []
    for ia, ra in a.iterrows():
        q = b[b.date == ra.date]
        d = np.hypot(q.row - ra.row, q.col - ra.col)
        for ib, dist in d[d <= C.MATCH_TOL_PX].items():
            kandidat.append((dist, ia, ib))
    for dist, ia, ib in sorted(kandidat):
        if ia not in pasangan and ib not in dipakai:
            pasangan[ia] = ib
            dipakai.add(ib)
    return pasangan


def bandingkan(gt, lain, nama):
    # Cocokkan dulu pada semua titik, baru buang zona tepi: kapal di garis batas (mis. kolom 39 vs 40)
    # tetap berpasangan dan tidak terhitung sebagai beda hanya karena satu klik jatuh di zona tepi.
    pas = cocokkan(gt, lain)                       # indeks gt -> indeks pelabel kedua
    gt_tepi, lain_tepi = di_tepi(gt), di_tepi(lain)
    pas = {ig: il for ig, il in pas.items() if not (gt_tepi[ig] and lain_tepi[il])}
    pasangan_lain = set(pas.values())
    gt = gt[~gt_tepi | gt.index.isin(list(pas))]
    lain = lain[~lain_tepi | lain.index.isin(list(pasangan_lain))]
    kapal_lain = lain[lain.label == "kapal"]
    terang = kontras_puncak(kapal_lain) >= AMBANG_TERANG_DB

    beda = []
    for ig, rg in gt[gt.label == "kapal"].iterrows():
        label2 = lain.loc[pas[ig], "label"] if ig in pas else "tidak_ditandai"
        if label2 != "kapal":
            beda.append({"pelabel_kedua": nama, "id_gt": rg.id, "date": rg.date, "row": rg.row, "col": rg.col,
                         "label_utama": "kapal", "label_kedua": label2})
    dibalik = {v: k for k, v in pas.items()}
    for il, rl in kapal_lain.iterrows():
        label1 = gt.loc[dibalik[il], "label"] if il in dibalik else "tidak_ditandai"
        if label1 != "kapal":
            beda.append({"pelabel_kedua": nama, "id_gt": gt.loc[dibalik[il], "id"] if il in dibalik else np.nan,
                         "date": rl.date, "row": rl.row, "col": rl.col, "label_utama": label1, "label_kedua": "kapal"})
    beda = pd.DataFrame(beda)

    n1 = int((gt.label == "kapal").sum())
    n2 = len(kapal_lain)
    sama = sum(1 for ig, il in pas.items() if gt.loc[ig, "label"] == "kapal" and lain.loc[il, "label"] == "kapal")
    lab = beda.label_kedua if len(beda) else pd.Series(dtype=str)
    ringkas = {
        "pelabel_kedua": nama,
        "titik_pelabel_kedua": len(lain),
        "kapal_utama": n1,
        "kapal_pelabel_kedua": n2,
        "kapal_sama": sama,
        "psa_kapal": round(2 * sama / (n1 + n2), 3) if n1 + n2 else np.nan,
        "utama_kapal_kedua_ragu": int((lab == "ragu").sum()),
        "utama_kapal_kedua_bukan_kapal": int((lab == "bukan_kapal").sum()),
        "utama_kapal_kedua_tidak_ditandai": int(((lab == "tidak_ditandai") & (beda.label_utama == "kapal")).sum())
        if len(beda) else 0,
        "kedua_kapal_utama_lain": int((beda.label_kedua == "kapal").sum()) if len(beda) else 0,
        "frac_kapal_kedua_terang": round(float(terang.mean()), 2) if len(terang) else np.nan,
    }
    ringkas["aoi_cocok"] = bool(ringkas["frac_kapal_kedua_terang"] >= 0.8)
    return ringkas, beda


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("berkas", nargs="+", help="CSV pelabel kedua (format sama dengan ground_truth.csv)")
    args = ap.parse_args()

    gt = pd.read_csv(REPO_DIR / C.GROUND_TRUTH_PATH)
    semua, beda_semua = [], []
    for f in args.berkas:
        lain = pd.read_csv(f)
        nama = lain.labeler.dropna().iloc[0] if lain.labeler.notna().any() else Path(f).stem
        ringkas, beda = bandingkan(gt, lain, nama)
        semua.append(ringkas)
        beda_semua.append(beda)
        if not ringkas["aoi_cocok"]:
            print(f"PERINGATAN {nama}: hanya {ringkas['frac_kapal_kedua_terang']:.0%} titik kapal jatuh pada objek "
                  "terang; berkas kemungkinan dibuat pada AOI lain dan tidak layak dibandingkan.")

    out = REPO_DIR / C.RESULTS_DIR / "tables"
    ringkas = pd.DataFrame(semua)
    ringkas.to_csv(out / "03_kesepakatan_pelabel.csv", index=False)
    pd.concat(beda_semua, ignore_index=True).to_csv(out / "03_beda_pelabel.csv", index=False)
    print(ringkas.T.to_string(header=False))
    print(f"\ntersimpan: {out / '03_kesepakatan_pelabel.csv'} dan 03_beda_pelabel.csv")


if __name__ == "__main__":
    main()
