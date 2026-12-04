"""Uji implementasi Otsu pada data sintetis dan pembanding scikit-image."""

import unittest

import numpy as np
from skimage.filters import threshold_otsu

from src.otsu import otsu_threshold, segment_otsu


class TestOtsu(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(42)

    def _dua_kelompok_db(self, shape=(100, 100)):
        n = shape[0] * shape[1] // 2
        low = self.rng.normal(-20.0, 1.0, n)
        high = self.rng.normal(0.0, 1.0, n)
        return np.concatenate([low, high]).reshape(shape)

    def test_ambang_di_antara_dua_kelompok(self):
        db = self._dua_kelompok_db()
        binary = segment_otsu(db)
        self.assertGreater(binary.mean(), 0.45)
        self.assertLess(binary.mean(), 0.55)
        # Kelompok rendah hampir seluruhnya 0 dan kelompok tinggi hampir
        # seluruhnya 1; beberapa piksel di ekor distribusi boleh berbeda.
        self.assertLess(int(binary[:50].sum()), 5)
        self.assertGreater(int(binary[50:].sum()), 100 * 50 - 5)

    def test_sama_dengan_skimage(self):
        db = self._dua_kelompok_db()
        binary = segment_otsu(db)
        # Ambang tidak diekspos oleh API, jadi bandingkan lewat hasil biner
        # pada ambang skimage. Kedua ambang harus menghasilkan label sama.
        expected = db > threshold_otsu(db.ravel())
        self.assertLess(int(np.count_nonzero(binary != expected)), 5)
        self.assertAlmostEqual(otsu_threshold(db), threshold_otsu(db.ravel()), places=6)

    def test_input_linear_setara_db(self):
        db = self._dua_kelompok_db()
        linear = np.where(np.isfinite(db), 10.0 ** (db / 10.0), np.nan)
        from_db = segment_otsu(db)
        from_linear = segment_otsu(linear)
        self.assertLess(int(np.count_nonzero(from_db != from_linear)), 5)

    def test_threshold_manual(self):
        db = self._dua_kelompok_db()
        binary = segment_otsu(db, threshold=-10.0)
        self.assertEqual(int(binary[:50].sum()), 0)
        self.assertEqual(int(binary[50:].sum()), 100 * 50)

    def test_nan_dan_nol_selalu_nol(self):
        db = self._dua_kelompok_db(shape=(10, 10))
        db[0, :] = np.nan
        db[1, :] = 0.0
        binary = segment_otsu(db, threshold=-100.0)
        self.assertEqual(int(binary[0, :].sum()), 0)
        self.assertEqual(int(binary[1, :].sum()), 0)
        self.assertEqual(binary.dtype, np.uint8)

    def test_semua_nan_menghasilkan_nol(self):
        binary = segment_otsu(np.full((20, 20), np.nan))
        self.assertEqual(int(binary.sum()), 0)

    def test_citra_konstan_tidak_error(self):
        binary = segment_otsu(np.ones((20, 20), dtype=np.float64))
        self.assertEqual(binary.shape, (20, 20))

    def test_input_bukan_2d_ditolak(self):
        with self.assertRaises(ValueError):
            segment_otsu(np.ones((2, 2, 2)))


if __name__ == "__main__":
    unittest.main()
