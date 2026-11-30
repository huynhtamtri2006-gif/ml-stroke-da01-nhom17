"""Các baseline DA01-018; chuẩn hóa objective L2 giữa NumPy và sklearn."""

import warnings

import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression

from experiments.cau_hinh import RF_N_ESTIMATORS
from models.logistic import LogisticNumpy, trong_so_can_bang


def fit_baseline(model_id, X, y, params, seed):
    """Chỉ nhận train đã biến đổi; trả mô hình và cấu hình thực dùng ở lượt fit."""
    X, y = np.asarray(X, dtype=float), np.asarray(y)
    if (X.ndim != 2 or min(X.shape) == 0 or not np.isfinite(X).all()
            or y.shape != (len(X),) or not np.isin(y, [0, 1]).all()
            or set(y.tolist()) != {0, 1}):
        raise ValueError("Train cần X hữu hạn và đủ hai nhãn 0/1.")
    if model_id == "always_negative":
        if params:
            raise ValueError("Baseline toàn âm không có siêu tham số.")
        model = DummyClassifier(strategy="constant", constant=0)
        config = {"strategy": "constant", "constant": 0}
    elif model_id in ("logistic_numpy_unweighted", "logistic_numpy_balanced", "logistic_sklearn_balanced"):
        if set(params) != {"l2"} or not np.isfinite(params["l2"]) or params["l2"] <= 0:
            raise ValueError("Cần L2 dương và hữu hạn.")
        l2 = float(params["l2"])
        if model_id.startswith("logistic_numpy_"):
            weight = "balanced" if model_id == "logistic_numpy_balanced" else None
            model = LogisticNumpy(l2=l2, class_weight=weight, tol=1e-7, max_iter=20000)
            config = {"l2": l2, "class_weight": weight, "tol": 1e-7, "max_iter": 20000}
        else:
            total = float(trong_so_can_bang(y).sum())
            C = 1. / (l2 * total)
            model = LogisticRegression(C=C, solver="lbfgs", fit_intercept=True,
                                       class_weight="balanced", max_iter=20000, tol=1e-10)
            config = {"l2": l2, "C": C, "sum_sample_weight": total, "class_weight": "balanced",
                      "solver": "lbfgs", "fit_intercept": True, "tol": 1e-10, "max_iter": 20000}
    elif model_id == "random_forest_balanced":
        if set(params) != {"max_depth", "min_samples_leaf"}:
            raise ValueError("Thiếu/sai cấu hình Random Forest.")
        config = {**params, "n_estimators": RF_N_ESTIMATORS, "class_weight": "balanced",
                  "max_features": "sqrt", "random_state": seed, "n_jobs": 1,
                  "criterion": "gini", "bootstrap": True}
        model = RandomForestClassifier(**config)
    else:
        raise ValueError("Baseline không được hỗ trợ.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        model.fit(X, y)
    if isinstance(model, LogisticNumpy) and not model.converged_:
        raise RuntimeError("Logistic NumPy chưa hội tụ; không ghi kết quả hoàn tất.")
    if not np.array_equal(model.classes_, [0, 1]):
        raise ValueError("Thứ tự lớp phải là [0, 1].")
    return model, config


def diem_lop_1(model, X):
    probabilities = np.asarray(model.predict_proba(X), dtype=float)
    if (probabilities.shape != (len(X), 2) or not np.isfinite(probabilities).all()
            or (probabilities < 0).any() or (probabilities > 1).any()
            or not np.allclose(probabilities.sum(axis=1), 1.)):
        raise ValueError("Đầu ra xác suất baseline không hợp lệ.")
    return probabilities[:, 1]
