"""Kiểm thử fit/transform BMI, bảo toàn đầu vào và chống rò rỉ validation."""

import unittest

import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal

from data.tien_xu_ly import DienKhuyetBMI


class DienKhuyetBMITest(unittest.TestCase):
    def test_validation_khong_thay_doi_trung_vi_train(self):
        train = pd.DataFrame({"bmi": [20.0, 30.0, None]})
        bo_dien = DienKhuyetBMI().fit(train)
        for gia_tri in (100.0, 1000.0):
            validation = pd.DataFrame({"bmi": [gia_tri, None]})
            kq = bo_dien.transform(validation)
            self.assertEqual(kq["bmi"].tolist(), [gia_tri, 25.0])
            self.assertEqual(bo_dien.trung_vi_, 25.0)

    def test_giu_nguyen_input_cot_khac_va_index(self):
        train = pd.DataFrame({"bmi": [20.0, 30.0, None],
                              "smoking_status": ["Unknown", "smokes", "Unknown"]},
                             index=[5, 7, 9])
        before = train.copy(deep=True)
        kq = DienKhuyetBMI().fit(train).transform(train)
        assert_frame_equal(train, before)
        self.assertEqual(kq.index.tolist(), [5, 7, 9])
        self.assertEqual(kq.columns.tolist(), train.columns.tolist())
        self.assertEqual(kq["smoking_status"].tolist(), train["smoking_status"].tolist())
        self.assertEqual(kq["bmi"].tolist(), [20.0, 30.0, 25.0])

    def test_chua_fit_phai_bao_loi(self):
        with self.assertRaises(RuntimeError):
            DienKhuyetBMI().transform(pd.DataFrame({"bmi": [None]}))

    def test_train_toan_thieu_hoac_rong_khong_hoc_duoc(self):
        for gia_tri in ([None, None], []):
            with self.subTest(gia_tri=gia_tri):
                with self.assertRaises(ValueError):
                    DienKhuyetBMI().fit(pd.DataFrame({"bmi": gia_tri}))

    def test_tu_choi_input_sai_va_khong_giu_trang_thai_fit_cu(self):
        bo_dien = DienKhuyetBMI().fit(pd.DataFrame({"bmi": [20.0, 30.0]}))
        for gia_tri in ([np.inf], [-1.0], ["loi"]):
            with self.subTest(gia_tri=gia_tri):
                with self.assertRaises(ValueError):
                    bo_dien.transform(pd.DataFrame({"bmi": gia_tri}))
        with self.assertRaises(ValueError):
            bo_dien.fit(pd.DataFrame({"bmi": [None]}))
        with self.assertRaises(RuntimeError):
            bo_dien.transform(pd.DataFrame({"bmi": [None]}))
        with self.assertRaises(ValueError):
            DienKhuyetBMI().fit(pd.DataFrame({"age": [20]}))


if __name__ == "__main__":
    unittest.main()
