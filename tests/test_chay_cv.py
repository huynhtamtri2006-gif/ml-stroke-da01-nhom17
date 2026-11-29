"""Kiểm tra runner không học từ evaluation/test và không giả kết quả CV đủ."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import warnings

import numpy as np
import pandas as pd

from data.chia_du_lieu import tao_manifest
from data.tien_xu_ly import BoTienXuLy
from experiments.chia_fold import tao_manifest_cv, luu_manifest_cv, nap_cac_fold
from experiments.chay import chay_fold, luu_ket_qua
from models.logistic import LogisticNumpy
from models.metrics import danh_gia_nhi_phan


class ChayCVTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.csv, self.split, self.cv = [self.root / name for name in ("data.csv", "holdout.json", "cv.json")]
        self.bang = pd.DataFrame({
            "id": range(100), "gender": ["Female"]*100, "age": np.arange(100) % 70 + 10.,
            "hypertension": [0]*100, "heart_disease": [0]*100, "ever_married": ["Yes"]*100,
            "work_type": ["Private"]*100, "Residence_type": ["Urban"]*100,
            "avg_glucose_level": [90.]*100, "bmi": [20., 25., 30., None]*25,
            "smoking_status": ["Unknown"]*100, "stroke": [0]*80 + [1]*20,
        })
        self.bang.to_csv(self.csv, index=False)
        self.holdout = tao_manifest(self.csv)
        self.split.write_text(json.dumps(self.holdout), encoding="utf-8")
        luu_manifest_cv(tao_manifest_cv(self.csv, self.split), self.cv)
        self.folds = nap_cac_fold(self.csv, self.split, self.cv)

    def run_cv(self, n=1):
        return chay_fold(self.csv, self.split, self.cv, so_fold=n)

    def test_mot_fold_metrics_khop_du_doan_va_khong_doi_nguon(self):
        before = [p.read_bytes() for p in (self.csv, self.split, self.cv)]
        report, predictions = self.run_cv()
        self.assertFalse(report["complete_25_folds"])
        self.assertEqual(report["summary"], {})
        self.assertEqual(report["n_test_used"], 0)
        self.assertEqual([p["csv_row_position"] for p in predictions], self.folds[0]["evaluation_indices"])
        expected = danh_gia_nhi_phan([p["y_true"] for p in predictions], [p["score"] for p in predictions])
        for k, v in expected.items():
            self.assertEqual(report["folds"][0][k], v)
        self.assertEqual(before, [p.read_bytes() for p in (self.csv, self.split, self.cv)])
        luu_ket_qua(report, predictions, self.root / "out")
        self.assertEqual(json.loads((self.root / "out" / "report.json").read_text(encoding="utf-8")), report)
        self.assertEqual(len(pd.read_csv(self.root / "out" / "predictions.csv")), 16)

    def test_25_fold_fit_moi_chi_tren_train_va_tong_hop_std_mau(self):
        fitted, objects = [], []
        original = BoTienXuLy.fit

        def track(bo, X):
            objects.append(bo)
            fitted.append(X.index.tolist())
            return original(bo, X)

        with patch.object(BoTienXuLy, "fit", track):
            report, predictions = self.run_cv(25)
        self.assertTrue(report["complete_25_folds"])
        self.assertEqual(fitted, [f["train_indices"] for f in self.folds])
        self.assertEqual(len({id(o) for o in objects}), 25)
        self.assertEqual(len(predictions), 80*5)
        values = [r["f1"] for r in report["folds"]]
        self.assertAlmostEqual(report["summary"]["f1"]["mean"], np.mean(values))
        self.assertAlmostEqual(report["summary"]["f1"]["std_ddof1"], np.std(values, ddof=1))

    def test_doi_evaluation_va_test_khong_doi_tham_so_train(self):
        params = []
        original = LogisticNumpy.fit

        def track(model, X, y):
            result = original(model, X, y)
            params.append((model.coef_.copy(), model.intercept_))
            return result

        with patch.object(LogisticNumpy, "fit", track):
            a, _ = self.run_cv()
            altered = self.folds[0]["evaluation_indices"] + self.holdout["test_indices"]
            self.bang.loc[altered, ["age", "bmi", "avg_glucose_level"]] = 999.
            self.bang.to_csv(self.csv, index=False)
            self.holdout["source_sha256"] = hashlib.sha256(self.csv.read_bytes()).hexdigest()
            self.split.write_text(json.dumps(self.holdout), encoding="utf-8")
            self.cv.unlink()  # Chỉ file tạm của fixture; đóng băng lại với hash nguồn mới.
            luu_manifest_cv(tao_manifest_cv(self.csv, self.split), self.cv)
            b, _ = self.run_cv()
        np.testing.assert_array_equal(params[0][0], params[1][0])
        self.assertEqual(params[0][1], params[1][1])
        self.assertEqual(a["folds"][0]["bmi_median_train"], b["folds"][0]["bmi_median_train"])

    def test_tu_choi_hash_sai_so_fold_sai_va_chua_hoi_tu(self):
        for n in (0, 26, True, 1.5):
            with self.assertRaises(ValueError):
                self.run_cv(n)
        old = self.cv.read_bytes()
        cv = json.loads(old)
        cv["source_sha256"] = "wrong"
        self.cv.write_text(json.dumps(cv), encoding="utf-8")
        with patch.object(BoTienXuLy, "fit", side_effect=AssertionError("Không được fit khi hash sai")):
            with self.assertRaises(ValueError):
                self.run_cv()
        self.cv.write_bytes(old)
        with patch("experiments.chay.LOGISTIC_CO_DINH", {"l2": .1, "class_weight": "balanced", "max_iter": 1, "tol": 1e-15}):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                with self.assertRaisesRegex(RuntimeError, "chưa hội tụ"):
                    self.run_cv()


if __name__ == "__main__":
    unittest.main()
