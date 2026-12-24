"""CFAR (Cell Averaging) segmentation for target detection in SAR images.

This implementation uses a Gamma clutter model with a configurable *equivalent
number of looks* (ENL). The local threshold is built from the mean of a training
ring around the pixel under test, so bright targets do not leak into the
background estimate.
"""

import numpy as np
from scipy import ndimage as ndi
from scipy.stats import gamma


def _box_sum(array: np.ndarray, radius: int) -> np.ndarray:
    """Compute the sum of values inside a square box of side (2 * radius + 1).

    ``uniform_filter`` returns the mean; the sum is obtained by multiplying it
    by the box area. ``constant`` mode with ``cval=0`` is used so that pixels
    outside the image are not counted and do not cause edge
    reflections.
    """
    size = 2 * radius + 1
    return ndi.uniform_filter(array, size=size, mode="constant", cval=0.0) * size ** 2


def segment_cfar(image: np.ndarray, guard_size: int = 10, window_size: int = 42,
                 pfa: float = 1e-6, enl: float = 3.7) -> np.ndarray:
    """Segment bright targets with CA-CFAR on a 2D image.

    Input:
        image: 2D image of linear intensity (not dB). NaN is treated as invalid.
        guard_size: **radius** of the guard box in pixels. The full width of the
            guard box is ``2 * guard_size + 1``. The default of 10 means a
            21 x 21 pixel guard, as proposed in stage 1.
        window_size: **radius** of the training box in pixels. The full width of the
            training box is ``2 * window_size + 1``. The default of 42 means
            85 x 85 pixel training, as proposed in stage 1.
        pfa: target probability of false alarm (0 < pfa < 1).
        enl: equivalent number of looks of the sea clutter. The default of 3.7 was
            estimated in stage 2; it sets the shape of the Gamma distribution.

    Output:
        binary: uint8 binary image, 1 = target, 0 = background/invalid.

    Formula:
        For every pixel, the training ring mean is computed from the difference
        between the training box sum and the guard box sum::

            mean_ring = (sum_window - sum_guard) / (n_window - n_guard)

        With a Gamma intensity model of mean 1 and shape ``enl``, the CFAR
        threshold for a target false alarm rate ``pfa`` is::

            q = Gamma.ppf(1 - pfa, a=enl, scale=1/enl)
            binary = valid & (image > q * mean_ring)

        Pixels without a valid ring (for example outside the image) are never
        declared targets.

    Note:
        ``guard_size`` and ``window_size`` are radii, not full widths.
        Values must satisfy ``window_size > guard_size >= 0``.
    """
    if not 0.0 < pfa < 1.0:
        raise ValueError("pfa must be between 0 and 1 (exclusive).")
    if enl <= 0:
        raise ValueError("enl must be greater than 0.")
    if guard_size < 0:
        raise ValueError("guard_size must not be negative.")
    if window_size <= guard_size:
        raise ValueError("window_size must be greater than guard_size.")

    image = np.asarray(image, dtype=np.float64)
    if image.ndim != 2:
        raise ValueError("segment_cfar requires a 2D image.")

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
