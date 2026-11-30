"""Kiểm tra API ngưỡng chỉ đọc/inference và từ chối hiện vật sai."""

from contextlib import ExitStack
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import httpx
import numpy as np

from app.du_lieu_nguong import KET_QUA, sha, doc_nguong, chieu_diem
from app.main import tao_ung_dung
from data.nap import DUONG_DAN_CSV
from data.chia_du_lieu import FILE_CHIA
from app.dau_vao import HoSoDuDoan

PROFILE = dict(gender="Female", age=49., hypertension=0, heart_disease=0, ever_married="Yes", work_type="Private",
               Residence_type="Urban", avg_glucose_level=112.31, bmi=None, smoking_status="Unknown")


class APINguongTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)/"threshold"
        shutil.copytree(KET_QUA, self.folder)
        self.file = self.folder/"nguong.json"
        self.meta = json.loads(self.file.read_bytes())
        self.app = tao_ung_dung(thu_muc_nguong=self.folder)
        self.addCleanup(self.app.state.huan_luyen_jobs.close)

    async def request(self, path, **kwargs):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://test") as client:
            return await client.request(kwargs.pop("method","GET"), path, **kwargs)

    async def test_doi_nguong_cung_score_toa_do_khong_fit_khong_ghi(self):
        before = {name: p.read_bytes() for name, p in (("csv",DUONG_DAN_CSV),("split",FILE_CHIA),("meta",self.file))}
        with ExitStack() as stack:
            for target in ("data.tien_xu_ly.BoTienXuLy.fit", "models.logistic.LogisticNumpy.fit", "models.giam_chieu.PCANumpy.fit", "models.giam_chieu.LDANumpy.fit"):
                stack.enter_context(patch(target, side_effect=AssertionError("Request không fit")))
            low = await self.request("/api/nguong?threshold=0")
            high = await self.request("/api/nguong?threshold=1")
            self.assertEqual((low.status_code, high.status_code), (200,200))
            a,b = low.json(), high.json()
            self.assertEqual(a["points"], b["points"])
            self.assertEqual(a["n_alerts"], 818)
            self.assertEqual(b["n_alerts"], 0)
            self.assertEqual(a["metrics"]["pr_auc_trapezoid"], b["metrics"]["pr_auc_trapezoid"])
            middle = (await self.request("/api/nguong")).json()
            self.assertEqual([middle["metrics"][k] for k in ("tn","fp","fn","tp")], [573,205,9,31])
        self.assertEqual(before, {name: p.read_bytes() for name,p in (("csv",DUONG_DAN_CSV),("split",FILE_CHIA),("meta",self.file))})

    async def test_ho_so_moi_null_bmi_dung_pipeline_khong_them_vao_metrics(self):
        files_before = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        before = (await self.request("/api/nguong")).json()
        _, pipeline, _ = doc_nguong(self.folder, DUONG_DAN_CSV, FILE_CHIA)
        expected = chieu_diem(pipeline, HoSoDuDoan(**PROFILE).thanh_bang())[0]
        with ExitStack() as stack:
            for target in ("data.tien_xu_ly.BoTienXuLy.fit", "models.logistic.LogisticNumpy.fit", "models.giam_chieu.PCANumpy.fit", "models.giam_chieu.LDANumpy.fit"):
                stack.enter_context(patch(target, side_effect=AssertionError("Chiếu hồ sơ mới không được fit")))
            response = await self.request("/api/nguong/chieu?threshold=0", method="POST", json=PROFILE)
        self.assertEqual(response.status_code, 200)
        p = response.json()
        np.testing.assert_allclose([p[k] for k in ("score","PC1","PC2","LD1")], expected, atol=1e-12)
        self.assertEqual(p["label"], 1)
        self.assertFalse(p["included_in_metrics"])
        self.assertEqual(before, (await self.request("/api/nguong")).json())
        self.assertEqual((await self.request("/api/nguong/chieu", method="POST", json={**PROFILE,"stroke":1})).status_code, 422)
        self.assertEqual((await self.request("/api/nguong/chieu", method="POST", json={**PROFILE,"age":-1})).status_code, 422)
        # Đầu vào hữu hạn rất lớn có thể vẫn tính được sau chuẩn hóa; không buộc
        # báo lỗi khi chưa tràn. Phải trả hữu hạn hoặc từ chối có kiểm soát.
        extreme = await self.request("/api/nguong/chieu", method="POST", json={**PROFILE,"age":1e308,"avg_glucose_level":1e308})
        self.assertIn(extreme.status_code, (200,422))
        if extreme.status_code == 200:
            self.assertTrue(np.isfinite([extreme.json()[k] for k in ("score","PC1","PC2","LD1")]).all())
        self.assertEqual(files_before, {p.name: p.read_bytes() for p in self.folder.iterdir()})

    async def test_chan_nguong_schema_hash_test_lot_va_score_bi_sua(self):
        for value in ("-0.1","1.1","nan","inf"):
            self.assertEqual((await self.request("/api/nguong?threshold="+value)).status_code, 422)
        variants = []
        for key,value in (("source_sha256","wrong"),("n_test_used",1),("schema_version",999)):
            m = deepcopy(self.meta)
            m[key] = value
            variants.append(m)
        m = deepcopy(self.meta)
        m["validation_indices"][0] = json.loads(FILE_CHIA.read_bytes())["test_indices"][0]
        variants.append(m)
        for i, variant in enumerate(variants):
            with self.subTest(case=i):
                self.file.write_text(json.dumps(variant), encoding="utf-8")
                self.assertEqual((await self.request("/api/nguong")).status_code, 503)
        self.file.write_text(json.dumps(self.meta), encoding="utf-8")
        points = self.folder/"validation.csv"
        points.write_bytes(points.read_bytes().replace(b",0,", b",1,", 1))
        m = deepcopy(self.meta)
        m["artifact_sha256"]["validation.csv"] = sha(points.read_bytes())
        self.file.write_text(json.dumps(m), encoding="utf-8")
        self.assertEqual((await self.request("/api/nguong")).status_code, 503)

    async def test_nav_export_whitelist_va_thieu_du_lieu(self):
        for page in ("/", "/du-doan", "/huan-luyen", "/giam-chieu", "/so-sanh", "/nguong-canh-bao"):
            response = await self.request(page)
            self.assertEqual(response.status_code, 200)
            self.assertIn('href="/nguong-canh-bao"', response.text)
        for name in ("nguong.json","pipeline.json","validation.csv"):
            response = await self.request("/api/nguong/tep/"+name)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content, (self.folder/name).read_bytes())
        self.assertEqual((await self.request("/api/nguong/tep/raw.csv")).status_code, 404)
        self.assertEqual((await self.request("/static/js/nguong.js")).status_code, 200)
        self.file.unlink()
        self.assertEqual((await self.request("/api/nguong")).status_code, 503)
        self.assertEqual((await self.request("/nguong-canh-bao")).status_code, 200)


if __name__ == "__main__":
    unittest.main()
