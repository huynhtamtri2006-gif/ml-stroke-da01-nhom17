"""Tọa độ thật, train-only, nguồn không bị sửa và hiện vật mở được sau chạy."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from analysis.ve_hinh import tao_du_lieu_hinh, luu_hinh
from data.chia_du_lieu import tao_manifest
from data.nap import nap_du_lieu
from data.tien_xu_ly import BoTienXuLy


class VeHinhTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.csv, self.split = self.root / "data.csv", self.root / "holdout.json"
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

    def generate(self):
        return tao_du_lieu_hinh(self.csv, self.split)

    def test_toa_do_pca_khop_phep_nhan_ma_tran_va_khong_cham_test(self):
        before = self.csv.read_bytes(), self.split.read_bytes()
        payload, pca, lda = self.generate()
        X, y = nap_du_lieu(self.csv)
        bo = BoTienXuLy().fit(X.iloc[payload["train_indices"]])
        mean = bo.transform(X.iloc[payload["train_indices"]]).to_numpy().mean(axis=0)
        components = np.array(payload["pca"]["components"])
        for subset, key in (("train", "train_indices"), ("validation", "validation_indices")):
            indices = payload[key]
            expected = (bo.transform(X.iloc[indices]).to_numpy() - mean) @ components[:2].T
            np.testing.assert_allclose(pca[pca.subset == subset][["PC1", "PC2"]], expected, atol=1e-12)
            self.assertEqual(pca[pca.subset == subset].stroke.tolist(), y.iloc[indices].tolist())
        self.assertFalse(set(pca.csv_row_position) & set(self.holdout["test_indices"]))
        self.assertEqual(pca.csv_row_position.tolist(), lda.csv_row_position.tolist())
        self.assertEqual(payload["n_test_used"], 0)
        self.assertEqual(before, (self.csv.read_bytes(), self.split.read_bytes()))

    def test_doi_test_cuoi_khong_doi_he_so_hoac_toa_do(self):
        a, pa, la = self.generate()
        self.bang.loc[self.holdout["test_indices"], ["age", "bmi"]] = 999.
        self.bang.to_csv(self.csv, index=False)
        self.holdout["source_sha256"] = hashlib.sha256(self.csv.read_bytes()).hexdigest()
        self.split.write_text(json.dumps(self.holdout), encoding="utf-8")
        b, pb, lb = self.generate()
        self.assertEqual(a["pca"], b["pca"])
        self.assertEqual(a["lda"], b["lda"])
        pd.testing.assert_frame_equal(pa, pb)
        pd.testing.assert_frame_equal(la, lb)

    def test_luu_du_4_png_2_csv_va_json(self):
        payload, pca, lda = self.generate()
        folder = self.root / "out"
        luu_hinh(payload, pca, lda, folder)
        self.assertEqual(json.loads((folder / "giam_chieu.json").read_text(encoding="utf-8")), payload)
        for name in payload["images"].values():
            self.assertTrue((folder / name).read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(len(pd.read_csv(folder / "toa_do_pca.csv")), 80)
        self.assertEqual(len(pd.read_csv(folder / "toa_do_lda.csv")), 80)

    def test_tu_choi_hash_sai(self):
        self.holdout["source_sha256"] = "wrong"
        self.split.write_text(json.dumps(self.holdout), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.generate()


if __name__ == "__main__":
    unittest.main()
