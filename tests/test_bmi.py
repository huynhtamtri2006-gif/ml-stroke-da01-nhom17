"""Phương án BMI đúng nghiệm tay, nhóm tuổi/fallback và không học evaluation."""

import unittest

import numpy as np
import pandas as pd

from data.bmi import DienBMI, BoTienXuLyBMI, mat_na_giu_mau, PHUONG_AN_BMI
from data.tien_xu_ly import BoTienXuLy


class BMITest(unittest.TestCase):
    def frame(self):
        return pd.DataFrame({
            "gender": ["Female"]*6, "age": [10., 20., 30., 50., 70., 80.],
            "hypertension": [0]*6, "heart_disease": [0]*6, "ever_married": ["No"]*6,
            "work_type": ["Private"]*6, "Residence_type": ["Urban"]*6,
            "avg_glucose_level": [90., 100., 110., 120., 130., 140.],
            "bmi": [20., 30., None, 40., None, 50.], "smoking_status": ["Unknown"]*6,
        }, index=[3, 7, 11, 20, 24, 30])

    def test_nghiem_tay_nhom_tuoi_va_bien_nhom(self):
        X = self.frame()
        bo = DienBMI("age_group").fit(X)
        val = pd.DataFrame({"age": [0., 17.9, 18., 39.9, 40., 59.9, 60., 120.], "bmi": [None]*8})
        self.assertEqual(bo.transform(val).bmi.tolist(), [20., 20., 30., 30., 40., 40., 50., 50.])
        self.assertEqual(bo.so_bmi_quan_sat_nhom_, {0: 1, 1: 1, 2: 1, 3: 1})

    def test_nhom_trong_fallback_trung_vi_train_khong_dung_validation(self):
        X = self.frame()
        X.loc[20, "bmi"] = np.nan
        bo = DienBMI("age_group").fit(X)
        self.assertEqual(bo.trung_vi_, 30.)
        self.assertEqual(bo.so_bmi_quan_sat_nhom_[2], 0)
        val = pd.DataFrame({"age": [50., 50.], "bmi": [999., None]})
        self.assertEqual(bo.transform(val).bmi.tolist(), [999., 30.])
        self.assertEqual(bo.trung_vi_nhom_[2], 30.)

    def test_median_khop_chuoi_cu_va_co_thieu_22_cot(self):
        X = self.frame()
        old = BoTienXuLy().fit(X).transform(X)
        new = BoTienXuLyBMI("median").fit(X).transform(X)
        pd.testing.assert_frame_equal(old, new)
        bo = BoTienXuLyBMI("median_indicator").fit(X)
        out = bo.transform(X)
        pd.testing.assert_frame_equal(out.drop(columns="bmi_missing"), old)
        self.assertEqual(out.bmi_missing.tolist(), [0., 0., 1., 0., 1., 0.])
        self.assertEqual(out.shape, (6, 22))

    def test_drop_mask_giu_x_y_indices_va_transform_khong_am_tham_bo_dong(self):
        X = self.frame()
        keep = mat_na_giu_mau(X, "drop_rows")
        self.assertEqual(X.loc[keep].index.tolist(), [3, 7, 20, 30])
        y = pd.Series([0, 1, 1, 0, 1, 0], index=X.index)
        self.assertEqual(y.loc[keep].tolist(), [0, 1, 0, 0])
        with self.assertRaises(ValueError):
            BoTienXuLyBMI("drop_rows").fit(X)
        bo = BoTienXuLyBMI("drop_rows").fit(X.loc[keep])
        self.assertEqual(bo.transform(X.loc[keep]).index.tolist(), [3, 7, 20, 30])
        with self.assertRaises(ValueError):
            bo.transform(X)

    def test_transform_khong_doi_nguon_hoac_trang_thai_train(self):
        X = self.frame()
        before = X.copy(deep=True)
        for method in PHUONG_AN_BMI:
            train = X.loc[mat_na_giu_mau(X, method)]
            bo = BoTienXuLyBMI(method).fit(train)
            mean, scale = bo.chuan_hoa_.mean_.copy(), bo.chuan_hoa_.scale_.copy()
            medians = bo.bmi_.trung_vi_nhom_.copy()
            val = train.copy()
            val.loc[val.bmi.notna(), "bmi"] = 999.
            out = bo.transform(val)
            self.assertTrue(np.isfinite(out.to_numpy()).all())
            pd.testing.assert_series_equal(mean, bo.chuan_hoa_.mean_)
            pd.testing.assert_series_equal(scale, bo.chuan_hoa_.scale_)
            self.assertEqual(medians, bo.bmi_.trung_vi_nhom_)
        pd.testing.assert_frame_equal(before, X)

    def test_du_lieu_sai_va_fit_loi_xoa_trang_thai(self):
        with self.assertRaises(ValueError):
            DienBMI("unknown")
        X = self.frame()
        bo = BoTienXuLyBMI("age_group").fit(X)
        bad = X.copy()
        bad["age"] = -1.
        with self.assertRaises(ValueError):
            bo.fit(bad)
        with self.assertRaises(RuntimeError):
            bo.transform(X)
        missing = X.copy()
        missing["bmi"] = np.nan
        with self.assertRaises(ValueError):
            DienBMI().fit(missing)
        bad = X.copy()
        bad.loc[3, "bmi"] = np.inf
        with self.assertRaises(ValueError):
            DienBMI().fit(bad)


if __name__ == "__main__":
    unittest.main()
