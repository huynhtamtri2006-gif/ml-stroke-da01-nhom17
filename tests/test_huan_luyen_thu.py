"""Kiểm tra dữ liệu test cuối không ảnh hưởng mô hình demo."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from data.chia_du_lieu import tao_manifest
from models.huan_luyen_thu import huan_luyen_thu


class HuanLuyenThuTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.csv, self.split = Path(tmp.name) / "data.csv", Path(tmp.name) / "split.json"
        self.bang = pd.DataFrame({
            "id": range(100), "gender": ["Female"]*100, "age": np.arange(100) % 70 + 10.,
            "hypertension": [0]*100, "heart_disease": [0]*100,
            "ever_married": ["Yes"]*100, "work_type": ["Private"]*100,
            "Residence_type": ["Urban"]*100, "avg_glucose_level": [90.]*100,
            "bmi": [20., None, 30., 25.]*25, "smoking_status": ["Unknown"]*100,
            "stroke": [0]*80 + [1]*20,
        })
        self.bang.to_csv(self.csv, index=False)
        self.manifest = tao_manifest(self.csv)
        self.split.write_text(json.dumps(self.manifest), encoding="utf-8")

    def test_khong_dung_test_cuoi_va_khong_sua_csv(self):
        before = self.csv.read_bytes()
        bo_a, model_a, report = huan_luyen_thu(self.csv, self.split)
        self.assertEqual(before, self.csv.read_bytes())
        self.assertEqual(report["n_test_used"], 0)
        self.assertEqual(report["n_train"], 64)
        self.assertEqual(report["n_validation"], 16)
        self.assertFalse(set(report["train_indices"] + report["validation_indices"])
                         & set(self.manifest["test_indices"]))
        self.assertEqual(sum(report["validation_confusion_at_0_5"].values()), 16)
        self.bang.loc[self.manifest["test_indices"], ["age", "bmi"]] = 999.
        self.bang.to_csv(self.csv, index=False)
        self.manifest["source_sha256"] = hashlib.sha256(self.csv.read_bytes()).hexdigest()
        self.split.write_text(json.dumps(self.manifest), encoding="utf-8")
        bo_b, model_b, _ = huan_luyen_thu(self.csv, self.split)
        np.testing.assert_array_equal(model_a.coef_, model_b.coef_)
        self.assertEqual(model_a.intercept_, model_b.intercept_)
        self.assertEqual(bo_a.bmi_.trung_vi_, bo_b.bmi_.trung_vi_)

    def test_tu_choi_ban_chia_sai_hash(self):
        self.manifest["source_sha256"] = "wrong"
        self.split.write_text(json.dumps(self.manifest), encoding="utf-8")
        with self.assertRaises(ValueError):
            huan_luyen_thu(self.csv, self.split)


if __name__ == "__main__":
    unittest.main()
