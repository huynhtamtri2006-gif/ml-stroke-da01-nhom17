"""Kiểm tra schema, nhóm hiếm và bảo toàn dữ liệu của one-hot."""

import unittest

import pandas as pd
from pandas.testing import assert_frame_equal

from data.tien_xu_ly import MaHoaDacTrung


class MaHoaTest(unittest.TestCase):
    def setUp(self):
        self.train = pd.DataFrame({
            "gender": ["Female", "Male"], "age": [50.0, 40.0],
            "hypertension": [0, 1], "heart_disease": [1, 0],
            "ever_married": ["Yes", "No"], "work_type": ["Private", "Govt_job"],
            "Residence_type": ["Urban", "Rural"], "avg_glucose_level": [100.0, 90.0],
            "bmi": [25.0, 30.0], "smoking_status": ["never smoked", "smokes"],
        }, index=[10, 20])

    def test_other_unknown_chua_co_train_van_dung_schema(self):
        validation = self.train.iloc[[0]].copy()
        validation["gender"] = "Other"
        validation["smoking_status"] = "Unknown"
        enc = MaHoaDacTrung().fit(self.train)
        a, b = enc.transform(self.train), enc.transform(validation)
        self.assertEqual(a.shape, (2, 21))
        self.assertEqual(a.columns.tolist(), b.columns.tolist())
        self.assertEqual(b["gender_Other"].iloc[0], 1.0)
        self.assertEqual(b["smoking_status_Unknown"].iloc[0], 1.0)
        self.assertEqual(b["smoking_status_never smoked"].iloc[0], 0.0)
        self.assertEqual(a["gender_Other"].sum(), 0)

    def test_khong_doi_input_va_khong_phu_thuoc_thu_tu_cot(self):
        before = self.train.copy(deep=True)
        enc = MaHoaDacTrung().fit(self.train)
        a = enc.transform(self.train)
        b = enc.transform(self.train[self.train.columns[::-1]])
        assert_frame_equal(a, b)
        assert_frame_equal(self.train, before)
        self.assertEqual(a.index.tolist(), [10, 20])
        self.assertEqual(a["age"].tolist(), [50.0, 40.0])

    def test_tu_choi_nhan_dau_vao_bmi_thieu_va_muc_sai(self):
        enc = MaHoaDacTrung().fit(self.train)
        with self.assertRaises(ValueError):
            enc.transform(self.train.assign(stroke=0))
        for cot, gia_tri in (("bmi", float("nan")), ("gender", "khong_hop_le"),
                              ("smoking_status", None)):
            with self.subTest(cot=cot):
                with self.assertRaises(ValueError):
                    enc.transform(self.train.assign(**{cot: gia_tri}))

    def test_transform_truoc_fit_bao_loi(self):
        with self.assertRaises(RuntimeError):
            MaHoaDacTrung().transform(self.train)


if __name__ == "__main__":
    unittest.main()
