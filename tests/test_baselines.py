"""Baseline và pilot inner tuning: cùng fold, đúng score, không học evaluation."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from data.chia_du_lieu import tao_manifest
from data.tien_xu_ly import BoTienXuLy
from experiments.baseline_pilot import chay_pilot, luu_ket_qua
from experiments.chia_fold import tao_manifest_cv, luu_manifest_cv, nap_cac_fold
from models.baselines import fit_baseline, diem_lop_1
from models.logistic import LogisticNumpy
from models.metrics import danh_gia_nhi_phan


class BaselinesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.csv, self.split, self.cv = [self.root / name for name in ("data.csv", "split.json", "cv.json")]
        self.bang = pd.DataFrame({
            "id": range(100), "gender": ["Female"]*100, "age": np.arange(100) % 70 + 10.,
            "hypertension": [0]*100, "heart_disease": [0]*100, "ever_married": ["Yes"]*100,
            "work_type": ["Private"]*100, "Residence_type": ["Urban"]*100,
            "avg_glucose_level": [90.]*100, "bmi": [20., None, 30., 25.]*25,
            "smoking_status": ["Unknown"]*100, "stroke": [0]*80 + [1]*20,
        })
        self.bang.to_csv(self.csv, index=False)
        self.holdout = tao_manifest(self.csv)
        self.refresh()
        self.fold = nap_cac_fold(self.csv, self.split, self.cv)[0]

    def refresh(self):
        self.bang.to_csv(self.csv, index=False)
        self.holdout["source_sha256"] = hashlib.sha256(self.csv.read_bytes()).hexdigest()
        self.split.write_text(json.dumps(self.holdout), encoding="utf-8")
        # File CV tạm của fixture; tạo lại với hash mới, chỉ số chỉ phụ thuộc nhãn.
        if self.cv.exists():
            self.cv.unlink()
        luu_manifest_cv(tao_manifest_cv(self.csv, self.split), self.cv)

    def run_pilot(self):
        return chay_pilot(self.csv, self.split, self.cv)

    def test_toan_am_score_zero_pr_auc_khac_ap(self):
        X, y = np.arange(40).reshape(20, 2), np.array([0]*16 + [1]*4)
        model, _ = fit_baseline("always_negative", X, y, {}, 1)
        scores = diem_lop_1(model, X)
        np.testing.assert_array_equal(scores, np.zeros(20))
        r = danh_gia_nhi_phan(y, scores)
        self.assertEqual((r["tp"], r["fp"], r["tn"], r["fn"]), (0, 0, 16, 4))
        self.assertEqual(r["f1"], 0)
        self.assertAlmostEqual(r["pr_auc_trapezoid"], .6)
        self.assertAlmostEqual(r["average_precision"], .2)

    def test_sklearn_C_khop_objective_numpy_balanced(self):
        rng = np.random.default_rng(13)
        X, y = rng.normal(size=(80, 4)), np.array([0]*60 + [1]*20)
        model, config = fit_baseline("logistic_sklearn_balanced", X, y, {"l2": .1}, 1)
        numpy_model = LogisticNumpy(l2=.1, class_weight="balanced", tol=1e-8, max_iter=20000).fit(X, y)
        self.assertTrue(numpy_model.converged_)
        self.assertAlmostEqual(config["C"], 1/(.1*80))
        self.assertLess(np.mean(np.abs(diem_lop_1(model, X) - numpy_model.predict_proba(X)[:, 1])), 1e-3)

    def test_pilot_du_4_model_metrics_khop_va_inner_chi_o_train(self):
        before = [p.read_bytes() for p in (self.csv, self.split, self.cv)]
        report, predictions = self.run_pilot()
        self.assertEqual(len(report["metrics"]), 4)
        self.assertEqual(len(report["tuning"]), 9)
        for candidate in report["tuning"]:
            self.assertEqual(len(candidate["inner_scores"]), 3)
        self.assertEqual(len(predictions), 4*16)
        train = report["train_indices"]
        covered = []
        for inner in report["inner_indices_local_to_outer_train"]:
            tr, va = set(inner["train_positions"]), set(inner["validation_positions"])
            self.assertFalse(tr & va)
            self.assertEqual(tr | va, set(range(len(train))))
            covered += list(va)
        self.assertEqual(sorted(covered), list(range(len(train))))
        for row in report["metrics"]:
            block = [p for p in predictions if p["model_id"] == row["model_id"]]
            self.assertEqual([p["csv_row_position"] for p in block], report["evaluation_indices"])
            for k, value in danh_gia_nhi_phan([p["y_true"] for p in block], [p["score"] for p in block]).items():
                self.assertEqual(row[k], value)
        self.assertEqual(report["n_test_used"], 0)
        self.assertEqual(before, [p.read_bytes() for p in (self.csv, self.split, self.cv)])
        luu_ket_qua(report, predictions, self.root / "out")
        self.assertEqual(len(pd.read_csv(self.root / "out" / "predictions.csv")), 64)

    def test_doi_evaluation_test_khong_doi_tham_so_chon(self):
        a, _ = self.run_pilot()
        rows = self.fold["evaluation_indices"] + self.holdout["test_indices"]
        self.bang.loc[rows, ["age", "bmi", "avg_glucose_level"]] = 999.
        self.refresh()
        b, _ = self.run_pilot()
        self.assertEqual(a["train_indices"], b["train_indices"])
        self.assertEqual(a["tuning"], b["tuning"])
        self.assertEqual(a["bmi_median_outer_train"], b["bmi_median_outer_train"])
        self.assertEqual([r["selected_params"] for r in a["metrics"]], [r["selected_params"] for r in b["metrics"]])

    def test_fit_tien_xu_ly_inner_khong_nhin_outer_evaluation(self):
        seen = []
        original = BoTienXuLy.fit

        def track(bo, X):
            seen.append(X.index.tolist())
            return original(bo, X)

        with patch.object(BoTienXuLy, "fit", track):
            report, _ = self.run_pilot()
        self.assertEqual(len(seen), 4)
        for observed, inner in zip(seen[:3], report["inner_indices_local_to_outer_train"]):
            self.assertEqual(observed, [report["train_indices"][i] for i in inner["train_positions"]])
        self.assertEqual(seen[-1], report["train_indices"])

    def test_hash_sai_chan_truoc_fit_va_model_sai_bao_loi(self):
        cv = json.loads(self.cv.read_text(encoding="utf-8"))
        cv["source_sha256"] = "wrong"
        self.cv.write_text(json.dumps(cv), encoding="utf-8")
        with patch.object(BoTienXuLy, "fit", side_effect=AssertionError("Không được fit")):
            with self.assertRaises(ValueError):
                self.run_pilot()
        X, y = np.ones((6, 2)), np.array([0, 0, 0, 1, 1, 1])
        with self.assertRaises(ValueError):
            fit_baseline("bad_model", X, y, {}, 1)
        with self.assertRaises(ValueError):
            fit_baseline("logistic_sklearn_balanced", X, y, {"l2": 0}, 1)


if __name__ == "__main__":
    unittest.main()
