"""Tests of the CFAR implementation on synthetic data."""

import time
import unittest

import numpy as np

from src.cfar import segment_cfar


class TestCFAR(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(42)

    def _gamma_noise(self, shape=(1000, 1000), enl=3.7):
        return self.rng.gamma(shape=enl, scale=1.0 / enl, size=shape)

    def test_false_alarm_rate_sesuai_pfa(self):
        noise = self._gamma_noise()
        binary = segment_cfar(noise, guard_size=10, window_size=42,
                              pfa=1e-3, enl=3.7)
        fraction = float(binary.mean())
        # The theoretical value is 1e-3; local estimation and the finite sample
        # make it vary, but it must stay in the same order of magnitude.
        self.assertGreater(fraction, 3e-4)
        self.assertLess(fraction, 3e-3)

    def test_tiga_target_5x5_terdeteksi(self):
        noise = self._gamma_noise()
        targets = [(200, 200), (500, 700), (800, 300)]
        for row, col in targets:
            noise[row:row + 5, col:col + 5] = 50.0

        binary = segment_cfar(noise, guard_size=10, window_size=42,
                              pfa=1e-3, enl=3.7)
        for row, col in targets:
            self.assertEqual(int(binary[row:row + 5, col:col + 5].sum()), 25)

    def test_nan_diabaikan(self):
        noise = self._gamma_noise(shape=(200, 200))
        noise[:20, :20] = np.nan
        binary = segment_cfar(noise, guard_size=5, window_size=21,
                              pfa=1e-3, enl=3.7)
        self.assertEqual(int(binary[:20, :20].sum()), 0)
        self.assertEqual(binary.dtype, np.uint8)

    def test_semua_nan_menghasilkan_nol(self):
        binary = segment_cfar(np.full((50, 50), np.nan), guard_size=3,
                              window_size=11, pfa=1e-3, enl=3.7)
        self.assertEqual(int(binary.sum()), 0)

    def test_nol_tidak_pernah_terdeteksi(self):
        image = np.zeros((100, 100), dtype=np.float64)
        binary = segment_cfar(image, guard_size=3, window_size=11,
                              pfa=1e-3, enl=3.7)
        self.assertEqual(int(binary.sum()), 0)

    def test_parameter_tidak_valid(self):
        image = np.ones((20, 20), dtype=np.float64)
        with self.assertRaises(ValueError):
            segment_cfar(image, pfa=0.0)
        with self.assertRaises(ValueError):
            segment_cfar(image, pfa=1.0)
        with self.assertRaises(ValueError):
            segment_cfar(image, enl=0.0)
        with self.assertRaises(ValueError):
            segment_cfar(image, guard_size=10, window_size=10)

    def test_kecepatan_2000x2000(self):
        noise = self._gamma_noise(shape=(2000, 2000))
        start = time.perf_counter()
        segment_cfar(noise, guard_size=10, window_size=42,
                     pfa=1e-3, enl=3.7)
        elapsed = time.perf_counter() - start
        # Assignment target: about 1 second. The limit is loose so the test does
        # not fail on slower machines.
        self.assertLess(elapsed, 5.0)


if __name__ == "__main__":
    unittest.main()
