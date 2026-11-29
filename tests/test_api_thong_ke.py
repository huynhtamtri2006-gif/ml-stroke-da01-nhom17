"""Kiểm thử API bằng CSV nhỏ để phát hiện số liệu hardcode và lỗi nguồn."""

import csv
from pathlib import Path
import tempfile
import unittest

import httpx

from app.main import tao_ung_dung
from data.kiem_ke import COLUMNS


class APIThongKeTest(unittest.IsolatedAsyncioTestCase):
    async def test_trang_chu_va_tai_nguyen_cuc_bo(self):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=tao_ung_dung()), base_url="http://test"
        ) as client:
            home = await client.get("/")
            self.assertEqual(home.status_code, 200)
            self.assertIn("text/html", home.headers["content-type"])
            for path in ("/static/css/style.css", "/static/js/tong-quan.js"):
                self.assertIn(path, home.text)
                asset = await client.get(path)
                self.assertEqual(asset.status_code, 200)

    async def test_doc_so_lieu_that_va_khong_doi_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "mau.csv"
            with path.open("w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(COLUMNS)
                writer.writerow([1, "Female", 40, 0, 0, "Yes", "Private", "Urban", 90, "N/A", "Unknown", 0])
                writer.writerow([2, "Male", 60, 1, 0, "Yes", "Govt_job", "Rural", 100, 25, "smokes", 1])
            before = path.read_bytes()
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=tao_ung_dung(path)), base_url="http://test"
            ) as client:
                response = await client.get("/api/thong-ke")
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["counts"], {
                "rows": 2, "columns": 12, "stroke_0": 1, "stroke_1": 1, "bmi_missing": 1,
            })
            self.assertEqual(data["positive_rate"], 0.5)
            self.assertEqual(data["scope"], "full_csv_descriptive_statistics")
            self.assertEqual(data["categorical_counts"]["smoking_status"]["Unknown"], 1)
            self.assertTrue(data["warnings"])
            self.assertEqual(path.read_bytes(), before)

    async def test_thieu_file_bao_503_khong_tra_so_gia(self):
        with tempfile.TemporaryDirectory() as tmp:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=tao_ung_dung(Path(tmp) / "khong_co.csv")),
                base_url="http://test"
            ) as client:
                response = await client.get("/api/thong-ke")
            self.assertEqual(response.status_code, 503)
            self.assertNotIn("counts", response.json())

    async def test_csv_sai_bao_503(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sai.csv"
            path.write_text("id,stroke\n1,0\n", encoding="utf-8")
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=tao_ung_dung(path)), base_url="http://test"
            ) as client:
                response = await client.get("/api/thong-ke")
            self.assertEqual(response.status_code, 503)
