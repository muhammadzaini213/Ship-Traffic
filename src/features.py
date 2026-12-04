"""Ekstraksi fitur objek kapal dalam satuan fisik."""

from typing import Iterable

import numpy as np
from skimage.measure import regionprops


def area(region: object) -> float:
    """Mengembalikan luas objek dalam piksel."""
    return float(region.area)


def perimeter(region: object, pixel_size_m: float) -> float:
    """Mengembalikan perimeter objek dalam meter."""
    return float(region.perimeter) * pixel_size_m


def major_axis_length(region: object, pixel_size_m: float) -> float:
    """Mengembalikan panjang sumbu utama objek dalam meter."""
    return float(region.axis_major_length) * pixel_size_m


def minor_axis_length(region: object, pixel_size_m: float) -> float:
    """Mengembalikan panjang sumbu minor objek dalam meter."""
    return float(region.axis_minor_length) * pixel_size_m


def aspect_ratio(region: object, pixel_size_m: float) -> float:
    """Mengembalikan rasio sumbu utama terhadap sumbu minor."""
    major = major_axis_length(region, pixel_size_m)
    minor = minor_axis_length(region, pixel_size_m)
    return major / minor if minor > 0 else np.nan


def eccentricity(region: object) -> float:
    """Mengembalikan eksentrisitas bentuk objek."""
    return float(region.eccentricity)


def compactness(region: object, pixel_size_m: float) -> float:
    """Mengembalikan indeks kompaktes berdasarkan perimeter dan luas."""
    area_m2 = area(region) * (pixel_size_m ** 2)
    perimeter_m = perimeter(region, pixel_size_m)
    return (perimeter_m ** 2) / (4 * np.pi * area_m2) if area_m2 > 0 else np.nan


def mean_intensity(region: object) -> float:
    """Mengembalikan intensitas rata-rata objek."""
    return float(region.intensity_mean)


def shape_features(label_image: np.ndarray, intensity_image: np.ndarray,
                   pixel_size_m: float) -> Iterable[dict]:
    """Mengembalikan fitur bentuk dan intensitas per objek.

    Input: label_image, intensity_image, dan ukuran satu piksel dalam meter.
    Output: iterable kamus dengan area (piksel dan m2), perimeter, sumbu
    utama/minor, rasio aspek, eksentrisitas, kompaktes, dan intensitas rata-rata.
    Konversi m2 dan hektar menggunakan ukuran piksel serta skala spasial yang
    diberikan; skimage.measure.regionprops menjadi sumber pengukuran bentuk.
    """
    pixel_area_m2 = pixel_size_m ** 2
    for region in regionprops(label_image, intensity_image=intensity_image):
        major = getattr(region, "axis_major_length", 0.0) * pixel_size_m
        minor = getattr(region, "axis_minor_length", 0.0) * pixel_size_m
        area_pixels = float(region.area)
        area_m2 = area_pixels * pixel_area_m2
        aspect_ratio = major / minor if minor > 0 else np.nan
        perimeter_m = float(region.perimeter) * pixel_size_m
        compactness = (
            (perimeter_m ** 2) / (4 * np.pi * area_m2)
            if area_m2 > 0 else np.nan
        )
        yield {
            "label": region.label,
            "area_pixels": area_pixels,
            "area_m2": area_m2,
            "area_ha": area_m2 / 10000.0,
            "perimeter_m": perimeter_m,
            "major_axis_m": major,
            "minor_axis_m": minor,
            "aspect_ratio": aspect_ratio,
            "eccentricity": float(region.eccentricity),
            "compactness": compactness,
            "mean_intensity": float(region.intensity_mean),
        }


# ---------------------------------------------------------------------------
# Fitur kontras radiometrik dan tekstur (tahap 4)
# ---------------------------------------------------------------------------

def ring_background(image: np.ndarray, guard: int, window: int) -> np.ndarray:
    """Rerata latar per piksel dari cincin training (kotak window dikurangi kotak guard).

    Memakai ``_box_sum`` milik ``src/cfar.py`` agar latar yang dipakai fitur kontras
    sama persis dengan latar yang dipakai detektor. NaN dianggap tidak valid.
    """
    from src.cfar import _box_sum

    valid = np.isfinite(image)
    x = np.where(valid, image, 0.0).astype(np.float64)
    v = valid.astype(np.float64)
    s = _box_sum(x, window) - _box_sum(x, guard)
    n = _box_sum(v, window) - _box_sum(v, guard)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n > 0.5, s / n, np.nan)


