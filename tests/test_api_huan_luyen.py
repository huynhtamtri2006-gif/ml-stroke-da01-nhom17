"""Kiểm tra worker thật, HTTP không chờ train, giới hạn và yêu cầu dừng."""

import asyncio
import json
from pathlib import Path
import tempfile
from threading import Event
import unittest

import httpx
import numpy as np
import pandas as pd

from app.main import tao_ung_dung
from app.tac_vu_huan_luyen import QuanLyHuanLuyen
from data.chia_du_lieu import tao_manifest
from models.huan_luyen_thu import huan_luyen_thu


class APIHuanLuyenTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.csv, self.split = Path(tmp.name) / "data.csv", Path(tmp.name) / "split.json"
        pd.DataFrame({
            "id": range(100), "gender": ["Female"]*100, "age": np.arange(100) % 70 + 10.,
            "hypertension": [0]*100, "heart_disease": [0]*100, "ever_married": ["Yes"]*100,
            "work_type": ["Private"]*100, "Residence_type": ["Urban"]*100,
            "avg_glucose_level": [90.]*100, "bmi": [20., None, 30., 25.]*25,
            "smoking_status": ["Unknown"]*100, "stroke": [0]*80 + [1]*20,
        }).to_csv(self.csv, index=False)
        self.split.write_text(json.dumps(tao_manifest(self.csv)), encoding="utf-8")
        self.app = tao_ung_dung(self.csv, self.split)
        self.manager = self.app.state.huan_luyen_jobs
        self.addCleanup(self.manager.close)

    def client(self):
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://test")

    async def test_worker_that_hoan_tat_khong_doi_csv_hoac_goi_du_doan(self):
        before = self.csv.read_bytes()
        async with self.client() as client:
            response = await client.post("/api/huan-luyen", json={})
            self.assertEqual(response.status_code, 202)
            job_id = response.json()["job_id"]
            result = await asyncio.to_thread(self.manager.wait, job_id, 5.)
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["result"]["n_train"], 64)
            self.assertEqual(result["result"]["n_validation"], 16)
            self.assertEqual(result["result"]["n_test_used"], 0)
            self.assertEqual(result["progress"]["iteration"], result["result"]["n_iter"])
            final = (await client.get(f"/api/huan-luyen/{job_id}")).json()
            self.assertEqual(final, result)
            latest = (await client.get("/api/huan-luyen")).json()["job"]
            self.assertEqual(latest, result)
        self.assertEqual(self.csv.read_bytes(), before)
        self.assertIsNone(self.app.state.goi_mo_hinh)

    async def test_http_van_tra_loi_chan_job_trung_va_dung(self):
        entered = Event()
        release = Event()

        def controlled_runner(*args, **kwargs):
            entered.set()
            # Chỉ giữ worker trong kiểm thử để chủ động gửi HTTP khi đang chạy.
            while not release.wait(.01):
                if kwargs["should_stop"]():
                    from models.logistic import DungHuanLuyen
                    raise DungHuanLuyen("Test cancel")
            return huan_luyen_thu(*args, **kwargs)

        self.manager.runner = controlled_runner
        try:
            async with self.client() as client:
                response = await asyncio.wait_for(client.post("/api/huan-luyen", json={}), timeout=2.)
                self.assertEqual(response.status_code, 202)
                job_id = response.json()["job_id"]
                self.assertTrue(await asyncio.to_thread(entered.wait, 2.))
                state = await asyncio.wait_for(client.get("/api/mo-hinh"), timeout=2.)
                self.assertEqual(state.status_code, 200)
                self.assertEqual((await client.post("/api/huan-luyen", json={})).status_code, 409)
                cancel = await client.post(f"/api/huan-luyen/{job_id}/dung")
                self.assertEqual(cancel.status_code, 200)
                final = await asyncio.to_thread(self.manager.wait, job_id, 3.)
                self.assertEqual(final["status"], "cancelled")
                self.assertIsNone(final["result"])
                # Dừng lại tác vụ đã kết thúc không đổi trạng thái hoặc khởi động lại.
                self.assertEqual((await client.post(f"/api/huan-luyen/{job_id}/dung")).json()["status"], "cancelled")
        finally:
            self.manager.close()
            release.set()

    async def test_tu_choi_cau_hinh_sai_va_job_khong_ton_tai(self):
        async with self.client() as client:
            for config in [{"max_iter": 5001}, {"max_iter": True}, {"l2": -1},
                           {"time_limit_seconds": 30}, {"data_path": "other.csv"}]:
                with self.subTest(config=config):
                    self.assertEqual((await client.post("/api/huan-luyen", json=config)).status_code, 422)
            self.assertEqual((await client.get("/api/huan-luyen/not-found")).status_code, 404)
            self.assertEqual((await client.post("/api/huan-luyen/not-found/dung")).status_code, 404)

    async def test_timeout_va_loi_co_trang_thai_cuoi_khong_ket_job(self):
        def timeout_runner(*args, **kwargs):
            raise TimeoutError("Test time budget")

        self.manager.runner = timeout_runner
        async with self.client() as client:
            response = await client.post("/api/huan-luyen", json={})
            timed_out = await asyncio.to_thread(self.manager.wait, response.json()["job_id"], 3.)
            self.assertEqual(timed_out["status"], "timed_out")
            self.assertIsNone(timed_out["result"])
            self.manager.runner = huan_luyen_thu
            self.csv.write_text("wrong,csv\n1,2\n", encoding="utf-8")
            with self.assertLogs("app.tac_vu_huan_luyen", level="ERROR"):
                response = await client.post("/api/huan-luyen", json={})
                failed = await asyncio.to_thread(self.manager.wait, response.json()["job_id"], 3.)
            self.assertEqual(failed["status"], "failed")
            self.assertIsNone(failed["result"])

    async def test_gioi_han_5000_mau_duoc_ap_dung(self):
        from unittest.mock import patch
        with patch("models.huan_luyen_thu.BoTienXuLy.fit") as fit:
            with self.assertRaisesRegex(ValueError, "số mẫu"):
                huan_luyen_thu(self.csv, self.split, max_train_rows=10)
            fit.assert_not_called()

    async def test_trang_huan_luyen_va_trang_thai_ban_dau(self):
        async with self.client() as client:
            self.assertEqual((await client.get("/api/huan-luyen")).json(), {"job": None})
            page = await client.get("/huan-luyen")
            self.assertEqual(page.status_code, 200)
            self.assertIn('/static/js/huan-luyen.js', page.text)
            script = await client.get("/static/js/huan-luyen.js")
            self.assertEqual(script.status_code, 200)


if __name__ == "__main__":
    unittest.main()
