"""Kiểm tra fold thực sự là phân hoạch development, giữ riêng test cuối."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from data.chia_du_lieu import tao_manifest
from experiments.chia_fold import (
    tao_manifest_cv, luu_manifest_cv, nap_cac_fold, tom_tat_fold,
)


class ChiaFoldTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.csv, self.split, self.cv = root / "data.csv", root / "holdout.json", root / "cv.json"
        self.bang = pd.DataFrame({
            "id": range(100), "gender": ["Female"]*100, "age": np.arange(100) % 70 + 10.,
            "hypertension": [0]*100, "heart_disease": [0]*100, "ever_married": ["Yes"]*100,
            "work_type": ["Private"]*100, "Residence_type": ["Urban"]*100,
            "avg_glucose_level": [90.]*100, "bmi": [20.]*100,
            "smoking_status": ["Unknown"]*100, "stroke": [0]*80 + [1]*20,
        })
        self.bang.to_csv(self.csv, index=False)
        self.holdout = tao_manifest(self.csv)
        self.split.write_text(json.dumps(self.holdout), encoding="utf-8")

    def test_25_fold_tai_lap_phan_tang_khong_cham_test(self):
        before = self.csv.read_bytes(), self.split.read_bytes()
        manifest = tao_manifest_cv(self.csv, self.split)
        self.assertEqual(manifest, tao_manifest_cv(self.csv, self.split))
        luu_manifest_cv(manifest, self.cv)
        folds = nap_cac_fold(self.csv, self.split, self.cv)
        self.assertEqual(len(folds), 25)
        dev, test = set(self.holdout["development_indices"]), set(self.holdout["test_indices"])
        for repeat in range(5):
            evaluation = []
            for f in folds[repeat*5:(repeat+1)*5]:
                tr, ev = set(f["train_indices"]), set(f["evaluation_indices"])
                self.assertFalse(tr & ev)
                self.assertFalse((tr | ev) & test)
                self.assertEqual(tr | ev, dev)
                self.assertEqual(f["seed"], 20262027 + repeat)
                self.assertEqual(f["train_indices"], [i for i in self.holdout["development_indices"] if i not in ev])
                self.assertIn(int(self.bang.iloc[f["evaluation_indices"]].stroke.sum()), (3, 4))
                evaluation.extend(f["evaluation_indices"])
            self.assertEqual(sorted(evaluation), sorted(dev))
        rows = tom_tat_fold(folds, self.bang.stroke)
        self.assertTrue(all(r["n_train"] == 64 and r["n_evaluation"] == 16 and r["n_test_used"] == 0 for r in rows))
        self.assertEqual(before, (self.csv.read_bytes(), self.split.read_bytes()))

    def test_khong_ghi_de_ban_chia_khac(self):
        manifest = tao_manifest_cv(self.csv, self.split)
        self.assertTrue(luu_manifest_cv(manifest, self.cv))
        before = self.cv.read_bytes()
        self.assertFalse(luu_manifest_cv(manifest, self.cv))
        changed = deepcopy(manifest)
        changed["seeds"][0] += 1
        with self.assertRaises(ValueError):
            luu_manifest_cv(changed, self.cv)
        self.assertEqual(before, self.cv.read_bytes())

    def test_tu_choi_hash_test_trung_chi_so_va_lap_fold(self):
        manifest = tao_manifest_cv(self.csv, self.split)
        bad = []
        a = deepcopy(manifest)
        a["source_sha256"] = "wrong"
        bad.append(a)
        for replacement in (self.holdout["test_indices"][0], True,
                            manifest["folds"][0]["evaluation_indices"][1]):
            a = deepcopy(manifest)
            a["folds"][0]["evaluation_indices"][0] = replacement
            bad.append(a)
        a = deepcopy(manifest)
        a["folds"][1]["evaluation_indices"] = a["folds"][0]["evaluation_indices"].copy()
        bad.append(a)
        for a in bad:
            with self.subTest(case=bad.index(a)):
                self.cv.write_text(json.dumps(a), encoding="utf-8")
                with self.assertRaises(ValueError):
                    nap_cac_fold(self.csv, self.split, self.cv)

    def test_doi_dac_trung_test_cuoi_khong_doi_fold(self):
        a = tao_manifest_cv(self.csv, self.split)
        self.bang.loc[self.holdout["test_indices"], ["age", "bmi"]] = 999.
        self.bang.to_csv(self.csv, index=False)
        self.holdout["source_sha256"] = hashlib.sha256(self.csv.read_bytes()).hexdigest()
        self.split.write_text(json.dumps(self.holdout), encoding="utf-8")
        b = tao_manifest_cv(self.csv, self.split)
        self.assertNotEqual(a["source_sha256"], b["source_sha256"])
        self.assertEqual(a["folds"], b["folds"])


if __name__ == "__main__":
    unittest.main()
