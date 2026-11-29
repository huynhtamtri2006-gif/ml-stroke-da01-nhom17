"""Đọc/kiểm tra hiện vật Giảm chiều, không fit khi mở app."""

import hashlib
import json
from pathlib import Path

import numpy as np

from data.nap import nap_du_lieu
from data.thu_tien_xu_ly import kiem_tra_ban_chia

HINH = {"variance": "phuong_sai_pca.png", "pca_scatter": "pca_pc1_pc2.png",
        "pca_coefficients": "he_so_pca.png", "lda_distribution": "phan_bo_lda.png"}
TEP = {*HINH.values(), "toa_do_pca.csv", "toa_do_lda.csv", "giam_chieu.json"}


def doc_giam_chieu(folder, csv, split):
    """Từ chối schema/hash sai, non-finite hoặc chỉ số có chứa test cuối."""
    raw, holdout_raw = Path(csv).read_bytes(), Path(split).read_bytes()
    p = json.loads((Path(folder) / "giam_chieu.json").read_text(encoding="utf-8"))
    holdout = json.loads(holdout_raw)
    X, _ = nap_du_lieu(csv)
    source_hash, split_hash = hashlib.sha256(raw).hexdigest(), hashlib.sha256(holdout_raw).hexdigest()
    kiem_tra_ban_chia(holdout, len(X), source_hash)
    if (type(p["schema_version"]) is not int or p["schema_version"] != 1
            or p["scope"] != "train_demo_projection_not_cv_or_classification_performance"
            or p["source_sha256"] != source_hash or p["holdout_manifest_sha256"] != split_hash
            or p["n_test_used"] != 0 or p["n_test_reserved"] != len(holdout["test_indices"])):
        raise ValueError("Schema, phạm vi hoặc nguồn hiện vật không khớp.")
    train, val = p["train_indices"], p["validation_indices"]
    if (not isinstance(train, list) or not isinstance(val, list)
            or any(type(i) is not int for i in train + val)
            or len(train + val) != len(set(train + val))
            or set(train + val) != set(holdout["development_indices"])
            or len(train) != p["n_train"] or len(val) != p["n_validation"] or min(len(train), len(val)) < 2):
        raise ValueError("Chỉ số train/validation không hợp lệ.")
    names = p["feature_names"]
    if (not isinstance(names, list) or not 2 <= len(names) <= 100
            or any(not isinstance(n, str) or not n for n in names) or len(set(names)) != len(names)):
        raise ValueError("Tên đặc trưng không hợp lệ.")
    d = len(names)
    ratios = np.asarray(p["pca"]["explained_variance_ratio"], dtype=float)
    variances = np.asarray(p["pca"]["explained_variance"], dtype=float)
    components = np.asarray(p["pca"]["components"], dtype=float)
    lda = np.asarray(p["lda"]["components"], dtype=float)
    if (p["pca"]["n_features"] != d or ratios.shape != (d,) or variances.shape != (d,)
            or components.shape != (d, d) or lda.shape != (1, d)
            or not all(np.isfinite(a).all() for a in (ratios, variances, components, lda))
            or (ratios < 0).any() or (variances < 0).any() or variances.sum() <= 0
            or not np.isclose(ratios.sum(), 1.)
            or not np.allclose(ratios, variances / variances.sum())
            or (np.diff(variances) > 1e-10).any()
            or not np.allclose(components @ components.T, np.eye(d), atol=1e-8)
            or not np.isclose(np.linalg.norm(lda), 1.)):
        raise ValueError("Phương sai hoặc hệ số hướng không hợp lệ.")
    if (type(p["pca"]["train_rank"]) is not int or not 0 < p["pca"]["train_rank"] <= d
            or not np.isfinite(p["lda"]["ridge"]) or p["lda"]["ridge"] < 0
            or p["pca"]["coefficient_definition"] != "unit_eigenvectors_in_preprocessed_feature_space"):
        raise ValueError("Thông tin PCA/LDA không hợp lệ.")
    for target in (.8, .9, .95):
        entry = p["pca"]["thresholds"][f"{target:.2f}"]
        k = int(np.searchsorted(np.cumsum(ratios), target) + 1)
        if entry["k"] != k or not np.isclose(entry["cumulative_variance_ratio"], ratios[:k].sum()):
            raise ValueError("Ngưỡng phương sai không khớp.")
    if p["images"] != HINH or set(p["artifact_sha256"]) != TEP - {"giam_chieu.json"}:
        raise ValueError("Danh sách hiện vật không đúng schema.")
    if Path(csv).read_bytes() != raw or Path(split).read_bytes() != holdout_raw:
        raise ValueError("Nguồn thay đổi trong lúc đọc.")
    return p
