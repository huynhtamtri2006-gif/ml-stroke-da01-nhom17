"""Đối chiếu thuật toán Logistic trên dữ liệu tổng hợp, không dùng CSV Stroke."""

import json
from pathlib import Path
import warnings

import numpy as np
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression

from models.logistic import LogisticNumpy, loss_va_gradient, sigmoid, trong_so_can_bang


def doi_chieu_logistic(X_train, y_train, X_kiem_tra, l2=0.1, class_weight=None):
    """So xác suất sau khi khớp objective; không phải đo chất lượng phân loại.

    NumPy: mean có trọng số của BCE + l2/2 * ||w||².
    sklearn lbfgs: mean có trọng số của BCE + ||w||²/(2*C*sum(s)).
    Vì vậy C = 1/(l2*sum(s)). Không phạt bias ở cả hai bên.
    """
    if not np.isscalar(l2) or not np.isfinite(l2) or l2 <= 0:
        raise ValueError("Đối chiếu này yêu cầu L2 hữu hạn và dương.")
    numpy_model = LogisticNumpy(l2=l2, class_weight=class_weight,
                                tol=1e-8, max_iter=20000).fit(X_train, y_train)
    if not numpy_model.converged_:
        raise RuntimeError("NumPy chưa hội tụ; chưa thể xác nhận đối chiếu.")
    y_train = np.asarray(y_train)
    s = trong_so_can_bang(y_train) if class_weight == "balanced" else None
    tong = float(s.sum()) if s is not None else float(y_train.size)
    C = 1.0 / (l2 * tong)
    sklearn_model = LogisticRegression(
        C=C, solver="lbfgs", fit_intercept=True,
        class_weight=class_weight, tol=1e-10, max_iter=20000,
    )
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        sklearn_model.fit(X_train, y_train)
    if not np.array_equal(sklearn_model.classes_, [0, 1]):
        raise ValueError("Thứ tự lớp sklearn không khớp [0, 1].")
    p_numpy = numpy_model.predict_proba(X_kiem_tra)[:, 1]
    if p_numpy.size == 0:
        raise ValueError("Cần mẫu kiểm tra để so xác suất.")
    p_sklearn = sklearn_model.predict_proba(X_kiem_tra)[:, 1]
    mae = float(np.mean(np.abs(p_numpy - p_sklearn)))
    loss_numpy, _, _ = loss_va_gradient(
        X_train, y_train, numpy_model.coef_, numpy_model.intercept_, l2, s)
    loss_sklearn, gw, gb = loss_va_gradient(
        X_train, y_train, sklearn_model.coef_[0], sklearn_model.intercept_[0], l2, s)
    return {
        "class_weight": class_weight, "l2": float(l2), "sklearn_C": C,
        "sum_sample_weight": tong, "n_train": int(y_train.size),
        "n_probability_check": int(p_numpy.size),
        "numpy_converged": bool(numpy_model.converged_),
        "numpy_n_iter": numpy_model.n_iter_,
        "sklearn_n_iter": int(sklearn_model.n_iter_[0]),
        "numpy_gradient_norm": numpy_model.gradient_norm_,
        "sklearn_gradient_norm_same_objective": float(np.linalg.norm(np.r_[gw, gb])),
        "loss_numpy": loss_numpy, "loss_sklearn_same_objective": loss_sklearn,
        "probability_mae": mae,
        "probability_max_abs_error": float(np.max(np.abs(p_numpy - p_sklearn))),
        "criterion": "probability_mae < 0.001 after convergence",
        "passed": bool(mae < 1e-3),
    }


def tao_du_lieu_minh_hoa(seed=20262027):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(320, 5))
    p = sigmoid(X @ np.array([.9, -.7, .4, .2, -.3]) - 1.8)
    y = (rng.random(320) < p).astype(int)
    return X[:240], y[:240], X[240:]


def chay_doi_chieu():
    X, y, X_check = tao_du_lieu_minh_hoa()
    cases = [doi_chieu_logistic(X, y, X_check, l2=l2, class_weight=weight)
             for weight in [None, "balanced"] for l2 in [.01, .1, .5]]
    return {
        "scope": "synthetic_algorithm_check_not_stroke_model_evaluation",
        "seed": 20262027, "numpy_version": np.__version__,
        "sklearn_version": sklearn.__version__,
        "training_class_counts": {str(k): int((y == k).sum()) for k in [0, 1]},
        "objective": "sum(s*BCE)/sum(s) + l2/2*||w||^2; bias unpenalized",
        "reference": "https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression",
        "cases": cases, "all_passed": all(case["passed"] for case in cases),
    }


if __name__ == "__main__":
    report = chay_doi_chieu()
    path = Path(__file__).resolve().parents[1] / "results" / "validation" / "doi_chieu_logistic.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print("ĐỐI CHIẾU TRÊN DỮ LIỆU TỔNG HỢP, chưa đánh giá mô hình Stroke.")
    for case in report["cases"]:
        print(f"Trọng số={str(case['class_weight']):8s} L2={case['l2']:.2f} "
              f"MAE xác suất={case['probability_mae']:.10f} Đạt={case['passed']}")
    print("Tất cả đạt:", report["all_passed"])
    print("Báo cáo:", path)
    if not report["all_passed"]:
        raise SystemExit("Có cấu hình chưa đạt tiêu chí đối chiếu.")
