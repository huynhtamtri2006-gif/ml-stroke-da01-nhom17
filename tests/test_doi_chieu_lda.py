"""So nghiệm Fisher với sklearn sau khi khớp prior/covariance/regularization."""

import unittest

import numpy as np
from sklearn.covariance import EmpiricalCovariance

from models.doi_chieu_lda import CovarianceCongRidge, chay_doi_chieu_lda, cosine_tuyet_doi


class DoiChieuLDATest(unittest.TestCase):
    def test_bon_truong_hop_khop_huong_covariance_va_phep_chieu(self):
        report = chay_doi_chieu_lda()
        self.assertEqual(len(report["cases"]), 4)
        self.assertTrue(report["all_passed"])
        for case in report["cases"]:
            with self.subTest(case=case["case"]):
                self.assertGreaterEqual(case["cosine_abs"], .999)
                self.assertLessEqual(case["covariance_max_abs_error"], 1e-10)
                self.assertLessEqual(case["aligned_projection_max_abs_error"], 1e-8)
        np.testing.assert_allclose(report["cases"][1]["priors"], [.8, .2])

    def test_cosine_khong_phu_thuoc_dau_hoac_do_dai(self):
        self.assertAlmostEqual(cosine_tuyet_doi([4., 1.], [-8., -2.]), 1.)
        self.assertAlmostEqual(cosine_tuyet_doi([1., 0.], [0., 1.]), 0.)
        with self.assertRaises(ValueError):
            cosine_tuyet_doi([0., 0.], [1., 0.])

    def test_covariance_tham_chieu_cong_ridge_dung_dinh_nghia(self):
        X = np.array([[1., 2.], [3., 1.], [5., 4.]])
        ridge = CovarianceCongRidge(.2).fit(X)
        empirical = EmpiricalCovariance().fit(X).covariance_
        np.testing.assert_allclose(ridge.covariance_ - empirical, .2*np.eye(2), atol=1e-14)


if __name__ == "__main__":
    unittest.main()
