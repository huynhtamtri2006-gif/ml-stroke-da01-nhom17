"""Kiểm tra Fisher LDA bằng nghiệm tay, trạng thái train và ma trận suy biến."""

import unittest

import numpy as np

from models.giam_chieu import LDANumpy
from models.thu_lda_minh_hoa import tao_vi_du_lda


class LDATest(unittest.TestCase):
    def setUp(self):
        self.X, self.y = tao_vi_du_lda()

    def test_nghiem_tinh_tay_va_huong_tu_lop_0_sang_1(self):
        before = self.X.copy()
        lda = LDANumpy().fit(self.X, self.y)
        np.testing.assert_allclose(lda.class_means_, [[5/3, 2.], [17/3, 5.]])
        np.testing.assert_allclose(lda.scatter_within_, np.diag([4/3, 4.]), atol=1e-14)
        np.testing.assert_allclose(lda.components_[0], np.array([4., 1.])/np.sqrt(17), atol=1e-12)
        Z = lda.transform(self.X)
        self.assertEqual(Z.shape, (6, 1))
        self.assertLess(Z[self.y == 0].mean(), Z[self.y == 1].mean())
        np.testing.assert_array_equal(self.X, before)

    def test_validation_khong_doi_trang_thai_va_khong_can_nhan(self):
        lda = LDANumpy().fit(self.X, self.y)
        mean, components, sw = lda.mean_.copy(), lda.components_.copy(), lda.scatter_within_.copy()
        validation = np.array([[100., 200.]])
        np.testing.assert_allclose(lda.transform(validation), (validation-mean) @ components.T)
        np.testing.assert_array_equal(lda.mean_, mean)
        np.testing.assert_array_equal(lda.components_, components)
        np.testing.assert_array_equal(lda.scatter_within_, sw)

    def test_hang_thieu_gia_nghich_dao_khi_chenh_lech_nam_trong_range(self):
        X = np.column_stack([self.X, self.X.sum(axis=1)])
        lda = LDANumpy().fit(X, self.y)
        self.assertEqual(lda.rank_, 2)
        expected = np.linalg.pinv(lda.within_covariance_) @ (lda.class_means_[1]-lda.class_means_[0])
        expected /= np.linalg.norm(expected)
        np.testing.assert_allclose(lda.components_[0], expected, atol=1e-12)
        self.assertTrue(np.isfinite(lda.transform(X)).all())

    def test_null_space_can_ridge_khong_am_tham_bo_tin_hieu(self):
        X = np.array([[0., 0.], [1., 0.], [3., 1.], [4., 1.]])
        y = [0, 0, 1, 1]
        with self.assertRaisesRegex(ValueError, "ridge"):
            LDANumpy().fit(X, y)
        lda = LDANumpy(ridge=.1).fit(X, y)
        expected = np.linalg.solve(lda.within_covariance_ + .1*np.eye(2), np.array([3., 1.]))
        np.testing.assert_allclose(lda.components_[0], expected/np.linalg.norm(expected), atol=1e-12)

    def test_chan_dau_vao_sai_va_fit_loi_xoa_trang_thai(self):
        lda = LDANumpy()
        with self.assertRaises(RuntimeError):
            lda.transform(self.X)
        for ridge in [-1., np.inf, True]:
            with self.subTest(ridge=ridge), self.assertRaises(ValueError):
                LDANumpy(ridge=ridge).fit(self.X, self.y)
        for y in [[0]*6, [0, 0, 0, 0, 0, 1], [0, 0, 0, 1, 1, 2], [0, 1]]:
            lda.fit(self.X, self.y)
            with self.subTest(y=y), self.assertRaises(ValueError):
                lda.fit(self.X, y)
            self.assertIsNone(lda.components_)
        with self.assertRaises(ValueError):
            LDANumpy().fit(np.zeros((6, 2)), self.y)
        lda.fit(self.X, self.y)
        with self.assertRaises(ValueError):
            lda.transform([[1., 2., 3.]])


if __name__ == "__main__":
    unittest.main()
