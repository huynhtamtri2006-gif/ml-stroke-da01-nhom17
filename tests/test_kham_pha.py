"""Kiểm tra EDA lấy đúng tập phát triển và từ chối bản chia sai dữ liệu."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import pandas as pd

from analysis.kham_pha import nap_tap_phat_trien, thong_ke_phan_loai
from data.nap import DAC_TRUNG


class KhamPhaTest(unittest.TestCase):
    def test_ty_le_dung_mau_so_va_khong_gop_unknown(self):
        X = pd.DataFrame({"smoking_status": ["Unknown"] * 3 + ["never smoked"]},
                         index=[8, 9, 3, 5])
        y = pd.Series([0, 0, 1, 1], index=X.index)
        bang = thong_ke_phan_loai(X, y, "smoking_status", ["Unknown", "never smoked", "smokes"])
        self.assertEqual(bang["tong_ho_so"].tolist(), [3, 1, 0])
        self.assertAlmostEqual(bang["ty_le_nhan_1_phan_tram"].iloc[0], 100 / 3)
        self.assertEqual(bang["ty_le_nhan_1_phan_tram"].iloc[1], 100)
        self.assertTrue(pd.isna(bang["ty_le_nhan_1_phan_tram"].iloc[2]))
        with self.assertRaises(ValueError):
            thong_ke_phan_loai(X, y.iloc[::-1], "smoking_status", ["Unknown", "never smoked"])

    def test_chi_lay_mau_phat_trien_va_kiem_tra_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path, split_path = Path(tmp) / "mau.csv", Path(tmp) / "split.json"
            bang = pd.DataFrame({cot: [0] * 100 for cot in ["id", *DAC_TRUNG, "stroke"]})
            bang["id"] = range(100)
            bang.loc[80:, "stroke"] = 1
            bang.to_csv(csv_path, index=False)
            manifest = {
                "schema_version": 1,
                "source_sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(),
                "n_rows": 100, "seed": 1, "test_size": 0.2, "stratify": "stroke",
                "index_kind": "zero_based_csv_row_position_excluding_header",
                "development_indices": list(range(80)), "test_indices": list(range(80, 100)),
            }
            # Cố ý cho nhãn test khác hẳn để phát hiện việc đếm lẫn toàn CSV.
            split_path.write_text(json.dumps(manifest), encoding="utf-8")
            X, y, metadata = nap_tap_phat_trien(csv_path, split_path)
            self.assertEqual(len(y), 80)
            self.assertEqual(y.sum(), 0)
            self.assertEqual(X.index.tolist(), list(range(80)))
            self.assertEqual(metadata["n_test_used_for_eda"], 0)
            manifest["source_sha256"] = "sai"
            split_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(ValueError):
                nap_tap_phat_trien(csv_path, split_path)
