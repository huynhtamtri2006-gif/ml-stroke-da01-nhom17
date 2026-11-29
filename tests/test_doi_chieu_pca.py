"""Kiểm tra đối chiếu không báo sai vì dấu/đổi cơ sở, vẫn bắt hướng sai."""

import unittest

import numpy as np
from sklearn.decomposition import PCA

from models.doi_chieu_pca import chay_doi_chieu_pca, so_sanh_pca
from models.giam_chieu import PCANumpy


class DoiChieuPCATest(unittest.TestCase):
    def setUp(self):
        self.tied = np.array([[1., 0., 0.], [-1., 0., 0.], [0., 1., 0.], [0., -1., 0.]])

    def test_bon_truong_hop_dat_nguong(self):
        report = chay_doi_chieu_pca()
        self.assertEqual(len(report["cases"]), 4)
        self.assertTrue(report["all_passed"])
        self.assertFalse(report["cases"][2]["boundary_eigenvalue_tie"])
        self.assertTrue(report["cases"][3]["boundary_eigenvalue_tie"])

    def test_doi_dau_va_xoay_co_so_trong_cung_khong_gian_van_dat(self):
        a = PCANumpy(2).fit(self.tied)
        b = PCA(n_components=2, svd_solver="full").fit(self.tied)
        rotation = np.array([[1., -1.], [1., 1.]]) / np.sqrt(2)
        a.components_ = rotation @ a.components_
        result = so_sanh_pca(a, b, self.tied, self.tied)
        self.assertTrue(result["passed"])
        a.components_ *= -1
        self.assertTrue(so_sanh_pca(a, b, self.tied, self.tied)["passed"])

    def test_bien_tri_rieng_bang_nhau_cho_phep_khong_gian_con_khac(self):
        a = PCANumpy(1).fit(self.tied)
        b = PCA(n_components=1, svd_solver="full").fit(self.tied)
        a.components_ = np.cross([0., 0., 1.], b.components_[0])[None, :]
        self.assertGreater(np.max(np.abs(a.components_.T @ a.components_ - b.components_.T @ b.components_)), .5)
        result = so_sanh_pca(a, b, self.tied, self.tied)
        self.assertTrue(result["passed"])
        self.assertIsNone(result["projector_max_abs_error"])

    def test_huong_sai_khong_giu_du_phuong_sai_bi_phat_hien(self):
        a = PCANumpy(1).fit(self.tied)
        b = PCA(n_components=1, svd_solver="full").fit(self.tied)
        a.components_ = np.array([[0., 0., 1.]])
        result = so_sanh_pca(a, b, self.tied, self.tied)
        self.assertFalse(result["passed"])
        self.assertGreater(result["numpy_optimal_variance_error"], .1)


if __name__ == "__main__":
    unittest.main()
