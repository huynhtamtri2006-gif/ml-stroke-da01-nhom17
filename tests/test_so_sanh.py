"""Mean/std đúng nghiệm tay; từ chối cohort/fold sai; kiểm tra score thật offline không fit."""

from contextlib import ExitStack
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import numpy as np
import pandas as pd

from analysis.so_sanh import KET_QUA, FILES, METRICS, ROOT, doc_json, sha, tong_hop, tao_so_sanh


class SoSanhTest(unittest.TestCase):
    def setUp(self):
        self.folds = [f"fold{i}" for i in range(25)]
        self.table = pd.DataFrame([{"config_id": "one", "fold_id": f, "projection": "full",
                                   "threshold": .5, "n_test_used": 0, "n_features_model": 21,
                                   **{m: i/24 for m in METRICS}} for i, f in enumerate(self.folds)])

    def test_nghiem_tay_mean_sample_std_khong_phai_standard_error(self):
        rows, csv = tong_hop(self.table, ["one"], self.folds)
        # 0,1,...,24 chia 24: mean=1/2, sample variance=25*26/(12*24**2).
        expected_std = (25*26/(12*24**2))**.5
        self.assertAlmostEqual(rows[0]["metrics"]["f1"]["mean"], .5)
        self.assertAlmostEqual(rows[0]["metrics"]["f1"]["std"], expected_std)
        self.assertAlmostEqual(csv.f1_std.iloc[0], expected_std)

    def test_chan_thieu_trung_fold_khac_cohort_va_gia_tri_sai(self):
        variants = [self.table.iloc[:-1], pd.concat([self.table, self.table.iloc[:1]])]
        mixed = self.table.copy()
        mixed["evaluation_cohort"] = ["one"]*24 + ["two"]
        variants.append(mixed)
        for column, value in (("f1", float("nan")), ("recall", 1.1), ("n_test_used", 1), ("threshold", .4), ("fold_id", "wrong")):
            bad = self.table.copy()
            bad.loc[0, column] = value
            variants.append(bad)
        for i, table in enumerate(variants):
            with self.subTest(case=i), self.assertRaises(ValueError):
                tong_hop(table, ["one"], self.folds)

    def test_tong_hop_that_chi_doc_checkpoint_khong_fit_khong_sua_nguon(self):
        sources = [ROOT/p for p in ("results/experiments/full_cv/fold_metrics.csv", "results/bmi_cv/fold_metrics.csv", "data/raw/healthcare-dataset-stroke-data.csv")]
        before = list(map(sha, sources))
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            for target in ("data.bmi.BoTienXuLyBMI.fit", "data.tien_xu_ly.BoTienXuLy.fit", "models.giam_chieu.PCANumpy.fit", "models.logistic.LogisticNumpy.fit"):
                stack.enter_context(patch(target, side_effect=AssertionError("Không được fit")))
            payload = tao_so_sanh(output=Path(tmp))
            self.assertEqual(set(FILES), set(payload["artifact_sha256"]))
            self.assertEqual([len(s["rows"]) for s in payload["scopes"].values()], [29, 8, 6])
            for key, scope in payload["scopes"].items():
                frame = pd.read_csv(Path(tmp)/scope["folds_csv"])
                for r in scope["rows"]:
                    vals = frame.loc[frame.config_id == r["config_id"], "f1"].to_numpy()
                    self.assertAlmostEqual(r["metrics"]["f1"]["std"], np.std(vals, ddof=1))
                if key != "full_cv":
                    self.assertEqual(frame.evaluation_cohort.nunique(), 1)
            for file, expected in payload["artifact_sha256"].items():
                self.assertEqual(sha(Path(tmp)/file), expected)
            common = payload["scopes"]["bmi_common"]["rows"]
            drop = next(r for r in common if r["config_id"] == "bmi_drop_rows_full")
            self.assertEqual(drop["ranges"]["train_positive_removed"], {"min": 21, "max": 27})
        self.assertEqual(before, list(map(sha, sources)))


if __name__ == "__main__":
    unittest.main()
