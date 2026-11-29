"""Đối chiếu PCA NumPy với sklearn full SVD, xử lý dấu và trị riêng bằng nhau."""

import json
from pathlib import Path

import numpy as np
import sklearn
from sklearn.decomposition import PCA

from models.giam_chieu import PCANumpy


def so_sanh_pca(a, b, X_train, X_check, tolerance=1e-8):
    """So hai PCA đã fit; không buộc cùng cơ sở nếu k cắt nhóm trị riêng bằng nhau.

    Ở biên suy biến, kiểm tra từng cơ sở trực chuẩn giữ phương sai tối ưu trên
    train. Khi đó không khẳng định phép chiếu/khôi phục của hai cơ sở là giống nhau.
    """
    X_train = np.asarray(X_train, dtype=float)
    X_check = np.asarray(X_check, dtype=float)
    k, d = a.components_.shape
    if b.components_.shape != (k, d):
        raise ValueError("Hai PCA phải có cùng số chiều.")
    centered = X_train - X_train.mean(axis=0)
    covariance = centered.T @ centered / (len(X_train) - 1)
    spectrum = np.linalg.eigvalsh(covariance)[::-1]
    boundary_tie = bool(k < d and np.isclose(spectrum[k-1], spectrum[k], rtol=1e-10, atol=1e-12))
    Pa, Pb = a.components_.T @ a.components_, b.components_.T @ b.components_
    errors = {
        "mean_max_abs_error": float(np.max(np.abs(a.mean_ - b.mean_))),
        "variance_max_abs_error": float(np.max(np.abs(a.explained_variance_ - b.explained_variance_))),
        "variance_ratio_max_abs_error": float(np.max(np.abs(a.explained_variance_ratio_ - b.explained_variance_ratio_))),
        "numpy_orthogonality_error": float(np.max(np.abs(a.components_ @ a.components_.T - np.eye(k)))),
        "sklearn_orthogonality_error": float(np.max(np.abs(b.components_ @ b.components_.T - np.eye(k)))),
        "numpy_optimal_variance_error": float(abs(np.trace(Pa @ covariance) - spectrum[:k].sum())),
        "sklearn_optimal_variance_error": float(abs(np.trace(Pb @ covariance) - spectrum[:k].sum())),
    }
    if not boundary_tie:
        errors["projector_max_abs_error"] = float(np.max(np.abs(Pa - Pb)))
        reconstructed_a = a.inverse_transform(a.transform(X_check))
        reconstructed_b = b.inverse_transform(b.transform(X_check))
        errors["reconstruction_max_abs_error"] = float(np.max(np.abs(reconstructed_a - reconstructed_b)))
    else:
        errors["projector_max_abs_error"] = None
        errors["reconstruction_max_abs_error"] = None
    return {
        "n_components": k, "n_features": d,
        "boundary_eigenvalue_tie": boundary_tie,
        "comparison": "optimal_variance_for_each_subspace" if boundary_tie else "projector_and_reconstruction",
        "tolerance": tolerance, **errors,
        "passed": bool(all(np.isfinite(value) and value <= tolerance
                           for value in errors.values() if value is not None)),
    }


def doi_chieu_pca(X_train, X_check, k):
    a = PCANumpy(k).fit(X_train)
    b = PCA(n_components=k, svd_solver="full", whiten=False).fit(X_train)
    return so_sanh_pca(a, b, X_train, X_check)


def chay_doi_chieu_pca():
    rng = np.random.default_rng(20262027)
    X = rng.normal(size=(120, 5)) * [4., 2., 1., .5, .2] + [10., -3., 2., 0., 1.]
    X_check = rng.normal(size=(30, 5)) + [10., -3., 2., 0., 1.]
    base = rng.normal(size=(80, 2))
    rank_deficient = np.column_stack([base[:, 0], base[:, 1], base[:, 0]+base[:, 1], np.zeros(80)])
    tied = np.array([[1., 0., 0.], [-1., 0., 0.], [0., 1., 0.], [0., -1., 0.]])
    cases = []
    for name, train, check, k in [
        ("distinct_variances", X, X_check, 3),
        ("rank_deficient", rank_deficient, rank_deficient[:10], 2),
        ("complete_tied_group", tied, tied, 2),
        ("cut_through_tied_group", tied, tied, 1),
    ]:
        cases.append({"case": name, **doi_chieu_pca(train, check, k)})
    return {
        "scope": "synthetic_pca_algorithm_check_not_stroke_evaluation",
        "seed": 20262027, "numpy_version": np.__version__, "sklearn_version": sklearn.__version__,
        "reference": "https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.PCA.html",
        "sklearn_solver": "full", "whiten": False,
        "cases": cases, "all_passed": all(case["passed"] for case in cases),
    }


if __name__ == "__main__":
    report = chay_doi_chieu_pca()
    path = Path(__file__).resolve().parents[1] / "results" / "validation" / "doi_chieu_pca.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print("ĐỐI CHIẾU PCA TRÊN DỮ LIỆU TỔNG HỢP, chưa dùng CSV Stroke.")
    for case in report["cases"]:
        print(f"{case['case']}: k={case['n_components']} Đạt={case['passed']}")
        print("  Sai lệch phương sai:", case["variance_max_abs_error"])
        if case["boundary_eigenvalue_tie"]:
            print("  k cắt nhóm trị riêng bằng nhau: kiểm tra phương sai tối ưu, không ép cùng cơ sở.")
        else:
            print("  Sai lệch không gian chiếu:", case["projector_max_abs_error"])
    print("Tất cả đạt:", report["all_passed"])
    print("Báo cáo:", path)
    if not report["all_passed"]:
        raise SystemExit("Có trường hợp PCA chưa đạt đối chiếu.")
