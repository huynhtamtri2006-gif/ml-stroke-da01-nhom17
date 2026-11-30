"""BMI CV: cùng cohort, counts rõ ràng, inner train-only và resume kiểm toán."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from data.bmi import BoTienXuLyBMI, PHUONG_AN_BMI
from data.chia_du_lieu import tao_manifest
from experiments.chia_fold import tao_manifest_cv, luu_manifest_cv, nap_cac_fold
from experiments.khao_sat_bmi import chay_bmi, COMMON, ALL


class KhaoSatBMITest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.csv, self.split, self.cv = [self.root / p for p in ("data.csv", "split.json", "cv.json")]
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
        if self.cv.exists():
            self.cv.unlink()  # File CV tạm của fixture.
        luu_manifest_cv(tao_manifest_cv(self.csv, self.split), self.cv)

    def run_cv(self, folder="out", n=1):
        return chay_bmi(self.csv, self.split, self.cv, so_fold=n, thu_muc=self.root / folder)

    def report(self, folder="out"):
        return json.loads((self.root / folder / "folds" / "r01_f01.json").read_text(encoding="utf-8"))

    def test_du_14_record_cohort_chung_counts_va_resume_khong_fit(self):
        before = [p.read_bytes() for p in (self.csv, self.split, self.cv)]
        state = self.run_cv()
        self.assertFalse(state["complete"])
        self.assertEqual(state["records_completed"], 14)
        self.assertEqual(state["records_expected"], 350)
        report = self.report()
        data = pd.read_csv(self.root / "out" / "folds" / "r01_f01.csv")
        common_indices = [i for i in self.fold["evaluation_indices"] if pd.notna(self.bang.iloc[i].bmi)]
        for row in report["metrics"]:
            part = data[(data.config_id == row["config_id"]) & (data.evaluation_cohort == row["evaluation_cohort"])]
            expected = common_indices if row["evaluation_cohort"] == COMMON else self.fold["evaluation_indices"]
            self.assertEqual(part.csv_row_position.tolist(), expected)
            self.assertEqual(row["n_evaluation_used"], len(expected))
            self.assertEqual(row["n_evaluation_used"] + row["n_evaluation_excluded"], 16)
            self.assertEqual(row["train_positive_used"] + row["train_positive_removed"], int(self.bang.iloc[self.fold["train_indices"]].stroke.sum()))
            self.assertEqual(row["n_features_after_preprocessing"], 22 if row["bmi_method"] == "median_indicator" else 21)
            if row["bmi_method"] == "drop_rows":
                self.assertEqual(row["evaluation_cohort"], COMMON)
                self.assertGreater(row["n_train_removed"], 0)
            else:
                self.assertEqual(row["n_train_removed"], 0)
        self.assertEqual(sum(r["evaluation_cohort"] == COMMON for r in report["metrics"]), 8)
        self.assertEqual(sum(r["evaluation_cohort"] == ALL for r in report["metrics"]), 6)
        self.assertEqual(before, [p.read_bytes() for p in (self.csv, self.split, self.cv)])
        with patch.object(BoTienXuLyBMI, "fit", side_effect=AssertionError("Resume không được fit")):
            self.assertEqual(state, self.run_cv())

    def test_fit_inner_dung_indices_sau_loc_va_khong_nhin_outer_evaluation(self):
        seen = []
        original = BoTienXuLyBMI.fit

        def track(bo, X):
            seen.append((bo.phuong_an, X.index.tolist()))
            return original(bo, X)

        with patch.object(BoTienXuLyBMI, "fit", track):
            self.run_cv()
        report = self.report()
        expected = []
        for method in PHUONG_AN_BMI:
            for indices in ([r["train_indices"] for r in report["inner_splits"]] + [self.fold["train_indices"]]):
                expected.append((method, [i for i in indices if method != "drop_rows" or pd.notna(self.bang.iloc[i].bmi)]))
        self.assertEqual(seen, expected)
        self.assertEqual(len(seen), 16)
        for _, indices in seen:
            self.assertTrue(set(indices) <= set(self.fold["train_indices"]))

    def test_doi_evaluation_test_khong_doi_tuning_thong_ke_train(self):
        self.run_cv()
        a = self.report()
        indices = self.fold["evaluation_indices"] + self.holdout["test_indices"]
        self.bang.loc[indices, ["age", "bmi"]] = 999.
        self.refresh()
        self.run_cv(folder="changed")
        b = self.report("changed")
        self.assertEqual(a["tuning"], b["tuning"])
        self.assertEqual(a["method_metadata"], b["method_metadata"])
        self.assertEqual([r["selected_l2"] for r in a["metrics"]], [r["selected_l2"] for r in b["metrics"]])

    def test_checkpoint_sua_hoac_identity_khac_bi_chan(self):
        self.run_cv()
        path = self.root / "out" / "folds" / "r01_f01.csv"
        before = path.read_bytes()
        path.write_bytes(before + b"\n")
        with self.assertRaisesRegex(ValueError, "Checkpoint BMI"):
            self.run_cv()
        path.write_bytes(before)
        identity = self.root / "out" / "identity.json"
        payload = json.loads(identity.read_text(encoding="utf-8"))
        payload["age_boundaries"] = [20, 40, 60]
        identity.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "khác"):
            self.run_cv()

    def test_hash_sai_chan_truoc_fit_va_so_fold_sai(self):
        for n in (0, 26, True):
            with self.assertRaises(ValueError):
                self.run_cv(n=n)
        payload = json.loads(self.cv.read_text(encoding="utf-8"))
        payload["source_sha256"] = "wrong"
        self.cv.write_text(json.dumps(payload), encoding="utf-8")
        with patch.object(BoTienXuLyBMI, "fit", side_effect=AssertionError("Không được fit")):
            with self.assertRaises(ValueError):
                self.run_cv()


if __name__ == "__main__":
    unittest.main()
