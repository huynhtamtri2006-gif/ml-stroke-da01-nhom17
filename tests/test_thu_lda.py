"""Chứng minh đặc trưng test cuối không ảnh hưởng hướng LDA demo."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from data.chia_du_lieu import tao_manifest
from models.thu_lda import thu_lda


class ThuLDATest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.csv, self.split = Path(tmp.name) / "data.csv", Path(tmp.name) / "split.json"
        self.bang = pd.DataFrame({
            "id": range(100), "gender": ["Female"]*100, "age": np.arange(100) % 70 + 10.,
            "hypertension": [0]*100, "heart_disease": [0]*100, "ever_married": ["Yes"]*100,
            "work_type": ["Private"]*100, "Residence_type": ["Urban"]*100,
            "avg_glucose_level": [90.]*100, "bmi": [20., None, 30., 25.]*25,
            "smoking_status": ["Unknown"]*100, "stroke": [0]*80 + [1]*20,
        })
        self.bang.to_csv(self.csv, index=False)
        self.manifest = tao_manifest(self.csv)
        self.split.write_text(json.dumps(self.manifest), encoding="utf-8")

    def test_khong_dung_test_cuoi_giu_huong_va_khong_doi_csv(self):
        before = self.csv.read_bytes()
        a, report, rows_a = thu_lda(self.csv, self.split)
        self.assertEqual(self.csv.read_bytes(), before)
        self.assertEqual(report["n_test_used"], 0)
        self.assertEqual(report["train_shape_after_lda"], [64, 1])
        self.assertEqual(report["validation_shape_after_lda"], [16, 1])
        self.assertEqual(len(rows_a), 80)
        self.assertFalse(set(rows_a["csv_row_position"]) & set(self.manifest["test_indices"]))
        self.assertTrue(np.isfinite(rows_a["LD1"]).all())
        self.bang.loc[self.manifest["test_indices"], ["age", "bmi"]] = 999.
        self.bang.to_csv(self.csv, index=False)
        self.manifest["source_sha256"] = hashlib.sha256(self.csv.read_bytes()).hexdigest()
        self.split.write_text(json.dumps(self.manifest), encoding="utf-8")
        b, _, rows_b = thu_lda(self.csv, self.split)
        np.testing.assert_array_equal(a.mean_, b.mean_)
        np.testing.assert_array_equal(a.components_, b.components_)
        pd.testing.assert_frame_equal(rows_a, rows_b)

    def test_tu_choi_hash_sai(self):
        self.manifest["source_sha256"] = "wrong"
        self.split.write_text(json.dumps(self.manifest), encoding="utf-8")
        with self.assertRaises(ValueError):
            thu_lda(self.csv, self.split)


if __name__ == "__main__":
    unittest.main()
