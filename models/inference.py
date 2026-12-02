"""Một luồng inference dùng các đối tượng gốc đã fit; không fit hoặc ghi dữ liệu."""

import numpy as np


def du_doan_goi(bundle, meta, X):
    Z = bundle["preprocessor"].transform(X)
    if list(Z.columns) != meta["transformed_features"]:
        raise ValueError("Thứ tự đặc trưng không khớp hiện vật.")
    Z = Z.to_numpy()
    if bundle["projection"] is not None:
        Z = bundle["projection"].transform(Z)
    model = bundle["model"]
    if not np.array_equal(model.classes_, [0,1]):
        raise ValueError("Sai thứ tự lớp.")
    probabilities = np.asarray(model.predict_proba(Z), dtype=float)
    if (probabilities.shape != (len(X),2) or not np.isfinite(probabilities).all()
            or (probabilities < 0).any() or (probabilities > 1).any()
            or not np.allclose(probabilities.sum(axis=1), 1.)):
        raise ValueError("Xác suất mô hình không hợp lệ.")
    calibrator = bundle["calibrator"]
    if (calibrator is None) != (meta["calibration"] == "none"):
        raise ValueError("Hiện vật và khai báo hiệu chuẩn không khớp.")
    positive = probabilities[:,1].copy() if calibrator is None else np.asarray(calibrator.predict(probabilities[:,1]), dtype=float)
    if (positive.shape != (len(X),) or not np.isfinite(positive).all()
            or (positive < 0).any() or (positive > 1).any()):
        raise ValueError("Xác suất sau hiệu chuẩn không hợp lệ.")
    return np.column_stack([1.-positive, positive])
