"""Kiểm thử tích hợp chuỗi tiền xử lý; dữ liệu nhỏ, không mở test cuối."""

import unittest

import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal, assert_series_equal

from data.tien_xu_ly import BoTienXuLy, ChuanHoaCotSo, DienKhuyetBMI, MaHoaDacTrung


class BoTienXuLyTest(unittest.TestCase):
    def setUp(self):
        self.train = pd.DataFrame({
            "gender": ["Female", "Male", "Female"], "age": [20., 40., 60.],
            "hypertension": [0, 1, 0], "heart_disease": [1, 0, 0],
            "ever_married": ["Yes", "No", "Yes"],
            "work_type": ["Private", "Govt_job", "children"],
            "Residence_type": ["Urban", "Rural", "Urban"],
            "avg_glucose_level": [90., 100., 110.], "bmi": [20., 30., np.nan],
            "smoking_status": ["never smoked", "smokes", "Unknown"],
        }, index=[5, 8, 12])

    def test_khop_chay_tung_buoc_va_giu_bang_goc(self):
        before = self.train.copy(deep=True)
        bmi = DienKhuyetBMI().fit(self.train)
        X_bmi = bmi.transform(self.train)
        enc = MaHoaDacTrung().fit(X_bmi)
        X_so = enc.transform(X_bmi)
        expected = ChuanHoaCotSo().fit(X_so).transform(X_so)
        bo = BoTienXuLy().fit(self.train)
        actual = bo.transform(self.train[self.train.columns[::-1]])
        assert_frame_equal(actual, expected)
        assert_frame_equal(self.train, before)
        self.assertEqual(actual.shape, (3, 21))
        self.assertTrue(np.isfinite(actual.to_numpy()).all())
        self.assertEqual(actual.index.tolist(), [5, 8, 12])

    def test_validation_khong_lam_doi_thong_ke_va_nhom_hiem(self):
        bo = BoTienXuLy().fit(self.train)
        mean, scale = bo.chuan_hoa_.mean_.copy(), bo.chuan_hoa_.scale_.copy()
        validation = self.train.iloc[[0]].copy()
        validation["gender"] = "Other"
        validation["bmi"] = np.nan
        validation["age"] = 1000.
        actual = bo.transform(validation)
        self.assertEqual(actual["gender_Other"].iloc[0], 1.)
        self.assertEqual(bo.bmi_.trung_vi_, 25.)
        assert_series_equal(bo.chuan_hoa_.mean_, mean)
        assert_series_equal(bo.chuan_hoa_.scale_, scale)
        self.assertEqual(actual.columns.tolist(), bo.feature_names_)

    def test_chua_fit_va_nhan_lot_vao_dau_vao_phai_bao_loi(self):
        with self.assertRaises(RuntimeError):
            BoTienXuLy().transform(self.train)
        for cot in ("stroke", "id"):
            with self.subTest(cot=cot):
                with self.assertRaises(ValueError):
                    BoTienXuLy().fit(self.train.assign(**{cot: 0}))

    def test_fit_lai_hoc_thong_ke_moi_fit_loi_khong_dung_trang_thai_cu(self):
        bo = BoTienXuLy().fit(self.train)
        moi = self.train.copy()
        moi["bmi"] = [40., 60., np.nan]
        bo.fit(moi)
        self.assertEqual(bo.bmi_.trung_vi_, 50.)
        with self.assertRaises(ValueError):
            bo.fit(self.train.assign(gender="sai"))
        with self.assertRaises(RuntimeError):
            bo.transform(self.train)


if __name__ == "__main__":
    unittest.main()
