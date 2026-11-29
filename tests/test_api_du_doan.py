"""Kiểm tra hợp đồng HTTP: sai hồ sơ 422, chưa có mô hình 503."""

import unittest

import httpx

from app.main import tao_ung_dung


class APIDuDoanTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.app = tao_ung_dung(thu_muc_mo_hinh=None)
        self.ho_so = dict(
            gender="Female", age=49, hypertension=0, heart_disease=0,
            ever_married="Yes", work_type="Private", Residence_type="Urban",
            avg_glucose_level=112.31, bmi=None, smoking_status="Unknown",
        )

    async def gui(self, ho_so):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="http://test"
        ) as client:
            return await client.post("/api/du-doan", json=ho_so)

    async def test_ho_so_hop_le_bao_chua_co_mo_hinh_khong_tra_du_doan(self):
        for bmi in [None, 28.1]:
            with self.subTest(bmi=bmi):
                response = await self.gui({**self.ho_so, "bmi": bmi})
                self.assertEqual(response.status_code, 503)
                self.assertEqual(set(response.json()), {"detail"})
                self.assertIn("chưa có mô hình", response.json()["detail"])

    async def test_sai_du_lieu_tra_422_va_chi_dung_truong(self):
        for cot, gia_tri in [("age", -1), ("hypertension", True),
                             ("bmi", ""), ("smoking_status", "khong biet"),
                             ("stroke", 1), ("id", 123)]:
            with self.subTest(cot=cot):
                response = await self.gui({**self.ho_so, cot: gia_tri})
                self.assertEqual(response.status_code, 422)
                self.assertTrue(any(
                    loi["loc"] == ["body", cot] for loi in response.json()["detail"]
                ))

    async def test_thieu_truong_tra_422(self):
        ho_so = self.ho_so.copy()
        del ho_so["bmi"]
        response = await self.gui(ho_so)
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"][0]["loc"], ["body", "bmi"])


if __name__ == "__main__":
    unittest.main()
