"""Tiến độ phải khớp bước thật; dừng/timeout không để lại mô hình dang dở."""

import unittest
from unittest.mock import patch

import numpy as np

from models.logistic import DungHuanLuyen, LogisticNumpy


class DungHuanLuyenTest(unittest.TestCase):
    def setUp(self):
        self.X = np.array([[-1., 0.], [0., 1.], [1., 1.]])
        self.y = np.array([0, 0, 1])

    def test_tien_do_khop_loss_va_khong_doi_nghiem(self):
        events = []
        baseline = LogisticNumpy(class_weight="balanced").fit(self.X, self.y)
        model = LogisticNumpy(class_weight="balanced").fit(self.X, self.y, on_progress=events.append)
        self.assertEqual([e["iteration"] for e in events], list(range(model.n_iter_ + 1)))
        np.testing.assert_array_equal([e["loss"] for e in events], model.loss_history_)
        np.testing.assert_array_equal(model.coef_, baseline.coef_)
        self.assertEqual(model.intercept_, baseline.intercept_)
        self.assertLessEqual(events[-1]["gradient_norm"], model.tol)
        elapsed = [e["elapsed_seconds"] for e in events]
        self.assertTrue(all(t >= 0 for t in elapsed))
        self.assertTrue(all(a <= b for a, b in zip(elapsed, elapsed[1:])))

    def test_dung_sau_nam_buoc_va_fit_lai_duoc(self):
        events = []
        model = LogisticNumpy(class_weight="balanced").fit(self.X, self.y)
        with self.assertRaises(DungHuanLuyen):
            model.fit(self.X, self.y, on_progress=events.append,
                      should_stop=lambda: bool(events and events[-1]["iteration"] >= 5))
        self.assertEqual(events[-1]["iteration"], 5)
        self.assertIsNone(model.coef_)
        self.assertFalse(model.converged_)
        with self.assertRaises(RuntimeError):
            model.predict_proba(self.X)
        self.assertTrue(model.fit(self.X, self.y).converged_)
        with patch("models.logistic.loss_va_gradient") as loss:
            with self.assertRaises(DungHuanLuyen):
                model.fit(self.X, self.y, should_stop=lambda: True)
            loss.assert_not_called()

    def test_timeout_co_kiem_soat_khong_can_sleep(self):
        clock = [0.]
        model = LogisticNumpy()
        def progress(_):
            clock[0] = 2.
        with patch("models.logistic.perf_counter", side_effect=lambda: clock[0]):
            with self.assertRaises(TimeoutError):
                model.fit(self.X, self.y, on_progress=progress, max_seconds=1.)
        self.assertIsNone(model.coef_)
        self.assertFalse(model.converged_)

    def test_tu_choi_callback_va_gioi_han_sai(self):
        for options in [dict(on_progress=1), dict(should_stop=True), dict(max_seconds=0),
                        dict(max_seconds=-1), dict(max_seconds=np.inf), dict(max_seconds=True)]:
            with self.subTest(options=options), self.assertRaises(ValueError):
                LogisticNumpy().fit(self.X, self.y, **options)


if __name__ == "__main__":
    unittest.main()
