"""Segmentasi Otsu dari histogram intensitas dB.

Ambang dipilih dengan memaksimalkan varians antarkelas pada histogram
256 bin. Implementasi ini ditulis sendiri; ``skimage.filters.threshold_otsu``
hanya dipakai di pengujian sebagai pembanding.
"""

from typing import Optional, Tuple

import numpy as np


def _to_db(image: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Mengubah citra linear ke dB dan mengembalikan mask valid.

    Nilai NaN dan nol dibuang. Jika citra sudah berisi nilai negatif (ciri
    citra dB), citra dianggap sudah dalam dB dan tidak ditransformasi lagi.
    """
    image = np.asarray(image, dtype=np.float64)
    valid = np.isfinite(image) & (image != 0)
    db = np.full(image.shape, np.nan, dtype=np.float64)
    if not np.any(valid):
        return db, valid

    values = image[valid]
    if np.any(values < 0):
        db[valid] = values
    else:
        db[valid] = 10.0 * np.log10(values)
    return db, valid


def _otsu_threshold(values: np.ndarray, bins: int = 256) -> float:
    """Menghitung ambang Otsu dari nilai valid memakai histogram."""
    hist, edges = np.histogram(values, bins=bins)
    centers = (edges[:-1] + edges[1:]) / 2.0
    p = hist.astype(np.float64) / hist.sum()

    omega = np.cumsum(p)
    mu = np.cumsum(p * centers)
    mu_total = mu[-1]

    with np.errstate(divide="ignore", invalid="ignore"):
        sigma_b = (mu_total * omega - mu) ** 2 / (omega * (1.0 - omega))
    sigma_b[~np.isfinite(sigma_b)] = -np.inf

    return float(centers[int(np.argmax(sigma_b))])


def otsu_threshold(image: np.ndarray, bins: int = 256) -> float:
    """Mengembalikan ambang Otsu dalam dB untuk citra linear atau dB."""
    image = np.asarray(image, dtype=np.float64)
    if image.ndim != 2:
        raise ValueError("otsu_threshold membutuhkan citra 2D.")
    db, valid = _to_db(image)
    if not np.any(valid):
        return float("nan")
    return _otsu_threshold(db[valid], bins=bins)


def segment_otsu(image: np.ndarray, threshold: Optional[float] = None) -> np.ndarray:
    """Mensegmentasi citra dengan ambang Otsu pada histogram dB.

    Input:
        image: citra 2D intensitas linear (sigma0) atau sudah dalam dB.
            NaN dan piksel bernilai 0 dianggap tidak valid.
        threshold: ambang dB opsional. Jika diisi, nilai ini dipakai sebagai
            pengganti ambang hasil Otsu.

    Output:
        binary: citra biner uint8, 1 = nilai dB di atas ambang, 0 = lainnya.
        Piksel NaN/tidak valid selalu bernilai 0.

    Formula:
        Histogram 256 bin dinormalisasi menjadi ``p``. Untuk setiap kandidat
        ambang, probabilitas kumulatif ``omega`` dan momen kumulatif ``mu``
        dihitung, lalu varians antarkelas::

            sigma_b^2 = (mu_total * omega - mu)^2 / (omega * (1 - omega))

        Ambang terpilih adalah pusat bin yang memaksimalkan ``sigma_b^2``.
        Pembagian dengan nol diabaikan dengan ``np.errstate`` dan nilai tak
        hingga diganti ``-inf``.
    """
    image = np.asarray(image, dtype=np.float64)
    if image.ndim != 2:
        raise ValueError("segment_otsu membutuhkan citra 2D.")

    db, valid = _to_db(image)
    if not np.any(valid):
        return np.zeros(image.shape, dtype=np.uint8)

    if threshold is None:
        threshold = otsu_threshold(image)

    binary = valid & (db > float(threshold))
    return binary.astype(np.uint8)
