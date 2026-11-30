"""API bảng So sánh chỉ đọc, phạm vi đúng, export có hash, lỗi không trả số giả."""

from contextlib import ExitStack
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import httpx
from analysis.so_sanh import KET_QUA, sha, doc_json
from app.main import tao_ung_dung


class APISoSanhTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)/"comparison"
        shutil.copytree(KET_QUA, self.folder)
        self.file = self.folder/"so_sanh.json"
        self.payload = doc_json(self.file)
        self.app = tao_ung_dung(thu_muc_so_sanh=self.folder)
        self.addCleanup(self.app.state.huan_luyen_jobs.close)

    async def request(self, path):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://test") as client:
            return await client.get(path)

    async def test_doc_export_dung_hash_khong_fit_va_khong_sua_du_lieu(self):
        before = sha(self.file)
        with ExitStack() as stack:
            for target in ("analysis.so_sanh.tao_so_sanh", "data.bmi.BoTienXuLyBMI.fit", "models.logistic.LogisticNumpy.fit"):
                stack.enter_context(patch(target, side_effect=AssertionError("API không được chạy thí nghiệm")))
            response = await self.request("/api/so-sanh")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), self.payload)
            for name, expected in self.payload["artifact_sha256"].items():
                response = await self.request("/api/so-sanh/tep/"+name)
                self.assertEqual(response.status_code, 200, name)
                import hashlib
                self.assertEqual(hashlib.sha256(response.content).hexdigest(), expected)
                if name.endswith(".csv"):
                    self.assertIn(name, response.headers["content-disposition"])
            self.assertEqual((await self.request("/api/so-sanh/tep/so_sanh.json")).json(), self.payload)
        self.assertEqual(before, sha(self.file))

    async def test_thieu_sai_bao_cao_va_cohort_tra_503(self):
        variants = []
        for key, value in (("schema_version", 99), ("source_sha256", "bad"), ("n_test_used", 1), ("std_ddof", 0)):
            p = deepcopy(self.payload)
            p[key] = value
            variants.append(p)
        p = deepcopy(self.payload)
        p["scopes"]["bmi_all"]["rows"] = p["scopes"]["bmi_common"]["rows"]
        variants.append(p)
        p = deepcopy(self.payload)
        p["scopes"]["full_cv"]["rows"][0]["metrics"]["f1"]["mean"] = float("nan")
        variants.append(p)
        p = deepcopy(self.payload)
        p["scopes"]["full_cv"]["n_folds"] = 24
        variants.append(p)
        for i, variant in enumerate(variants):
            with self.subTest(case=i):
                self.file.write_text(json.dumps(variant), encoding="utf-8")
                self.assertEqual((await self.request("/api/so-sanh")).status_code, 503)
        self.file.unlink()
        self.assertEqual((await self.request("/api/so-sanh")).status_code, 503)
        self.assertEqual((await self.request("/so-sanh")).status_code, 200)

    async def test_tep_sua_thieu_va_ngoai_whitelist(self):
        name = "bmi_all_summary.csv"
        (self.folder/name).write_bytes(b"changed")
        self.assertEqual((await self.request("/api/so-sanh/tep/"+name)).status_code, 503)
        (self.folder/name).unlink()
        self.assertEqual((await self.request("/api/so-sanh/tep/"+name)).status_code, 503)
        self.assertEqual((await self.request("/api/so-sanh/tep/identity.json")).status_code, 404)

    async def test_nav_tai_nguyen_va_trang(self):
        for page in ("/", "/du-doan", "/huan-luyen", "/giam-chieu", "/so-sanh"):
            response = await self.request(page)
            self.assertEqual(response.status_code, 200)
            self.assertIn('href="/so-sanh"', response.text)
        page = (await self.request("/so-sanh")).text
        self.assertIn('aria-current="page">So sánh', page)
        for resource in ("/static/js/so-sanh.js", "/static/css/style.css"):
            self.assertEqual((await self.request(resource)).status_code, 200)


if __name__ == "__main__":
    unittest.main()
