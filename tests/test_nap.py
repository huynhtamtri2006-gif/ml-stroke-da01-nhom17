"""Kiểm tra ranh giới bộ nạp: giữ dữ liệu thiếu, tách nhãn và từ chối CSV sai."""

import csv
import hashlib
from pathlib import Path
import tempfile
import unittest

from data.nap import DAC_TRUNG, nap_du_lieu


class NapDuLieuTest(unittest.TestCase):
    def tao_csv(self, thu_muc, nhan="1", bo_cot=None):
        cot = ["id", *DAC_TRUNG, "stroke"]
        if bo_cot:
            cot.remove(bo_cot)
        ho_so = dict(zip(
            ["id", *DAC_TRUNG, "stroke"],
            ["10", "Other", "50", "0", "1", "Yes", "Private", "Urban",
             "100", "N/A", "Unknown", nhan],
        ))
        path = Path(thu_muc) / "mau.csv"
        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=cot)
            writer.writeheader()
            writer.writerow({ten: ho_so[ten] for ten in cot})
        return path

    def test_giu_missing_unknown_va_khong_doi_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.tao_csv(tmp)
            before = hashlib.sha256(path.read_bytes()).hexdigest()
            X, y = nap_du_lieu(path)
            self.assertEqual(list(X.columns), DAC_TRUNG)
            self.assertTrue(X["bmi"].isna().iloc[0])
            self.assertEqual(X["smoking_status"].iloc[0], "Unknown")
            self.assertEqual(X["gender"].iloc[0], "Other")
            self.assertEqual(y.tolist(), [1])
            self.assertEqual(before, hashlib.sha256(path.read_bytes()).hexdigest())

    def test_tu_choi_nhan_thieu_hoac_sai(self):
        with tempfile.TemporaryDirectory() as tmp:
            for nhan in ("", "2", "-1", "0.5", "abc"):
                with self.subTest(nhan=nhan):
                    with self.assertRaises(ValueError):
                        nap_du_lieu(self.tao_csv(tmp, nhan=nhan))

    def test_tu_choi_thieu_cot(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                nap_du_lieu(self.tao_csv(tmp, bo_cot="stroke"))


if __name__ == "__main__":
    unittest.main()
