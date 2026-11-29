"""Kiểm tra optimizer, trạng thái fit và hợp đồng xác suất của Logistic NumPy."""

import unittest

import numpy as np

from models.logistic import LogisticNumpy, loss_va_gradient, trong_so_can_bang


class LogisticFitTest(unittest.TestCase):
    def setUp(self):
        self.X = np.array([[-2., 1.], [-1., 0.], [0., 1.], [1., 0.], [2., 1.]])
        self.y = np.array([0, 0, 0, 1, 1])

    def test_loss_giam_hoi_tu_va_gradient_cuoi(self):
        before = self.X.copy()
        model = LogisticNumpy(l2=.2, learning_rate=100., class_weight="balanced").fit(self.X, self.y)
        self.assertTrue(model.converged_)
        self.assertGreater(model.n_iter_, 0)
        self.assertLess(model.loss_history_[-1], model.loss_history_[0])
        self.assertTrue((np.diff(model.loss_history_) <= 0).all())
        _, gw, gb = loss_va_gradient(self.X, self.y, model.coef_, model.intercept_,
                                     .2, trong_so_can_bang(self.y))
        self.assertLessEqual(np.linalg.norm(np.r_[gw, gb]), model.tol)
        np.testing.assert_array_equal(self.X, before)

    def test_xac_suat_thu_tu_lop_va_quy_tac_nguong(self):
        # X=0: nghiệm bias không trọng số bằng log(2/3), p=2/5.
        X = np.zeros((5, 2))
        model = LogisticNumpy().fit(X, self.y)
        probs = model.predict_proba(X)
        np.testing.assert_allclose(probs[:, 1], .4, atol=1e-6)
        np.testing.assert_allclose(probs.sum(axis=1), 1.)
        np.testing.assert_array_equal(model.classes_, [0, 1])
        np.testing.assert_array_equal(model.predict(X, threshold=0), np.ones(5))
        np.testing.assert_array_equal(model.predict(X, threshold=1), np.zeros(5))
        p = probs[0, 1]
        self.assertEqual(model.predict(X[:1], threshold=p)[0], 1)

    def test_fit_lai_tai_lap_va_fit_loi_xoa_trang_thai(self):
        model = LogisticNumpy().fit(self.X, self.y)
        expected = model.predict_proba(self.X)
        model.fit(self.X, self.y)
        np.testing.assert_array_equal(model.predict_proba(self.X), expected)
        with self.assertRaises(ValueError):
            model.fit(self.X, np.zeros(5))
        with self.assertRaises(RuntimeError):
            model.predict_proba(self.X)

    def test_canh_bao_chua_hoi_tu_va_chan_dau_vao_sai(self):
        with self.assertWarns(RuntimeWarning):
            model = LogisticNumpy(max_iter=1, tol=1e-14).fit(self.X, self.y)
        self.assertFalse(model.converged_)
        for X in [np.ones((2, 3)), np.full((2, 2), np.nan)]:
            with self.assertRaises(ValueError):
                model.predict_proba(X)
        for kwargs in [dict(l2=-1), dict(max_iter=True), dict(tol=0), dict(learning_rate=0)]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                LogisticNumpy(**kwargs).fit(self.X, self.y)


if __name__ == "__main__":
    unittest.main()
