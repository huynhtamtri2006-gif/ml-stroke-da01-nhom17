"""Kiểm tra mẫu train không lẫn test cuối, hash và tham số giới hạn."""

import json
from pathlib import Path
import tempfile
import unittest

import httpx
import pandas as pd

from app.main import tao_ung_dung
from data.chia_du_lieu import tao_manifest
from data.thu_tien_xu_ly import thu_tien_xu_ly


class APIMauTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.csv, self.split, self.report = root / "mau.csv", root / "split.json", root / "report.json"
        pd.DataFrame({
            "id": range(100), "gender": ["Female"] * 100, "age": [40.] * 100,
            "hypertension": [0] * 100, "heart_disease": [0] * 100,
            "ever_married": ["Yes"] * 100, "work_type": ["Private"] * 100,
            "Residence_type": ["Urban"] * 100, "avg_glucose_level": [90.] * 100,
            "bmi": [25., None] * 50, "smoking_status": ["Unknown"] * 100,
            "stroke": [0] * 90 + [1] * 10,
        }).to_csv(self.csv, index=False)
        self.manifest = tao_manifest(self.csv)
        self.split.write_text(json.dumps(self.manifest), encoding="utf-8")
        self.bao_cao = thu_tien_xu_ly(self.csv, self.split)
        self.report.write_text(json.dumps(self.bao_cao), encoding="utf-8")
        self.app = tao_ung_dung(self.csv, self.split, self.report)

    async def test_mau_thuoc_train_du_cot_va_json_hop_le(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://test") as client:
            response = await client.get("/api/mau")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["n_returned"], 5)
        indices = [r["csv_row_position"] for r in data["records"]]
        self.assertEqual(indices, self.bao_cao["train_indices"][:5])
        self.assertFalse(set(indices) & set(self.manifest["test_indices"]))
        self.assertEqual(len(data["columns"]), 12)
        self.assertIn("stroke", data["columns"])
        self.assertNotIn("id", data["columns"])
        self.assertNotIn("NaN", response.text)

    async def test_chan_bao_cao_nham_hash_va_test_lot_vao_train(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://test") as client:
            sai_hash = {**self.bao_cao, "source_sha256": "sai"}
            self.report.write_text(json.dumps(sai_hash), encoding="utf-8")
            self.assertEqual((await client.get("/api/mau")).status_code, 503)
            sai_chi_so = {**self.bao_cao, "train_indices": self.bao_cao["train_indices"].copy()}
            sai_chi_so["train_indices"][0] = self.manifest["test_indices"][0]
            self.report.write_text(json.dumps(sai_chi_so), encoding="utf-8")
            self.assertEqual((await client.get("/api/mau")).status_code, 503)

    async def test_limit_ngoai_gioi_han_bao_422(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://test") as client:
            for limit in (0, 21):
                self.assertEqual((await client.get(f"/api/mau?limit={limit}")).status_code, 422)
