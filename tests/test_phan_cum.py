"""Nhãn stroke và validation không quyết định PCA/số cụm/tâm cụm."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from analysis.phan_cum import phan_cum, luu_ket_qua
from data.chia_du_lieu import tao_manifest, SEED


class PhanCumTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.csv, self.split, self.demo = [self.root / n for n in ("data.csv", "holdout.json", "demo.json")]
        self.bang = pd.DataFrame({
            "id": range(100), "gender": ["Female"]*100, "age": np.arange(100) % 70 + 10.,
            "hypertension": [0]*100, "heart_disease": [0]*100, "ever_married": ["Yes"]*100,
            "work_type": ["Private"]*100, "Residence_type": ["Urban"]*100,
            "avg_glucose_level": [90.]*100, "bmi": [20., None, 30., 25.]*25,
            "smoking_status": ["Unknown"]*100, "stroke": [0]*80 + [1]*20,
        })
        self.bang.to_csv(self.csv, index=False)
        self.holdout = tao_manifest(self.csv)
        train, val = train_test_split(self.holdout["development_indices"], test_size=.2, random_state=SEED,
                                      stratify=self.bang.iloc[self.holdout["development_indices"]].stroke)
        self.report = {"scope": "pca_variance_on_demo_train_not_model_performance",
                       "train_indices": train, "validation_indices": val,
                       "n_train": len(train), "n_validation": len(val), "n_test_used": 0}
        self.save_sources()

    def save_sources(self):
        self.bang.to_csv(self.csv, index=False)
        self.holdout["source_sha256"] = hashlib.sha256(self.csv.read_bytes()).hexdigest()
        self.split.write_text(json.dumps(self.holdout), encoding="utf-8")
        self.report["source_sha256"] = self.holdout["source_sha256"]
        self.report["holdout_manifest_sha256"] = hashlib.sha256(self.split.read_bytes()).hexdigest()
        self.demo.write_text(json.dumps(self.report), encoding="utf-8")

    def generate(self):
        return phan_cum(self.csv, self.split, self.demo)

    def test_nhan_stroke_khong_doi_so_cum_tam_va_gan_cum(self):
        a, rows_a, _ = self.generate()
        self.bang["stroke"] = 1 - self.bang.stroke
        self.save_sources()  # Giữ nguyên toàn bộ chỉ số, chỉ cập nhật hash nguồn mới.
        b, rows_b, _ = self.generate()
        for key in ("pca_n_components", "n_clusters", "candidates", "cluster_centers_pca"):
            self.assertEqual(a[key], b[key])
        pd.testing.assert_frame_equal(rows_a.drop(columns="stroke"), rows_b.drop(columns="stroke"))
        self.assertNotEqual(a["profiles"], b["profiles"])

    def test_doi_validation_test_khong_doi_model_chon_tren_train(self):
        a, _, _ = self.generate()
        altered = self.report["validation_indices"] + self.holdout["test_indices"]
        self.bang.loc[altered, ["age", "bmi"]] = 999.
        self.save_sources()
        b, _, _ = self.generate()
        for key in ("pca_n_components", "pca_components_retained", "n_clusters", "candidates", "cluster_centers_pca"):
            self.assertEqual(a[key], b[key])

    def test_counts_tai_lap_hien_vat_va_khong_doi_nguon(self):
        before = [p.read_bytes() for p in (self.csv, self.split, self.demo)]
        report, rows, categorical = self.generate()
        again, again_rows, _ = self.generate()
        self.assertEqual(report, again)
        pd.testing.assert_frame_equal(rows, again_rows)
        self.assertEqual(before, [p.read_bytes() for p in (self.csv, self.split, self.demo)])
        self.assertFalse(set(rows.csv_row_position) & set(self.holdout["test_indices"]))
        self.assertEqual(report["n_test_used"], 0)
        self.assertEqual(len(rows), 80)
        self.assertEqual(sum(p["n"] for p in report["profiles"]), len(rows))
        self.assertEqual(sum(p["stroke_positive"] for p in report["profiles"]), int(rows.stroke.sum()))
        for p in report["profiles"]:
            part = rows[(rows.subset == p["subset"]) & (rows.cluster == p["cluster"])]
            self.assertEqual(p["n"], len(part))
            if len(part):
                self.assertEqual(p["stroke_rate"], float(part.stroke.mean()))
        folder = self.root / "out"
        luu_ket_qua(report, rows, categorical, folder)
        self.assertEqual(len(pd.read_csv(folder / "gan_cum.csv")), 80)
        json.loads((folder / "phan_cum.json").read_text(encoding="utf-8"))
        for name in ("chon_so_cum.png", "cum_pc1_pc2.png"):
            self.assertTrue((folder / name).read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

    def test_chan_hash_sai_va_test_lot_vao_train(self):
        self.report["source_sha256"] = "wrong"
        self.demo.write_text(json.dumps(self.report), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.generate()
        self.save_sources()
        self.report["train_indices"][0] = self.holdout["test_indices"][0]
        self.demo.write_text(json.dumps(self.report), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.generate()


if __name__ == "__main__":
    unittest.main()
