"""API dùng gói thật: khớp gọi trực tiếp, không fit/nạp lại trong request."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx
import joblib
import numpy as np
import pandas as pd

from app.dau_vao import HoSoDuDoan
from app.main import tao_ung_dung
from data.chia_du_lieu import tao_manifest
from data.tien_xu_ly import BoTienXuLy
from models.huan_luyen_thu import huan_luyen_thu
from models.logistic import LogisticNumpy
from models.luu_mo_hinh import luu_goi


class APIMoHinhTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.csv, self.split, self.folder = root / "data.csv", root / "split.json", root / "model"
        pd.DataFrame({
            "id": range(100), "gender": ["Female"]*100, "age": np.arange(100) % 70 + 10.,
            "hypertension": [0]*100, "heart_disease": [0]*100, "ever_married": ["Yes"]*100,
            "work_type": ["Private"]*100, "Residence_type": ["Urban"]*100,
            "avg_glucose_level": [90.]*100, "bmi": [20., None, 30., 25.]*25,
            "smoking_status": ["Unknown"]*100, "stroke": [0]*80 + [1]*20,
        }).to_csv(self.csv, index=False)
        self.split.write_text(json.dumps(tao_manifest(self.csv)), encoding="utf-8")
        bo, model, report = huan_luyen_thu(self.csv, self.split)
        luu_goi(bo, model, report, self.folder, self.csv, self.split)
        self.app = tao_ung_dung(self.csv, self.split, thu_muc_mo_hinh=self.folder)
        self.ho_so = dict(gender="Other", age=49, hypertension=0, heart_disease=0,
                          ever_married="Yes", work_type="Private", Residence_type="Urban",
                          avg_glucose_level=112.31, bmi=None, smoking_status="Unknown")

    async def test_khop_du_doan_truc_tiep_khong_fit_nap_lai_hoac_doi_trang_thai(self):
        bundle, meta = self.app.state.goi_mo_hinh
        before = joblib.hash(bundle)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://test") as client:
            for bmi in [None, 28.1]:
                ho_so = {**self.ho_so, "bmi": bmi}
                X = bundle["preprocessor"].transform(HoSoDuDoan(**ho_so).thanh_bang())
                expected = bundle["model"].predict_proba(X.to_numpy())[0, 1]
                with patch.object(BoTienXuLy, "fit", side_effect=AssertionError("Không fit")), \
                        patch.object(LogisticNumpy, "fit", side_effect=AssertionError("Không fit")), \
                        patch("app.main.nap_goi", side_effect=AssertionError("Không nạp lại")):
                    response = await client.post("/api/du-doan", json=ho_so)
                self.assertEqual(response.status_code, 200)
                data = response.json()
                self.assertAlmostEqual(data["probability_class_1"], expected, places=14)
                self.assertEqual(data["label"], int(expected >= meta["threshold"]))
                self.assertEqual(data["calibration"], "none")
                self.assertGreaterEqual(data["elapsed_ms"], 0)
                self.assertTrue(data["warnings"])
        self.assertEqual(joblib.hash(bundle), before)

    async def test_thieu_goi_van_mo_duoc_form_va_bao_503(self):
        with self.assertLogs("app.main", level="WARNING"):
            app = tao_ung_dung(self.csv, self.split, thu_muc_mo_hinh=self.folder / "missing")
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/api/du-doan", json=self.ho_so)
            self.assertEqual(response.status_code, 503)
            state = (await client.get("/api/mo-hinh")).json()
            self.assertFalse(state["ready"])
            self.assertEqual((await client.get("/du-doan")).status_code, 200)

    async def test_chan_xac_suat_khong_hop_le(self):
        model = self.app.state.goi_mo_hinh[0]["model"]
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://test") as client:
            with patch.object(model, "predict_proba", return_value=np.array([[np.nan, np.nan]])):
                response = await client.post("/api/du-doan", json=self.ho_so)
            self.assertEqual(response.status_code, 503)
            self.assertNotIn("probability_class_1", response.json())

    async def test_trang_thai_va_tai_nguyen_du_doan(self):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://test") as client:
            data = (await client.get("/api/mo-hinh")).json()
            self.assertTrue(data["ready"])
            self.assertEqual(data["model_id"], "logistic_demo")
            for path in ["/du-doan", "/static/js/du-doan.js"]:
                self.assertEqual((await client.get(path)).status_code, 200)
            self.assertEqual((await client.get("/api/thong-ke")).json()["model_status"], "demo_ready")


if __name__ == "__main__":
    unittest.main()
