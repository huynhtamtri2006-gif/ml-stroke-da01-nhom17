"""Đối chiếu Fisher LDA với hướng phân biệt sklearn lsqr cùng covariance/prior."""

import json
from pathlib import Path

import numpy as np
import sklearn
from sklearn.covariance import EmpiricalCovariance
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

from models.giam_chieu import LDANumpy
from models.thu_lda_minh_hoa import tao_vi_du_lda


class CovarianceCongRidge:
    """Estimator tham chiếu: covariance sklearn của mỗi lớp + ridge*I.

    Sklearn lấy tổng có trọng số theo prior, nên covariance chung là S_W/n + ridge*I.
    Không truyền ridge như tham số shrinkage vì hai định nghĩa khác nhau.
    """

    def __init__(self, ridge):
        self.ridge = ridge

    def fit(self, X, y=None):
        empirical = EmpiricalCovariance().fit(X)
        self.covariance_ = empirical.covariance_ + self.ridge * np.eye(X.shape[1])
        return self


def cosine_tuyet_doi(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if (a.ndim != 1 or a.shape != b.shape or not a.size
            or not np.isfinite(a).all() or not np.isfinite(b).all()):
        raise ValueError("Cần hai vector hữu hạn cùng kích thước.")
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0 or not np.isfinite(na*nb):
        raise ValueError("Hướng phải có độ dài hữu hạn và khác 0.")
    return float(np.clip(abs((a/na) @ (b/nb)), 0., 1.))


def doi_chieu_lda(X, y, X_check, ridge=0.):
    lda = LDANumpy(ridge=ridge).fit(X, y)
    reference = LinearDiscriminantAnalysis(
        solver="lsqr", priors=lda.priors_.copy(),
        covariance_estimator=CovarianceCongRidge(ridge) if ridge > 0 else None,
    ).fit(X, y)
    direction = reference.coef_[0].copy()
    cosine = cosine_tuyet_doi(lda.components_[0], direction)
    direction /= np.linalg.norm(direction)
    if direction @ lda.components_[0] < 0:
        direction *= -1
    expected_covariance = lda.within_covariance_ + ridge*np.eye(lda.n_features_in_)
    cov_error = float(np.max(np.abs(reference.covariance_ - expected_covariance)))
    # lsqr không có transform: so tọa độ tâm hóa tính từ hướng coef_, chuẩn hóa cùng độ dài.
    projected_reference = (np.asarray(X_check) - lda.mean_) @ direction[:, None]
    projection_error = float(np.max(np.abs(lda.transform(X_check) - projected_reference)))
    return {
        "n_train": len(X), "n_features": lda.n_features_in_, "within_rank": lda.rank_,
        "ridge": float(ridge), "priors": lda.priors_.tolist(),
        "covariance_definition": "S_W/n + ridge*I; empirical class priors",
        "reference_solver": "lsqr", "reference_direction": "coef_[0] normalized to unit length",
        "reference_projection": "explicit centered projection, not sklearn transform()",
        "cosine_abs": cosine, "cosine_required": .999,
        "covariance_max_abs_error": cov_error,
        "aligned_projection_max_abs_error": projection_error,
        "passed": bool(cosine >= .999 and cov_error <= 1e-10 and projection_error <= 1e-8),
    }


def chay_doi_chieu_lda():
    X, y = tao_vi_du_lda()
    rng = np.random.default_rng(20262027)
    imbalanced = np.vstack([rng.normal(size=(120, 4)),
                            rng.normal(size=(30, 4)) * [1.5, .7, 1., 2.] + [1., 2., .5, -1.]])
    y_imbalanced = np.array([0]*120 + [1]*30)
    deficient = np.column_stack([X, X.sum(axis=1)])
    null_signal = np.array([[0., 0.], [1., 0.], [3., 1.], [4., 1.]])
    cases = []
    for name, train, labels, check, ridge in [
        ("six_sample_full_rank", X, y, X, 0.),
        ("imbalanced_empirical_priors", imbalanced, y_imbalanced, rng.normal(size=(20, 4)), 0.),
        ("rank_deficient_pseudoinverse", deficient, y, deficient, 0.),
        ("null_space_with_ridge", null_signal, np.array([0, 0, 1, 1]), null_signal, .05),
    ]:
        cases.append({"case": name, **doi_chieu_lda(train, labels, check, ridge)})
    return {
        "scope": "synthetic_lda_direction_check_not_stroke_evaluation",
        "seed": 20262027, "numpy_version": np.__version__, "sklearn_version": sklearn.__version__,
        "reference": "https://scikit-learn.org/stable/modules/lda_qda.html",
        "cases": cases, "all_passed": all(case["passed"] for case in cases),
    }


if __name__ == "__main__":
    report = chay_doi_chieu_lda()
    path = Path(__file__).resolve().parents[1] / "results" / "validation" / "doi_chieu_lda.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print("ĐỐI CHIẾU HƯỚNG LDA TRÊN DỮ LIỆU TỔNG HỢP, chưa dùng CSV Stroke.")
    for case in report["cases"]:
        print(f"{case['case']}: cosine tuyệt đối={case['cosine_abs']:.12f}, Đạt={case['passed']}")
    print("Tất cả đạt:", report["all_passed"])
    print("Báo cáo:", path)
    if not report["all_passed"]:
        raise SystemExit("Có trường hợp LDA chưa đạt đối chiếu.")
