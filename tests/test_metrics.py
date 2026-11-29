"""Nghiệm tay, ties, endpoint và đối chiếu metrics với sklearn."""

import unittest

import numpy as np
from sklearn.metrics import (
    auc, average_precision_score, precision_recall_curve, precision_recall_fscore_support,
)

from models.metrics import (
    average_precision, chi_so_phan_loai, danh_gia_nhi_phan, duong_precision_recall, pr_auc_hinh_thang,
)


class MetricsTest(unittest.TestCase):
    def test_vi_du_tinh_tay_phan_biet_auc_va_ap(self):
        y, scores = [0, 0, 1, 1], [.1, .4, .35, .8]
        result = danh_gia_nhi_phan(y, scores)
        self.assertEqual([result[k] for k in ["tp", "fp", "tn", "fn"]], [1, 0, 2, 1])
        self.assertEqual(result["precision"], 1.)
        self.assertEqual(result["recall"], .5)
        self.assertAlmostEqual(result["f1"], 2/3)
        self.assertAlmostEqual(result["pr_auc_trapezoid"], 19/24)
        self.assertAlmostEqual(result["average_precision"], 5/6)

    def test_diem_hang_va_ties_khong_phu_thuoc_thu_tu_mau(self):
        y = np.array([0, 1, 0, 0])
        scores = np.ones(4)
        self.assertAlmostEqual(average_precision(y, scores), .25)
        self.assertAlmostEqual(pr_auc_hinh_thang(y, scores), .625)
        y, scores = np.array([0, 1, 0, 1, 0]), np.array([.2, .8, .8, .2, .5])
        order = [3, 2, 4, 1, 0]
        for a, b in zip(duong_precision_recall(y, scores), duong_precision_recall(y[order], scores[order])):
            np.testing.assert_array_equal(a, b)

    def test_khop_sklearn_duong_pr_auc_ap_va_metrics_nguong(self):
        rng = np.random.default_rng(17)
        cases = [([0, 1], [0., 1.]), ([0, 1], [1., 0.]), ([1, 1, 1], [0., .5, 1.]),
                 ([0, 0, 1, 1], [0., 0., 0., 0.])]
        for _ in range(12):
            y = rng.integers(0, 2, size=100)
            scores = np.round(rng.normal(size=100), 1)  # Nhiều điểm trùng, không bắt buộc là xác suất.
            cases.append((y, scores))
        for i, (y, scores) in enumerate(cases):
            with self.subTest(case=i):
                precision, recall, thresholds = precision_recall_curve(y, scores, drop_intermediate=False)
                actual = duong_precision_recall(y, scores)
                for a, b in zip(actual, [precision, recall, thresholds]):
                    np.testing.assert_allclose(a, b, atol=1e-14)
                self.assertAlmostEqual(pr_auc_hinh_thang(y, scores), auc(recall, precision), places=14)
                self.assertAlmostEqual(average_precision(y, scores), average_precision_score(y, scores), places=14)
                result = danh_gia_nhi_phan(y, scores)
                p, r, f, _ = precision_recall_fscore_support(
                    y, np.asarray(scores) >= .5, average="binary", zero_division=0)
                np.testing.assert_allclose([result["precision"], result["recall"], result["f1"]], [p, r, f])

    def test_khong_doan_duong_va_dung_nguong(self):
        result = chi_so_phan_loai([0, 1], [0, 0])
        self.assertEqual([result[k] for k in ["precision", "recall", "f1"]], [0., 0., 0.])
        at_threshold = danh_gia_nhi_phan([0, 1], [.4, .5], threshold=.5)
        self.assertEqual(at_threshold["tp"], 1)

    def test_tu_choi_dau_vao_sai_va_pr_khong_co_lop_duong(self):
        for y, scores in [([], []), ([0, 2], [.1, .2]), ([0, 1], [np.nan, .2]),
                          ([0, 1], [np.inf, 1.]), ([0, 1], [.1]), ([0, 0], [.1, .2])]:
            with self.subTest(y=y, scores=scores), self.assertRaises(ValueError):
                danh_gia_nhi_phan(y, scores)
        with self.assertRaises(ValueError):
            danh_gia_nhi_phan([0, 1], [.1, .8], threshold=np.inf)


if __name__ == "__main__":
    unittest.main()
