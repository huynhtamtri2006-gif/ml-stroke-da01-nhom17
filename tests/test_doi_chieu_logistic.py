"""Đối chiếu độc lập với solver lbfgs sau khi khớp hàm mục tiêu."""

import unittest

import numpy as np

from models.doi_chieu import chay_doi_chieu, doi_chieu_logistic


class DoiChieuLogisticTest(unittest.TestCase):
    def test_sau_cau_hinh_khop_xac_suat_va_objective(self):
        report = chay_doi_chieu()
        self.assertEqual(len(report["cases"]), 6)
        self.assertTrue(report["all_passed"])
        for case in report["cases"]:
            with self.subTest(weight=case["class_weight"], l2=case["l2"]):
                self.assertLess(case["probability_mae"], 1e-3)
                self.assertLess(abs(case["loss_numpy"] - case["loss_sklearn_same_objective"]), 1e-9)
                self.assertAlmostEqual(case["sklearn_C"] * case["l2"] * case["sum_sample_weight"], 1.)

    def test_bias_khong_phat_khi_x_khong_co_tin_hieu(self):
        report = doi_chieu_logistic(np.zeros((10, 2)), [0]*8 + [1]*2,
                                    np.zeros((3, 2)), l2=.5)
        self.assertTrue(report["passed"])
        self.assertLess(report["probability_max_abs_error"], 1e-6)


if __name__ == "__main__":
    unittest.main()
