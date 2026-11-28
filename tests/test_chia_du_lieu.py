"""Kiểm tra phân tầng, tái lập và bảo vệ bản chia đã lưu bằng dữ liệu nhỏ."""

import json
from pathlib import Path
import tempfile
import unittest

import pandas as pd

from data.chia_du_lieu import chia_chi_so, luu_manifest, tao_manifest
from data.nap import DAC_TRUNG


class ChiaDuLieuTest(unittest.TestCase):
    def setUp(self):
        self.y = pd.Series([0] * 90 + [1] * 10)

    def test_khong_trung_khong_mat_va_phan_tang(self):
        pt, test = chia_chi_so(self.y)
        self.assertEqual((len(pt), len(test)), (80, 20))
        self.assertFalse(set(pt) & set(test))
        self.assertEqual(set(pt) | set(test), set(range(100)))
        self.assertEqual(int(self.y.iloc[pt].sum()), 8)
        self.assertEqual(int(self.y.iloc[test].sum()), 2)

    def test_cung_seed_tai_lap_khac_seed_doi_mau(self):
        a, b = chia_chi_so(self.y, seed=1)
        c, d = chia_chi_so(self.y, seed=1)
        _, e = chia_chi_so(self.y, seed=2)
        self.assertEqual(a.tolist(), c.tolist())
        self.assertEqual(b.tolist(), d.tolist())
        self.assertNotEqual(b.tolist(), e.tolist())

    def test_tu_choi_nhan_sai_hoac_khong_du_lop(self):
        for y in (pd.Series([0] * 10), pd.Series([0, 1, 2]), pd.Series([0, 1, None])):
            with self.subTest(y=y.tolist()):
                with self.assertRaises(ValueError):
                    chia_chi_so(y)

    def test_manifest_khoa_csv_va_khong_ghi_de(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "mau.csv"
            bang = pd.DataFrame({c: [0] * 100 for c in ["id", *DAC_TRUNG]})
            bang["stroke"] = self.y
            bang.to_csv(csv_path, index=False)
            original = csv_path.read_bytes()
            manifest = tao_manifest(csv_path)
            path = Path(tmp) / "split.json"
            self.assertTrue(luu_manifest(manifest, path))
            before = path.read_bytes()
            self.assertFalse(luu_manifest(manifest, path))
            self.assertEqual(path.read_bytes(), before)
            with self.assertRaises(ValueError):
                luu_manifest({**manifest, "seed": 42}, path)
            self.assertEqual(json.loads(path.read_text()), manifest)
            self.assertEqual(csv_path.read_bytes(), original)
            # Đổi giá trị đặc trưng mà giữ nhãn và số dòng vẫn phải đổi hash.
            bang.loc[0, "age"] = 99
            bang.to_csv(csv_path, index=False)
            changed = tao_manifest(csv_path)
            self.assertNotEqual(changed["source_sha256"], manifest["source_sha256"])
            with self.assertRaises(ValueError):
                luu_manifest(changed, path)


if __name__ == "__main__":
    unittest.main()
