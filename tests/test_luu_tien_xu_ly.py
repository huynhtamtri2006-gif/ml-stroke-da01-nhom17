"""Kiểm tra round-trip hiện vật tự tạo và phát hiện nhầm dữ liệu/môi trường."""

from pathlib import Path
import tempfile
import unittest

import joblib
import pandas as pd
from pandas.testing import assert_frame_equal

from data.luu_tien_xu_ly import luu_bo_tien_xu_ly, nap_bo_tien_xu_ly
from data.tien_xu_ly import BoTienXuLy


class LuuTienXuLyTest(unittest.TestCase):
    def setUp(self):
        self.train = pd.DataFrame({
            "gender": ["Female", "Male"], "age": [20., 40.],
            "hypertension": [0, 1], "heart_disease": [0, 1],
            "ever_married": ["No", "Yes"], "work_type": ["Private", "Govt_job"],
            "Residence_type": ["Urban", "Rural"], "avg_glucose_level": [90., 110.],
            "bmi": [25., None], "smoking_status": ["Unknown", "smokes"],
        }, index=[5, 8])

    def test_luu_nap_khong_fit_lai_va_giu_nguyen_dau_ra(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bo.joblib"
            bo = BoTienXuLy().fit(self.train)
            luu_bo_tien_xu_ly(bo, path, {"source_sha256": "hash_fixture"})
            moi, metadata = nap_bo_tien_xu_ly(path, source_sha256="hash_fixture")
            self.assertIsNot(moi, bo)
            self.assertEqual(metadata["source_sha256"], "hash_fixture")
            validation = self.train.iloc[[0]].copy()
            validation["age"], validation["gender"] = 100., "Other"
            assert_frame_equal(bo.transform(validation), moi.transform(validation), check_exact=True)
            self.assertEqual(moi.bmi_.trung_vi_, 25.)

    def test_tu_choi_chua_fit_va_nham_du_lieu(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bo.joblib"
            with self.assertRaises(ValueError):
                luu_bo_tien_xu_ly(BoTienXuLy(), path, {"source_sha256": "fixture"})
            self.assertFalse(path.exists())
            luu_bo_tien_xu_ly(BoTienXuLy().fit(self.train), path, {"source_sha256": "fixture"})
            with self.assertRaises(ValueError):
                nap_bo_tien_xu_ly(path, source_sha256="khac")

    def test_tu_choi_phien_ban_khac(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bo.joblib"
            luu_bo_tien_xu_ly(BoTienXuLy().fit(self.train), path, {"source_sha256": "fixture"})
            goi = joblib.load(path)
            goi["versions"]["sklearn"] = "khac"
            joblib.dump(goi, path)
            with self.assertRaises(ValueError):
                nap_bo_tien_xu_ly(path)


if __name__ == "__main__":
    unittest.main()
