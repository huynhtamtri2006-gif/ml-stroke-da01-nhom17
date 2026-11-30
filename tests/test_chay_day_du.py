"""Cấu hình đủ, inner train-only, checkpoint kiểm toán và chạy tiếp không fit lại."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from data.chia_du_lieu import tao_manifest
from data.tien_xu_ly import BoTienXuLy
from experiments.chia_fold import tao_manifest_cv, luu_manifest_cv, nap_cac_fold
from experiments.chay_day_du import danh_sach_cau_hinh, chay_day_du


class ChayDayDuTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.csv, self.split, self.cv = [self.root / n for n in ("data.csv", "split.json", "cv.json")]
        self.bang = pd.DataFrame({
            "id": range(100), "gender": ["Female"]*100, "age": np.arange(100) % 70 + 10.,
            "hypertension": [0]*100, "heart_disease": [0]*100, "ever_married": ["Yes"]*100,
            "work_type": ["Private"]*100, "Residence_type": ["Urban"]*100,
            "avg_glucose_level": [90.]*100, "bmi": [20., None, 30., 25.]*25,
            "smoking_status": ["Unknown"]*100, "stroke": [0]*80 + [1]*20,
        })
        self.bang.to_csv(self.csv, index=False)
        self.holdout = tao_manifest(self.csv)
        self.split.write_text(json.dumps(self.holdout), encoding="utf-8")
        luu_manifest_cv(tao_manifest_cv(self.csv, self.split), self.cv)
        self.fold = nap_cac_fold(self.csv, self.split, self.cv)[0]
        # Runner thật, giảm cấu hình để các kiểm thử rò rỉ/resume không chạy cả quét k.
        configs = danh_sach_cau_hinh(21)
        self.subset = [c for c in configs if c["config_id"] in
                       ("always_negative", "weighted_lr_full", "pca_k02", "pca_var90", "lda_1d")]

    def run_cv(self, folder="out", so_fold=1):
        with patch("experiments.chay_day_du.danh_sach_cau_hinh", return_value=self.subset):
            return chay_day_du(self.csv, self.split, self.cv, so_fold=so_fold, thu_muc=self.root / folder)

    def test_danh_sach_du_29_cau_hinh_bat_buoc(self):
        configs = danh_sach_cau_hinh(21)
        self.assertEqual(len(configs), 29)
        self.assertEqual(len({c["config_id"] for c in configs}), 29)
        self.assertEqual([c["k"] for c in configs if "k" in c], list(range(2, 22)))
        self.assertEqual({c["variance_target"] for c in configs if "variance_target" in c}, {.8, .9, .95})
        self.assertIn("lda_1d", [c["config_id"] for c in configs])

    def test_mot_fold_checkpoint_resume_khong_fit_va_counts_thieu(self):
        before = [p.read_bytes() for p in (self.csv, self.split, self.cv)]
        state = self.run_cv()
        self.assertFalse(state["complete"])
        self.assertEqual(state["records_completed"], 5)
        self.assertEqual(state["records_expected"], 125)
        folder = self.root / "out"
        saved = (folder / "folds" / "r01_f01.csv").read_bytes()
        with patch.object(BoTienXuLy, "fit", side_effect=AssertionError("Không được fit khi resume")):
            self.assertEqual(self.run_cv(), state)
        self.assertEqual(saved, (folder / "folds" / "r01_f01.csv").read_bytes())
        self.assertEqual(before, [p.read_bytes() for p in (self.csv, self.split, self.cv)])
        data = pd.read_csv(folder / "folds" / "r01_f01.csv")
        self.assertEqual(len(data), 5*16)
        self.assertFalse(set(data.csv_row_position) & set(self.holdout["test_indices"]))

    def test_inner_fit_dung_train_va_projection_khong_nhin_evaluation(self):
        seen = []
        original = BoTienXuLy.fit

        def track(bo, X):
            seen.append(X.index.tolist())
            return original(bo, X)

        with patch.object(BoTienXuLy, "fit", track):
            self.run_cv()
        report = json.loads((self.root / "out" / "folds" / "r01_f01.json").read_text(encoding="utf-8"))
        self.assertEqual(seen, [r["train_indices"] for r in report["inner_splits"]] + [self.fold["train_indices"]])
        for inner in report["inner_splits"]:
            self.assertFalse(set(inner["train_indices"]) & set(inner["validation_indices"]))
            self.assertEqual(set(inner["train_indices"] + inner["validation_indices"]), set(self.fold["train_indices"]))
        # Đổi evaluation/test, giữ nguyên nhãn/chỉ số; chỉ cập nhật hash nguồn.
        self.bang.loc[self.fold["evaluation_indices"] + self.holdout["test_indices"], ["age", "bmi"]] = 999.
        self.bang.to_csv(self.csv, index=False)
        import hashlib
        self.holdout["source_sha256"] = hashlib.sha256(self.csv.read_bytes()).hexdigest()
        self.split.write_text(json.dumps(self.holdout), encoding="utf-8")
        self.cv.unlink()  # Chỉ file tạm của fixture.
        luu_manifest_cv(tao_manifest_cv(self.csv, self.split), self.cv)
        self.run_cv(folder="changed")
        changed = json.loads((self.root / "changed" / "folds" / "r01_f01.json").read_text(encoding="utf-8"))
        self.assertEqual(report["tuning"], changed["tuning"])
        self.assertEqual([r["selected_params_json"] for r in report["metrics"]],
                         [r["selected_params_json"] for r in changed["metrics"]])

    def test_checkpoint_sua_va_identity_khac_bi_chan(self):
        self.run_cv()
        folder = self.root / "out"
        path = folder / "folds" / "r01_f01.csv"
        data = path.read_bytes()
        path.write_bytes(data + b"\n")
        with self.assertRaisesRegex(ValueError, "Checkpoint"):
            self.run_cv()
        path.write_bytes(data)
        identity = folder / "identity.json"
        p = json.loads(identity.read_text(encoding="utf-8"))
        p["versions"]["numpy"] = "wrong"
        identity.write_text(json.dumps(p), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "khác"):
            self.run_cv()

    def test_tu_choi_hash_sai_truoc_fit_va_so_fold_sai(self):
        for n in (0, 26, True):
            with self.assertRaises(ValueError):
                self.run_cv(so_fold=n)
        p = json.loads(self.cv.read_text(encoding="utf-8"))
        p["source_sha256"] = "wrong"
        self.cv.write_text(json.dumps(p), encoding="utf-8")
        with patch.object(BoTienXuLy, "fit", side_effect=AssertionError("Không được fit")):
            with self.assertRaises(ValueError):
                self.run_cv()


if __name__ == "__main__":
    unittest.main()
