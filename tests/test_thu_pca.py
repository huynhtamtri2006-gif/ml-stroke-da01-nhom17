"""Kiểm tra khảo sát PCA giữ riêng test cuối và chọn k tối thiểu theo phương sai."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from data.chia_du_lieu import tao_manifest
from models.thu_pca import so_chieu_can_giu, thu_pca


class ThuPCATest(unittest.TestCase):
    def test_chon_k_nho_nhat_dat_nguong(self):
        for threshold, k in [(.8, 1), (.9, 2), (.95, 2), (1., 3)]:
            self.assertEqual(so_chieu_can_giu([.8, .15, .05], threshold), k)
        with self.assertRaises(ValueError):
            so_chieu_can_giu([.4, .2], .9)

    def test_doi_test_cuoi_khong_doi_pca_va_khong_ghi_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv, split = Path(tmp) / "data.csv", Path(tmp) / "split.json"
            bang = pd.DataFrame({
                "id": range(100), "gender": ["Female"]*100, "age": np.arange(100) % 70 + 10.,
                "hypertension": [0]*100, "heart_disease": [0]*100, "ever_married": ["Yes"]*100,
                "work_type": ["Private"]*100, "Residence_type": ["Urban"]*100,
                "avg_glucose_level": [90.]*100, "bmi": [20., None, 30., 25.]*25,
                "smoking_status": ["Unknown"]*100, "stroke": [0]*80 + [1]*20,
            })
            bang.to_csv(csv, index=False)
            manifest = tao_manifest(csv)
            split.write_text(json.dumps(manifest), encoding="utf-8")
            before = csv.read_bytes()
            a, report = thu_pca(csv, split)
            self.assertEqual(before, csv.read_bytes())
            self.assertEqual(report["n_test_used"], 0)
            self.assertEqual(report["n_train"], 64)
            self.assertEqual(report["n_validation"], 16)
            self.assertFalse(set(report["train_indices"]+report["validation_indices"]) & set(manifest["test_indices"]))
            ratios = np.asarray(report["explained_variance_ratio"])
            for target, entry in report["thresholds"].items():
                k = entry["k"]
                self.assertGreaterEqual(ratios[:k].sum() + 1e-14, float(target))
                if k > 1:
                    self.assertLess(ratios[:k-1].sum(), float(target))
            bang.loc[manifest["test_indices"], ["age", "bmi"]] = 999.
            bang.to_csv(csv, index=False)
            manifest["source_sha256"] = hashlib.sha256(csv.read_bytes()).hexdigest()
            split.write_text(json.dumps(manifest), encoding="utf-8")
            b, _ = thu_pca(csv, split)
            np.testing.assert_array_equal(a.mean_, b.mean_)
            np.testing.assert_array_equal(a.components_, b.components_)
            np.testing.assert_array_equal(a.explained_variance_, b.explained_variance_)


if __name__ == "__main__":
    unittest.main()
