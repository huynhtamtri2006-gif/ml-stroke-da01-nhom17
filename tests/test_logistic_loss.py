"""Sai phân hữu hạn kiểm tra đạo hàm độc lập với công thức gradient."""

import unittest

import numpy as np

from models.logistic import loss_va_gradient, sigmoid, trong_so_can_bang


class LogisticLossTest(unittest.TestCase):
    def test_gradient_khop_sai_phan_huu_han(self):
        rng = np.random.default_rng(17)
        X = rng.normal(size=(7, 3))
        y = np.array([0, 1, 0, 0, 1, 0, 1])
        theta = np.array([.2, -.3, .5, .7])
        for l2 in [0., .4]:
            for s in [None, trong_so_can_bang(y), np.array([0., 1., 2., 3., 1., 2., 4.])]:
                with self.subTest(l2=l2, weighted=s is not None):
                    _, gw, gb = loss_va_gradient(X, y, theta[:-1], theta[-1], l2, s)
                    numerical = np.empty(4)
                    for j in range(4):
                        delta = np.zeros(4)
                        delta[j] = 1e-6
                        def objective(t):
                            return loss_va_gradient(X, y, t[:-1], t[-1], l2, s)[0]
                        numerical[j] = (objective(theta + delta) - objective(theta - delta)) / 2e-6
                    np.testing.assert_allclose(np.r_[gw, gb], numerical, atol=1e-8, rtol=1e-6)

    def test_logit_lon_van_huu_han(self):
        np.testing.assert_allclose(sigmoid(np.array([-1000., 0., 1000.])), [0., .5, 1.])
        loss, gw, gb = loss_va_gradient(np.array([[-1000.], [1000.]]), [1, 0], [1.], 0.)
        self.assertAlmostEqual(loss, 1000.)
        self.assertTrue(np.isfinite(gw).all() and np.isfinite(gb))

    def test_l2_khong_phat_bias_va_chuan_hoa_trong_so(self):
        X, y, w = np.array([[1., 2.], [3., 4.]]), [0, 1], np.array([.2, -.4])
        a = loss_va_gradient(X, y, w, .7, 0., [1., 3.])
        b = loss_va_gradient(X, y, w, .7, .5, [1., 3.])
        self.assertAlmostEqual(b[0] - a[0], .25 * (w @ w))
        np.testing.assert_allclose(b[1] - a[1], .5 * w)
        self.assertAlmostEqual(a[2], b[2])
        c = loss_va_gradient(X, y, w, .7, 0., [10., 30.])
        np.testing.assert_allclose(np.r_[a[0], a[1], a[2]], np.r_[c[0], c[1], c[2]])

    def test_trong_so_can_bang_va_dau_vao_sai(self):
        s = trong_so_can_bang([0, 0, 0, 1])
        self.assertAlmostEqual(s[:3].sum(), s[3])
        with self.assertRaises(ValueError):
            trong_so_can_bang([0, 0])
        for kwargs in [dict(l2=-1), dict(sample_weight=[0, 0]), dict(sample_weight=[1, -1])]:
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                loss_va_gradient([[1], [2]], [0, 1], [0], 0., **kwargs)
        with self.assertRaises(ValueError):
            loss_va_gradient([[float("nan")]], [0], [0], 0.)


if __name__ == "__main__":
    unittest.main()
