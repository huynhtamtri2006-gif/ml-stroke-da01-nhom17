"""Kiểm tra bản chia sai và bảo đảm test cuối không tham gia học tiền xử lý."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import pandas as pd

from data.chia_du_lieu import tao_manifest
from data.thu_tien_xu_ly import kiem_tra_ban_chia, thu_tien_xu_ly


class ThuTienXuLyTest(unittest.TestCase):
    def tao_mau(self, tmp):
        bang = pd.DataFrame({
            "id": list(range(100)), "gender": ["Female"] * 100,
            "age": [40.] * 100, "hypertension": [0] * 100,
            "heart_disease": [0] * 100, "ever_married": ["Yes"] * 100,
            "work_type": ["Private"] * 100, "Residence_type": ["Urban"] * 100,
            "avg_glucose_level": [100.] * 100, "bmi": [20., 30., None, 25.] * 25,
            "smoking_status": ["Unknown"] * 100, "stroke": [0] * 90 + [1] * 10,
        })
        csv_path, split_path = Path(tmp) / "mau.csv", Path(tmp) / "split.json"
        bang.to_csv(csv_path, index=False)
        manifest = tao_manifest(csv_path)
        split_path.write_text(json.dumps(manifest), encoding="utf-8")
        return bang, csv_path, split_path, manifest

    def test_tu_choi_hash_sai_va_chi_so_trung(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, _, m = self.tao_mau(tmp)
            with self.assertRaises(ValueError):
                kiem_tra_ban_chia(m, 100, "hash_khac")
            sai = {**m, "test_indices": m["test_indices"].copy()}
            sai["test_indices"][0] = m["development_indices"][0]
            with self.assertRaises(ValueError):
                kiem_tra_ban_chia(sai, 100, m["source_sha256"])

    def test_khong_fit_tren_test_cuoi_va_khong_sua_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            bang, csv_path, split_path, m = self.tao_mau(tmp)
            before = csv_path.read_bytes()
            a = thu_tien_xu_ly(csv_path, split_path)
            self.assertEqual(csv_path.read_bytes(), before)
            self.assertEqual(a["train_shape"], [64, 21])
            self.assertEqual(a["validation_shape"], [16, 21])
            self.assertEqual(a["n_test_used"], 0)
            self.assertFalse(set(a["train_indices"] + a["validation_indices"]) & set(m["test_indices"]))
            # Chỉ đổi đặc trưng test cuối, cập nhật hash cho đúng CSV mới.
            bang.loc[m["test_indices"], ["age", "bmi"]] = 999.
            bang.to_csv(csv_path, index=False)
            m["source_sha256"] = hashlib.sha256(csv_path.read_bytes()).hexdigest()
            split_path.write_text(json.dumps(m), encoding="utf-8")
            b = thu_tien_xu_ly(csv_path, split_path)
            for key in ("bmi_median_train", "continuous_mean_train", "continuous_scale_train"):
                self.assertEqual(a[key], b[key])


if __name__ == "__main__":
    unittest.main()
