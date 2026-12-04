"""Segmentasi CFAR (Cell Averaging) untuk deteksi target pada citra SAR.

Implementasi ini memakai model clutter Gamma dengan *equivalent number of
looks* (ENL) yang dapat diatur. Ambang lokal dibangun dari rerata cincin
training di sekitar piksel uji, sehingga target terang tidak ikut masuk ke
estimasi latar.
"""

import numpy as np
from scipy import ndimage as ndi
from scipy.stats import gamma


def _box_sum(array: np.ndarray, radius: int) -> np.ndarray:
    """Menghitung jumlah nilai dalam kotak (2 * radius + 1) persegi.

    ``uniform_filter`` mengembalikan rerata; jumlah diperoleh dengan
    mengalikannya dengan luas kotak. Mode ``constant`` dengan ``cval=0``
    dipakai agar piksel di luar citra tidak ikut terhitung dan tidak
    menghasilkan pantulan tepi.
    """
    size = 2 * radius + 1
    return ndi.uniform_filter(array, size=size, mode="constant", cval=0.0) * size ** 2


def segment_cfar(image: np.ndarray, guard_size: int = 10, window_size: int = 42,
                 pfa: float = 1e-6, enl: float = 3.7) -> np.ndarray:
    """Mensegmentasi target terang dengan CA-CFAR pada citra 2D.

    Input:
        image: citra 2D intensitas linear (bukan dB). NaN dianggap tidak valid.
        guard_size: **radius** kotak pelindung dalam piksel. Lebar penuh kotak
            guard adalah ``2 * guard_size + 1``. Default 10 berarti guard
            21 x 21 piksel, sesuai usulan tahap 1.
        window_size: **radius** kotak training dalam piksel. Lebar penuh kotak
            training adalah ``2 * window_size + 1``. Default 42 berarti
            training 85 x 85 piksel, sesuai usulan tahap 1.
        pfa: probabilitas false alarm yang ditargetkan (0 < pfa < 1).
        enl: equivalent number of looks clutter laut. Default 3,7 adalah hasil
            estimasi tahap 2; nilai ini menentukan bentuk distribusi Gamma.

    Output:
        binary: citra biner uint8, 1 = target, 0 = latar/tidak valid.

    Formula:
        Untuk setiap piksel, rerata cincin training dihitung dari selisih
        jumlah kotak training dan kotak guard::

            mean_ring = (sum_window - sum_guard) / (n_window - n_guard)

        Dengan model intensitas Gamma bermean 1 dan shape ``enl``, ambang
        CFAR untuk target false alarm ``pfa`` adalah::

            q = Gamma.ppf(1 - pfa, a=enl, scale=1/enl)
            binary = valid & (image > q * mean_ring)

        Piksel yang bukan bagian dari cincin valid (misalnya di luar citra)
        tidak pernah dinyatakan sebagai target.

    Catatan:
        Parameter ``guard_size`` dan ``window_size`` adalah radius, bukan
        lebar penuh. Nilai harus memenuhi ``window_size > guard_size >= 0``.
    """
    if not 0.0 < pfa < 1.0:
        raise ValueError("pfa harus berada di antara 0 dan 1 (eksklusif).")
    if enl <= 0:
        raise ValueError("enl harus lebih besar dari 0.")
    if guard_size < 0:
        raise ValueError("guard_size tidak boleh negatif.")
    if window_size <= guard_size:
        raise ValueError("window_size harus lebih besar dari guard_size.")

    image = np.asarray(image, dtype=np.float64)
    if image.ndim != 2:
        raise ValueError("segment_cfar membutuhkan citra 2D.")

    valid = np.isfinite(image)
    image = np.where(valid, image, 0.0)

    sum_window = _box_sum(image, window_size)
    sum_guard = _box_sum(image, guard_size)
    n_window = _box_sum(valid.astype(np.float64), window_size)
    n_guard = _box_sum(valid.astype(np.float64), guard_size)

    n_ring = n_window - n_guard
    sum_ring = np.maximum(sum_window - sum_guard, 0.0)
    mean_ring = np.divide(
        sum_ring,
        n_ring,
        out=np.zeros_like(sum_ring),
        where=n_ring > 0,
    )

    q = gamma.ppf(1.0 - pfa, a=enl, scale=1.0 / enl)
    binary = valid & (n_ring > 0) & (image > q * mean_ring)
    return binary.astype(np.uint8)
