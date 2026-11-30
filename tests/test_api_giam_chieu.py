"""API hiện vật giảm chiều: chỉ đọc, schema/hash đúng, thiếu dữ liệu báo rõ."""

from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import httpx

from analysis.ve_hinh import KET_QUA
from app.main import tao_ung_dung
from data.chia_du_lieu import FILE_CHIA
from data.nap import DUONG_DAN_CSV


class APIGiamChieuTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "artifacts"
        shutil.copytree(KET_QUA, self.folder)
        self.file = self.folder / "giam_chieu.json"
        self.payload = json.loads(self.file.read_text(encoding="utf-8"))
        self.app = tao_ung_dung(thu_muc_giam_chieu=self.folder)
        self.addCleanup(self.app.state.huan_luyen_jobs.close)

    async def request(self, path):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://test") as client:
            return await client.get(path)

    async def test_du_lieu_va_tep_khop_khong_fit_khong_ghi_nguon(self):
        before = [Path(p).read_bytes() for p in (DUONG_DAN_CSV, FILE_CHIA, self.file)]
        with ExitStack() as stack:
            for target in ("data.tien_xu_ly.BoTienXuLy.fit", "models.giam_chieu.PCANumpy.fit", "models.giam_chieu.LDANumpy.fit"):
                stack.enter_context(patch(target, side_effect=AssertionError("API không được fit")))
            response = await self.request("/api/giam-chieu")
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["pca"], self.payload["pca"])
            self.assertEqual(data["n_test_used"], 0)
            self.assertEqual(data["n_train"], 3270)
            self.assertEqual(data["n_validation"], 818)
            self.assertNotIn("train_indices", data)
            for name, sha in self.payload["artifact_sha256"].items():
                response = await self.request("/api/giam-chieu/tep/" + name)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(hashlib.sha256(response.content).hexdigest(), sha)
        self.assertEqual(before, [Path(p).read_bytes() for p in (DUONG_DAN_CSV, FILE_CHIA, self.file)])
        self.assertIsNone(self.app.state.goi_mo_hinh)

    async def test_thieu_bao_cao_503_nhung_trang_van_mo(self):
        self.file.unlink()
        self.assertEqual((await self.request("/api/giam-chieu")).status_code, 503)
        self.assertEqual((await self.request("/giam-chieu")).status_code, 200)
        self.assertEqual((await self.request("/api/giam-chieu/tep/pca_pc1_pc2.png")).status_code, 503)

    async def test_chan_schema_hash_he_so_va_test_lot_vao_train(self):
        variants = []
        for key, value in (("schema_version", 99), ("source_sha256", "wrong"), ("n_test_used", 1)):
            p = deepcopy(self.payload)
            p[key] = value
            variants.append(p)
        p = deepcopy(self.payload)
        p["pca"]["components"][0][0] = float("nan")
        variants.append(p)
        p = deepcopy(self.payload)
        holdout = json.loads(FILE_CHIA.read_text(encoding="utf-8"))
        p["train_indices"][0] = holdout["test_indices"][0]
        variants.append(p)
        p = deepcopy(self.payload)
        p["pca"]["thresholds"]["0.80"]["k"] = 2
        variants.append(p)
        for i, variant in enumerate(variants):
            with self.subTest(case=i):
                self.file.write_text(json.dumps(variant), encoding="utf-8")
                self.assertEqual((await self.request("/api/giam-chieu")).status_code, 503)

    async def test_hinh_bi_sua_hoac_thieu_tra_503(self):
        image = self.folder / self.payload["images"]["pca_scatter"]
        image.write_bytes(b"not the original image")
        url = "/api/giam-chieu/tep/" + image.name
        self.assertEqual((await self.request(url)).status_code, 503)
        image.unlink()
        self.assertEqual((await self.request(url)).status_code, 503)
        self.assertEqual((await self.request("/api/giam-chieu")).status_code, 200)

    async def test_nav_trang_tai_nguyen_va_whitelist(self):
        for page in ("/", "/du-doan", "/huan-luyen", "/giam-chieu"):
            response = await self.request(page)
            self.assertEqual(response.status_code, 200)
            self.assertIn('href="/giam-chieu"', response.text)
        page = (await self.request("/giam-chieu")).text
        self.assertIn('aria-current="page">Giảm chiều', page)
        self.assertIn('id="pca-k"', page)
        self.assertIn("Kết quả phân loại qua 25 fold", page)
        for path in ("/static/css/style.css", "/static/js/giam-chieu.js"):
            self.assertEqual((await self.request(path)).status_code, 200)
        self.assertEqual((await self.request("/api/giam-chieu/tep/data.csv")).status_code, 404)


if __name__ == "__main__":
    unittest.main()