def glcm_features(chip_db: np.ndarray, vmin: float, vmax: float, levels: int = 32,
                  distances: tuple = (1, 2), angles: tuple = (0, np.pi / 4, np.pi / 2, 3 * np.pi / 4)) -> dict:
    """Fitur tekstur GLCM (rerata semua jarak dan arah) dari potongan citra dB.

    Nilai dB dikuantisasi linear ke ``levels`` tingkat pada rentang [vmin, vmax]
    yang sama untuk semua objek, sehingga fitur dapat dibandingkan antartanggal.
    """
    from skimage.feature import graycomatrix, graycoprops

    q = np.clip((np.nan_to_num(chip_db, nan=vmin) - vmin) / (vmax - vmin), 0, 1)
    q = np.round(q * (levels - 1)).astype(np.uint8)
    glcm = graycomatrix(q, distances=list(distances), angles=list(angles), levels=levels,
                        symmetric=True, normed=True)
    return {f"glcm_{p}": float(graycoprops(glcm, p).mean())
            for p in ("contrast", "homogeneity", "energy", "correlation")}


def object_table(label_image: np.ndarray, vv: np.ndarray, vh: np.ndarray, pixel_size_m: float,
                 guard: int, window: int, chip_radius: int = 10,
                 glcm_range_db: tuple = (-30.0, 5.0)):
    """Tabel fitur lengkap per objek: bentuk (fisik), intensitas, kontras VV/VH, dan GLCM.

    Input:
        label_image: raster label (0 = latar, 1..n = id objek).
        vv, vh: sigma0 linear; nilai <= 0 atau NaN dianggap tidak valid.
        pixel_size_m: ukuran piksel (m).
        guard, window: radius cincin latar, sama dengan parameter CFAR.
    Output:
        pandas.DataFrame, satu baris per objek. Kontras = puncak objek / latar cincin
        pada posisi piksel puncak (dB). Kontras VH NaN berarti seluruh piksel objek
        di VH berada di bawah noise floor (bernilai 0).
    """
    import pandas as pd

    vv = np.where(vv > 0, vv, np.nan).astype(np.float64)
    vh = np.where(vh > 0, vh, np.nan).astype(np.float64)
    bg_vv = ring_background(vv, guard, window)
    bg_vh = ring_background(vh, guard, window)
    vv_db = 10 * np.log10(vv)
    rows = []
    for f, region in zip(shape_features(label_image, np.nan_to_num(vv_db, nan=-40.0), pixel_size_m),
                         regionprops(label_image)):
        rr, cc = region.coords[:, 0], region.coords[:, 1]
        k = int(np.nanargmax(np.where(np.isfinite(vv[rr, cc]), vv[rr, cc], -np.inf)))
        pr, pc = rr[k], cc[k]
        vh_vals = vh[rr, cc]
        peak_vh = np.nanmax(vh_vals) if np.isfinite(vh_vals).any() else np.nan
        cy, cx = region.centroid
        r0, c0 = int(round(cy)), int(round(cx))
        chip = vv_db[max(r0 - chip_radius, 0): r0 + chip_radius + 1, max(c0 - chip_radius, 0): c0 + chip_radius + 1]
        f.update({
            "row": cy, "col": cx, "peak_row": int(pr), "peak_col": int(pc),
            "orientation_deg": float(np.degrees(region.orientation)),
            "peak_vv_db": float(10 * np.log10(vv[pr, pc])),
            "bg_vv_db": float(10 * np.log10(bg_vv[pr, pc])),
            "contrast_vv_db": float(10 * np.log10(vv[pr, pc] / bg_vv[pr, pc])),
            "peak_vh_db": float(10 * np.log10(peak_vh)) if np.isfinite(peak_vh) else np.nan,
            "contrast_vh_db": float(10 * np.log10(peak_vh / bg_vh[pr, pc])) if np.isfinite(peak_vh) else np.nan,
        })
        f["vv_minus_vh_db"] = f["peak_vv_db"] - f["peak_vh_db"]
        f.update(glcm_features(chip, *glcm_range_db))
        rows.append(f)
    return pd.DataFrame(rows)
