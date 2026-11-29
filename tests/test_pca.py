"""Kiểm tra PCA qua kết quả tính tay và các tính chất hình học."""

import unittest

import numpy as np

from models.giam_chieu import PCANumpy


class PCATest(unittest.TestCase):
    def test_khop_vi_du_tinh_tay_va_khoi_phuc_mat_thong_tin(self):
        X = np.array([[-2., 0.], [2., 0.], [0., -1.], [0., 1.]]) + [10., -3.]
        before = X.copy()
        pca = PCANumpy(1).fit(X)
        np.testing.assert_allclose(pca.mean_, [10., -3.])
        np.testing.assert_allclose(pca.components_, [[1., 0.]])
        np.testing.assert_allclose(pca.explained_variance_, [8/3])
        np.testing.assert_allclose(pca.explained_variance_ratio_, [.8])
        np.testing.assert_allclose(pca.transform(X)[:, 0], [-2., 2., 0., 0.])
        recovered = pca.inverse_transform(pca.transform(X))
        np.testing.assert_allclose(recovered[:, 0], X[:, 0])
        np.testing.assert_allclose(recovered[:, 1], -3.)
        self.assertAlmostEqual(np.sum((X - recovered)**2), 2.)
        np.testing.assert_array_equal(X, before)

    def test_giu_du_chieu_khoi_phuc_va_hang_thieu(self):
        rng = np.random.default_rng(17)
        for n, d in [(8, 4), (3, 5)]:
            with self.subTest(shape=(n, d)):
                X = rng.normal(size=(n, d))
                pca = PCANumpy(None).fit(X)
                np.testing.assert_allclose(pca.inverse_transform(pca.transform(X)), X, atol=1e-12)
                np.testing.assert_allclose(pca.components_ @ pca.components_.T,
                                           np.eye(min(n, d)), atol=1e-12)
                self.assertLessEqual(pca.rank_, min(n-1, d))
                self.assertAlmostEqual(pca.explained_variance_ratio_.sum(), 1.)

    def test_validation_khong_lam_doi_mean_huong_va_phuong_sai(self):
        X = np.array([[0., 1.], [2., 3.], [4., 2.]])
        pca = PCANumpy(1).fit(X)
        mean, components, variance = pca.mean_.copy(), pca.components_.copy(), pca.explained_variance_.copy()
        validation = np.array([[100., 200.], [300., 400.]])
        before = validation.copy()
        np.testing.assert_allclose(pca.transform(validation), (validation - mean) @ components.T)
        np.testing.assert_array_equal(validation, before)
        np.testing.assert_array_equal(pca.mean_, mean)
        np.testing.assert_array_equal(pca.components_, components)
        np.testing.assert_array_equal(pca.explained_variance_, variance)

    def test_tri_rieng_bang_nhau_so_khong_gian_thay_vi_tung_vector(self):
        X = np.array([[1., 0., 0.], [-1., 0., 0.], [0., 1., 0.], [0., -1., 0.]])
        pca = PCANumpy(2).fit(X)
        # Hai trục đầu có cùng phương sai, mọi cơ sở trực chuẩn của mặt phẳng đều đúng.
        np.testing.assert_allclose(pca.components_.T @ pca.components_, np.diag([1., 1., 0.]), atol=1e-12)
        np.testing.assert_allclose(pca.explained_variance_ratio_, [.5, .5])

    def test_dau_vao_sai_va_fit_loi_xoa_trang_thai(self):
        X = np.array([[1., 0.], [2., 1.], [3., 0.]])
        pca = PCANumpy(1)
        with self.assertRaises(RuntimeError):
            pca.transform(X)
        for k in [0, 3, True, 1.5]:
            with self.subTest(k=k), self.assertRaises(ValueError):
                PCANumpy(k).fit(X)
        pca.fit(X)
        with self.assertRaises(ValueError):
            pca.transform([[1., 2., 3.]])
        with self.assertRaises(ValueError):
            pca.inverse_transform([[1., 2.]])
        for bad in [np.ones((3, 2)), [[np.nan, 0.], [1., 1.]], [[1., 2.]]]:
            pca.fit(X)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                pca.fit(bad)
            with self.assertRaises(RuntimeError):
                pca.transform(X)


if __name__ == "__main__":
    unittest.main()
