"""DA01-026: exact cost thresholds, train-only fitting and checkpoint resume."""

import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from experiments.du_lieu_thu_hieu_chuan import tao_fixture
from experiments.chia_fold import tao_manifest_cv
from experiments.hieu_chuan_chi_phi import (threshold_scan, select_thresholds, score_costs,
    split_roles, fit_scores, one_fold, validate_checkpoint, csv_bytes, run)
from models.calibration import PAVACalibrator
from data.tien_xu_ly import BoTienXuLy


class CostTest(unittest.TestCase):
    def test_exact_decisions_ties_endpoints_and_cost_tie_break(self):
        for p in (np.array([0., .2, .2, 1., 1.]), np.zeros(5), np.ones(5)):
            y = np.array([0, 1, 0, 1, 0])
            thresholds, tp, fp, tn, fn = threshold_scan(y, p)
            for i, t in enumerate(thresholds):
                pred = p >= t
                self.assertEqual((int(tp[i]), int(fp[i]), int(tn[i]), int(fn[i])),
                                 (int(sum(pred & (y == 1))), int(sum(pred & (y == 0))),
                                  int(sum(~pred & (y == 0))), int(sum(~pred & (y == 1)))))
            for row in select_thresholds(y, p):
                costs = fp + row["cost_ratio_fn_fp"] * fn
                self.assertEqual(row["selected_threshold"], thresholds[np.flatnonzero(costs == min(costs))[-1]])
        row = select_thresholds([0, 0, 0, 0, 0, 1], [.5]*6, [5])[0]
        self.assertTrue(row["no_alert_policy"])

    def test_unseen_evaluation_scores_match_direct_threshold(self):
        selections = select_thresholds([0, 0, 1, 1], [.1, .5, .7, 1.])
        y, p = np.array([1, 0, 0, 1]), np.array([0., .2, .8, 1.])
        for row in score_costs(y, p, selections):
            predicted = p >= row["selected_threshold"]
            fp, fn = sum(predicted & (y == 0)), sum(~predicted & (y == 1))
            self.assertEqual(row["evaluation_cost"], (fp+row["cost_ratio_fn_fp"]*fn)/4)
        for invalid in ([True], [4], [101], [5.5]):
            with self.assertRaises(ValueError):
                select_thresholds(y, p, invalid)
        with self.assertRaises(ValueError):
            select_thresholds(y, [np.nan]*4)


class StudyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.limits = threadpool_limits(limits=1)
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.csv, cls.split, cls.X, cls.y, _ = tao_fixture(cls.root)
        cls.cv = cls.root/"cv.json"
        manifest = tao_manifest_cv(cls.csv, cls.split)
        cls.cv.write_text(json.dumps(manifest), encoding="utf-8")
        evaluation = manifest["folds"][0]["evaluation_indices"]
        cls.fold = {**manifest["folds"][0], "train_indices": [i for i in manifest["development_indices"] if i not in set(evaluation)]}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        cls.limits.restore_original_limits()

    def test_roles_disjoint_cover_train_and_exclude_final_test(self):
        roles = split_roles(self.fold, self.y)
        train = sum([roles[r] for r in ("model_fit", "calibration", "threshold_validation")], [])
        self.assertEqual(len(train), len(set(train)))
        self.assertEqual(set(train), set(self.fold["train_indices"]))
        self.assertFalse(set(train) & set(roles["evaluation"]))
        self.assertFalse(set(train+roles["evaluation"]) & set(json.loads(self.split.read_bytes())["test_indices"]))

    def test_fit_spies_and_perturb_held_out_labels_features(self):
        roles = split_roles(self.fold, self.y)
        seen, cal = [], []
        original_bo, original_pava = BoTienXuLy.fit, PAVACalibrator.fit
        def bo_fit(obj, X):
            seen.append(X.index.tolist())
            return original_bo(obj, X)
        def pava_fit(obj, scores, labels, *args, **kwargs):
            cal.append(np.asarray(labels).copy())
            return original_pava(obj, scores, labels, *args, **kwargs)
        with patch.object(BoTienXuLy, "fit", bo_fit), patch.object(PAVACalibrator, "fit", pava_fit):
            original = list(fit_scores(self.X, self.y, roles, (2, 9, 21)))
        self.assertEqual(seen, [roles["model_fit"]])
        self.assertEqual(len(cal), 5)
        for labels in cal:
            np.testing.assert_array_equal(labels, self.y.iloc[roles["calibration"]])
        X, y = self.X.copy(), self.y.copy()
        untouched = roles["threshold_validation"] + roles["evaluation"] + json.loads(self.split.read_bytes())["test_indices"]
        X.loc[untouched, "age"] = 20
        y.loc[untouched] = 1-y.loc[untouched]
        changed = list(fit_scores(X, y, roles, (2, 9, 21)))
        for (a, scores_a), (b, scores_b) in zip(original, changed):
            self.assertEqual(a["pava"], b["pava"])
            np.testing.assert_array_equal(scores_a["none"]["calibration"], scores_b["none"]["calibration"])

    def test_checkpoint_recompute_and_reject_tampering(self):
        report, rows = one_fold(self.X, self.y, self.fold, (2, 9, 21))
        predictions = pd.read_csv(io.BytesIO(csv_bytes(rows)), converters={"score": float})
        validate_checkpoint(report, predictions, self.fold, self.y, (2, 9, 21))
        self.assertEqual(len(report["metrics"]), 10)
        for group, key, value in (("metrics", "brier", 99), ("thresholds", "selected_threshold", .99),
                                   ("reliability", "n", 999), ("metrics", "n_test_used", 1)):
            bad = copy.deepcopy(report)
            bad[group][0][key] = value
            with self.assertRaises(ValueError):
                validate_checkpoint(bad, predictions, self.fold, self.y, (2, 9, 21))

    def test_resume_no_refit_and_hash_rejection(self):
        output = self.root/"study"
        first = run(self.csv, self.split, self.cv, output, 1, (2, 9, 21))
        with patch("experiments.hieu_chuan_chi_phi.one_fold", side_effect=AssertionError("must not refit")):
            second = run(self.csv, self.split, self.cv, output, 1, (2, 9, 21))
        pd.testing.assert_frame_equal(first, second)
        self.assertFalse(json.loads((output/"status.json").read_bytes())["complete"])
        pred = output/"folds"/"r01_f01.csv"
        pred.write_bytes(pred.read_bytes()+b"\n")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            run(self.csv, self.split, self.cv, output, 1, (2, 9, 21))
        with self.assertRaises(ValueError):
            run(self.csv, self.split, self.cv, output, 1, (2, 3, 21))


if __name__ == "__main__":
    unittest.main()
