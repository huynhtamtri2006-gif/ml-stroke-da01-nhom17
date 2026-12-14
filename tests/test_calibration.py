"""Kiểm tra nghiệm tay trước, đối chiếu thư viện chỉ trong test."""

from copy import deepcopy
import json
import unittest

import numpy as np
from sklearn.calibration import calibration_curve
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import brier_score_loss

from models.calibration import PAVACalibrator, brier_score, reliability_table


class CalibrationTest(unittest.TestCase):
    def test_brier_nghiem_tay_perfect_wrong_weighted_va_sklearn(self):
        y, p = [0,1,1], [.2,.5,.8]
        self.assertAlmostEqual(brier_score(y,p), .11)
        self.assertEqual(brier_score([0,1],[0.,1.]), 0.)
        self.assertEqual(brier_score([0,1],[1.,0.]), 1.)
        self.assertAlmostEqual(brier_score([0,1],[.2,.5],[1,3]), (.04+3*.25)/4)
        rng = np.random.default_rng(24)
        for _ in range(10):
            y, p, w = rng.integers(0,2,100), rng.random(100), rng.uniform(.1,3,100)
            self.assertAlmostEqual(brier_score(y,p), brier_score_loss(y,p,pos_label=1,scale_by_half=True), places=14)
            self.assertAlmostEqual(brier_score(y,p,w), brier_score_loss(y,p,sample_weight=w,pos_label=1,scale_by_half=True), places=14)

    def test_reliability_bien_0_1_ties_bin_rong_va_tong_so_mau(self):
        y, p = [0,1,0,1,1], [0.,.25,.5,.75,1.]
        table = reliability_table(y,p,n_bins=4)
        self.assertEqual([r["n"] for r in table], [2,1,1,1])
        self.assertEqual([r["n_positive"] for r in table], [1,0,1,1])
        self.assertEqual(table[0]["mean_probability"], .125)
        self.assertEqual(table[0]["fraction_positive"], .5)
        self.assertAlmostEqual(sum(r["n"]*r["brier"] for r in table)/5, brier_score(y,p))
        sparse = reliability_table([0,1],[0.,1.],n_bins=4)
        self.assertEqual([r["n"] for r in sparse], [1,0,0,1])
        self.assertIsNone(sparse[1]["mean_probability"])
        self.assertIsNone(sparse[1]["fraction_positive"])
        self.assertIsNone(sparse[1]["brier"])
        self.assertEqual(reliability_table(y,p,n_bins=1)[0]["n"],5)

    def test_reliability_khop_sklearn_uniform_ke_ca_bien_va_diem_hang(self):
        rng = np.random.default_rng(240)
        for p in (np.linspace(0,1,21), np.full(50,.5), np.round(rng.random(200),2)):
            y = rng.integers(0,2,len(p))
            for bins in (1,4,10):
                rows = reliability_table(y,p,n_bins=bins)
                nonempty = [r for r in rows if r["n"]]
                fraction, mean = calibration_curve(y,p,n_bins=bins,strategy="uniform",pos_label=1)
                np.testing.assert_allclose([r["fraction_positive"] for r in nonempty], fraction, atol=1e-14)
                np.testing.assert_allclose([r["mean_probability"] for r in nonempty], mean, atol=1e-14)
                self.assertEqual(sum(r["n"] for r in rows), len(p))

    def test_pava_nghiem_tay_gop_nhieu_khoi_noi_suy_va_clip(self):
        p, y = [.1,.4,.6,.9], [0,1,0,1]
        model = PAVACalibrator().fit(p,y)
        np.testing.assert_array_equal(model.predict(p), [0.,.5,.5,1.])
        np.testing.assert_allclose(model.predict([0.,.2,.5,.8,1.]), [0.,1/6,.5,5/6,1.], atol=1e-14)
        cascade = PAVACalibrator().fit([0,.2,.4,.6,.8], [0,1,0,0,1])
        np.testing.assert_allclose(cascade.predict([0,.2,.4,.6,.8]), [0,1/3,1/3,1/3,1])
        descending = PAVACalibrator().fit([0,.2,.4,.6,.8,1], [1,1,1,0,0,0])
        np.testing.assert_array_equal(descending.predict([0,.5,1]), [.5,.5,.5])

    def test_ties_weighted_hoan_vi_va_score_hang_mot_lop(self):
        model = PAVACalibrator().fit([.1,.1,.8], [0,1,1], [1,3,1])
        np.testing.assert_array_equal(model.predict([.1,.1,.8]), [.75,.75,1.])
        p, y, w = np.array([.1,.1,.8]), np.array([0,1,1]), np.array([1,3,1])
        reverse = PAVACalibrator().fit(p[::-1],y[::-1],w[::-1])
        np.testing.assert_array_equal(model.predict([0,.3,1]),reverse.predict([0,.3,1]))
        # Thang trọng số rất lớn không gây tràn tổng, nghiệm không đổi.
        huge = PAVACalibrator().fit(p,y,w*1e300)
        np.testing.assert_allclose(model.predict(p),huge.predict(p),atol=1e-14)
        constant = PAVACalibrator().fit([.4,.4,.4],[0,0,1])
        np.testing.assert_array_equal(constant.predict([0.,.4,1.]),np.full(3,1/3))
        for label in (0,1):
            single = PAVACalibrator().fit([.2,.6,.8],[label]*3)
            np.testing.assert_array_equal(single.predict([0,.5,1]), [label]*3)

    def test_pava_khop_sklearn_va_don_dieu_tren_diem_chua_fit(self):
        rng = np.random.default_rng(241)
        grid = np.linspace(0,1,201)
        for case in range(15):
            p, y = np.round(rng.random(120),2), rng.integers(0,2,120)
            w = None if case % 2 else rng.uniform(.2,4,len(y))
            model = PAVACalibrator().fit(p,y,w)
            reference = IsotonicRegression(increasing=True,out_of_bounds="clip",y_min=0,y_max=1).fit(p,y,sample_weight=w)
            np.testing.assert_allclose(model.predict(grid),reference.predict(grid),atol=2e-14,rtol=1e-13)
            self.assertTrue((np.diff(model.predict(grid)) >= 0).all())
            self.assertLessEqual(brier_score(y,model.predict(p),w), brier_score(y,p,w)+1e-14)

    def test_predict_khong_fit_khong_nhan_y_khong_doi_input_trang_thai(self):
        p, y = np.array([.1,.4,.6,.9]), np.array([0,1,0,1])
        p_before, y_before = p.copy(), y.copy()
        model = PAVACalibrator().fit(p,y)
        saved = deepcopy(model.to_dict())
        for query in ([.2,.8], [0.,1.], [.9,.1,.9]):
            model.predict(query)
        self.assertEqual(model.to_dict(),saved)
        np.testing.assert_array_equal(p,p_before)
        np.testing.assert_array_equal(y,y_before)
        # Hàm predict không có đối số nhãn evaluation để học lại ánh xạ.
        with self.assertRaises(TypeError):
            model.predict([.2,.8], [0,1])

    def test_save_load_tham_so_so_hoc_va_chan_cau_truc_sai(self):
        model = PAVACalibrator().fit([.1,.4,.6,.9],[0,1,0,1])
        saved = json.loads(json.dumps(model.to_dict(),allow_nan=False))
        restored = PAVACalibrator.from_dict(saved)
        np.testing.assert_array_equal(model.predict(np.linspace(0,1,101)),restored.predict(np.linspace(0,1,101)))
        for key,value in (("schema_version",99),("n_fit",True),("method","wrong"),
                          ("x_thresholds",[.1,.1]),("y_thresholds",[.9,.1,.2,.3])):
            bad = deepcopy(saved)
            bad[key] = value
            with self.subTest(key=key),self.assertRaises(ValueError):
                PAVACalibrator.from_dict(bad)
        restored.x_thresholds_[0] = 0.
        self.assertEqual(saved["x_thresholds"][0], .1)

    def test_du_lieu_sai_chua_fit_va_refit_loi_xoa_trang_thai_cu(self):
        with self.assertRaises(RuntimeError):
            PAVACalibrator().predict([.5])
        with self.assertRaises(RuntimeError):
            PAVACalibrator().to_dict()
        cases = [([],[]),([0,2],[.1,.2]),([0,1],[.1]),([0,1],[np.nan,.3]),
                 ([0,1],[-.1,.3]),([0,1],[.2,1.1]),([0,1],[[.1,.2]]),([0,1],[.1,1j])]
        for y,p in cases:
            with self.subTest(y=y,p=p):
                for fun in (brier_score,reliability_table):
                    with self.assertRaises(ValueError):
                        fun(y,p)
                model = PAVACalibrator().fit([0,1],[0,1])
                with self.assertRaises(ValueError):
                    model.fit(p,y)
                with self.assertRaises(RuntimeError):
                    model.predict([.5])
        for bins in (0,-1,True,2.5):
            with self.assertRaises(ValueError):
                reliability_table([0,1],[.2,.8],n_bins=bins)
        for weights in ([0,1],[-1,1],[1], [np.nan,1], [np.inf,1]):
            with self.assertRaises(ValueError):
                brier_score([0,1],[.2,.8],weights)
            with self.assertRaises(ValueError):
                PAVACalibrator().fit([.2,.8],[0,1],weights)


if __name__ == "__main__":
    unittest.main()
