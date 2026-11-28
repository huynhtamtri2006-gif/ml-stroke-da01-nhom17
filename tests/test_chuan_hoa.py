"""Kiểm tra thống kê train-only, cột hằng và ranh giới dữ liệu chuẩn hóa."""

import unittest

import pandas as pd
from pandas.testing import assert_frame_equal, assert_series_equal
from sklearn.preprocessing import StandardScaler

from data.tien_xu_ly import ChuanHoaCotSo, MaHoaDacTrung


class ChuanHoaTest(unittest.TestCase):
    def setUp(self):
        cot = MaHoaDacTrung.COT_SO + [
            f"{ten}_{muc}" for ten, cac_muc in MaHoaDacTrung.MUC_PHAN_LOAI.items()
            for muc in cac_muc
        ]
        self.train = pd.DataFrame(0.0, index=[10, 20], columns=cot)
        self.train["age"] = [20.0, 40.0]
        self.train["avg_glucose_level"] = [100.0, 200.0]
        self.train["bmi"] = [25.0, 25.0]
        self.train["hypertension"] = [0.0, 1.0]

    def test_khop_standard_scaler_va_xu_ly_cot_hang(self):
        cot = ChuanHoaCotSo.COT_CHUAN_HOA
        actual = ChuanHoaCotSo().fit(self.train).transform(self.train)
        expected = StandardScaler().fit_transform(self.train[cot])
        assert_frame_equal(actual[cot], pd.DataFrame(expected, columns=cot, index=self.train.index))
        self.assertEqual(actual["bmi"].tolist(), [0.0, 0.0])

    def test_validation_khong_lam_doi_thong_ke(self):
        scaler = ChuanHoaCotSo().fit(self.train)
        mean, scale = scaler.mean_.copy(), scaler.scale_.copy()
        validation = self.train.iloc[[0]].copy()
        validation["age"] = 100.0
        self.assertEqual(scaler.transform(validation)["age"].iloc[0], 7.0)
        assert_series_equal(scaler.mean_, mean)
        assert_series_equal(scaler.scale_, scale)

    def test_giu_input_index_thu_tu_va_cot_khong_chuan_hoa(self):
        before = self.train.copy(deep=True)
        scaler = ChuanHoaCotSo().fit(self.train)
        actual = scaler.transform(self.train[self.train.columns[::-1]])
        khac = [c for c in self.train.columns if c not in scaler.COT_CHUAN_HOA]
        assert_frame_equal(actual[khac], self.train[khac])
        assert_frame_equal(self.train, before)
        self.assertEqual(actual.columns.tolist(), self.train.columns.tolist())

    def test_tu_choi_chua_fit_thieu_du_lieu_hoac_ro_ri_nhan(self):
        with self.assertRaises(RuntimeError):
            ChuanHoaCotSo().transform(self.train)
        for X in (self.train.assign(bmi=float("nan")), self.train.assign(stroke=0),
                  self.train.iloc[:0], self.train.assign(age=float("inf"))):
            with self.subTest(shape=X.shape):
                with self.assertRaises(ValueError):
                    ChuanHoaCotSo().fit(X)


if __name__ == "__main__":
    unittest.main()
