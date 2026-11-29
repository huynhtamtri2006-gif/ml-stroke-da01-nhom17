"""Kiểm tra biên dữ liệu API trước khi chuyển sang bộ tiền xử lý."""

import unittest

import pandas as pd
from pydantic import ValidationError

from app.dau_vao import HoSoDuDoan
from data.nap import DAC_TRUNG


class DauVaoTest(unittest.TestCase):
    def setUp(self):
        self.ho_so = dict(
            gender="Other", age=0.08, hypertension=0, heart_disease=1,
            ever_married="No", work_type="children", Residence_type="Rural",
            avg_glucose_level=80.5, bmi=None, smoking_status="Unknown",
        )

    def test_giu_bmi_thieu_unknown_va_thu_tu_dac_trung(self):
        bang = HoSoDuDoan(**self.ho_so).thanh_bang()
        self.assertEqual(list(bang.columns), list(DAC_TRUNG))
        self.assertEqual(bang.shape, (1, 10))
        self.assertTrue(pd.isna(bang.at[0, "bmi"]))
        self.assertEqual(bang.at[0, "smoking_status"], "Unknown")
        self.assertEqual(bang.at[0, "age"], 0.08)

    def test_tu_choi_du_lieu_sai_va_khong_am_tham_ep_kieu(self):
        for cot, gia_tri in [
            ("age", -1), ("age", True), ("age", "49"),
            ("avg_glucose_level", float("inf")), ("bmi", float("nan")),
            ("bmi", -1), ("hypertension", 2), ("heart_disease", True),
            ("gender", "other"), ("smoking_status", ""),
        ]:
            with self.subTest(cot=cot, gia_tri=gia_tri):
                with self.assertRaises(ValidationError):
                    HoSoDuDoan(**{**self.ho_so, cot: gia_tri})

    def test_tu_choi_thieu_truong_va_nhan_id_lot_vao(self):
        for cot in self.ho_so:
            du_lieu = self.ho_so.copy()
            del du_lieu[cot]
            with self.subTest(thieu=cot), self.assertRaises(ValidationError):
                HoSoDuDoan(**du_lieu)
        for cot in ["id", "stroke"]:
            with self.subTest(thua=cot), self.assertRaises(ValidationError):
                HoSoDuDoan(**{**self.ho_so, cot: 1})


if __name__ == "__main__":
    unittest.main()
