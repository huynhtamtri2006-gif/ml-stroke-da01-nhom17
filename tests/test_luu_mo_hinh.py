"""Kiểm tra lưu/nạp giữ xác suất, không fit lại và chặn hiện vật sai."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from data.chia_du_lieu import tao_manifest
from data.nap import nap_du_lieu
from data.tien_xu_ly import BoTienXuLy
from models.huan_luyen_thu import huan_luyen_thu
from models.logistic import LogisticNumpy
from models.luu_mo_hinh import luu_goi, nap_goi


class LuuMoHinhTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.csv, self.split, self.folder = root / "data.csv", root / "split.json", root / "model"
        pd.DataFrame({
            "id": range(100), "gender": ["Female"]*100, "age": np.arange(100) % 70 + 10.,
            "hypertension": [0]*100, "heart_disease": [0]*100, "ever_married": ["Yes"]*100,
            "work_type": ["Private"]*100, "Residence_type": ["Urban"]*100,
            "avg_glucose_level": [90.]*100, "bmi": [20., None, 30., 25.]*25,
            "smoking_status": ["Unknown"]*100, "stroke": [0]*80 + [1]*20,
        }).to_csv(self.csv, index=False)
        self.manifest = tao_manifest(self.csv)
        self.split.write_text(json.dumps(self.manifest), encoding="utf-8")
        self.bo, self.model, self.report = huan_luyen_thu(self.csv, self.split)
        luu_goi(self.bo, self.model, self.report, self.folder, self.csv, self.split)

    def nap(self):
        return nap_goi(self.folder, self.csv, self.split)

    def test_giu_xac_suat_va_khong_fit_lai(self):
        X, _ = nap_du_lieu(self.csv)
        X = X.iloc[self.report["validation_indices"]]
        expected = self.model.predict_proba(self.bo.transform(X).to_numpy())
        with patch.object(BoTienXuLy, "fit", side_effect=AssertionError("Không fit lại")), \
                patch.object(LogisticNumpy, "fit", side_effect=AssertionError("Không fit lại")):
            bundle, meta = self.nap()
            actual = bundle["model"].predict_proba(bundle["preprocessor"].transform(X).to_numpy())
        np.testing.assert_array_equal(actual, expected)
        self.assertEqual(meta["calibration"], "none")
        self.assertEqual(meta["threshold_source"], "fixed_demo_not_tuned")

    def test_sai_hash_bundle_tu_choi_truoc_joblib_load(self):
        path = self.folder / "bundle.joblib"
        path.write_bytes(path.read_bytes() + b"changed")
        with patch("models.luu_mo_hinh.joblib.load") as loader:
            with self.assertRaisesRegex(ValueError, "Hash bundle"):
                self.nap()
            loader.assert_not_called()

    def test_sai_phien_ban_tu_choi_truoc_joblib_load(self):
        path = self.folder / "manifest.json"
        meta = json.loads(path.read_bytes())
        meta["versions"]["numpy"] = "khac"
        path.write_text(json.dumps(meta), encoding="utf-8")
        with patch("models.luu_mo_hinh.joblib.load") as loader:
            with self.assertRaises(ValueError):
                self.nap()
            loader.assert_not_called()

    def test_chan_test_cuoi_ke_ca_khi_cap_nhat_hash_chi_so(self):
        path = self.folder / "train_indices.json"
        indices = json.loads(path.read_bytes())
        indices[0] = self.manifest["test_indices"][0]
        path.write_text(json.dumps(indices), encoding="utf-8")
        meta_path = self.folder / "manifest.json"
        meta = json.loads(meta_path.read_bytes())
        meta["training_indices_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        meta_path.write_text(json.dumps(meta), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "lẫn test cuối"):
            self.nap()


if __name__ == "__main__":
    unittest.main()
