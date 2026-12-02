"""Inference bằng các lớp gốc; joblib tiền xử lý chỉ từ thư mục cục bộ tin cậy."""

import hashlib
import io
import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split

from data.chia_du_lieu import SEED
from data.nap import nap_du_lieu
from data.thu_tien_xu_ly import kiem_tra_ban_chia
from data.tien_xu_ly import MaHoaDacTrung, ChuanHoaCotSo, BoTienXuLy
from models.logistic import LogisticNumpy
from models.giam_chieu import PCANumpy, LDANumpy
from models.luu_mo_hinh import _versions
from models.metrics import danh_gia_nhi_phan

KET_QUA = Path(__file__).resolve().parents[1]/"results"/"threshold"
TEP = {"nguong.json", "pipeline.json", "validation.csv"}
HIEN_VAT = {"pipeline.json", "validation.csv", "preprocessor.joblib"}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def kiem_tra_pipeline(p):
    expected = MaHoaDacTrung.COT_SO + [f"{col}_{v}" for col, values in MaHoaDacTrung.MUC_PHAN_LOAI.items() for v in values]
    if (p["feature_names"] != expected or p["categories"] != MaHoaDacTrung.MUC_PHAN_LOAI
            or p["config"] != {"l2": .1, "class_weight": "balanced", "calibration": "none", "selection": "fixed_demo_not_tuned"}):
        raise ValueError("Cấu hình/schema không tương thích.")
    for group in ("mean", "scale"):
        if set(p[group]) != set(ChuanHoaCotSo.COT_CHUAN_HOA):
            raise ValueError("Sai thống kê chuẩn hóa.")
        values = np.array(list(p[group].values()), dtype=float)
        if not np.isfinite(values).all() or (group == "scale" and (values <= 0).any()):
            raise ValueError("Thống kê chuẩn hóa không hợp lệ.")
    for key, shape in (("coef", (21,)), ("intercept", ()), ("pca_mean", (21,)), ("pca_components", (2,21)),
                       ("lda_mean", (21,)), ("lda_components", (1,21)), ("bmi_median", ())):
        value = np.asarray(p[key], dtype=float)
        if value.shape != shape or not np.isfinite(value).all():
            raise ValueError("Sai kích thước/tham số không hữu hạn.")
    if p["bmi_median"] < 0 or not np.allclose(np.array(p["pca_components"])@np.array(p["pca_components"]).T, np.eye(2), atol=1e-10):
        raise ValueError("Sai trung vị/PCA.")
    if not np.isclose(np.linalg.norm(p["lda_components"]), 1., atol=1e-10) or p["lda_ridge"] != 1e-6:
        raise ValueError("Sai hướng/ridge LDA.")


def gan_doi_tuong_goc(p, preprocessor):
    """Nạp trạng thái đã học; không gọi fit hoặc tự tính công thức preprocessing."""
    kiem_tra_pipeline(p)
    if type(preprocessor) is not BoTienXuLy or preprocessor.feature_names_ != p["feature_names"]:
        raise ValueError("Cần bộ tiền xử lý gốc đã fit, đúng thứ tự đặc trưng.")
    if (preprocessor.bmi_ is None or preprocessor.chuan_hoa_ is None or preprocessor.ma_hoa_ is None
            or preprocessor.bmi_.trung_vi_ != p["bmi_median"]
            or preprocessor.chuan_hoa_.mean_.to_dict() != p["mean"]
            or preprocessor.chuan_hoa_.scale_.to_dict() != p["scale"]):
        raise ValueError("Thống kê tiền xử lý không khớp metadata.")
    categories = [a.tolist() for a in preprocessor.ma_hoa_.encoder_.categories_]
    if categories != list(p["categories"].values()):
        raise ValueError("Schema one-hot không khớp.")
    model = LogisticNumpy(l2=.1,class_weight="balanced")
    model.coef_, model.intercept_ = np.array(p["coef"]), p["intercept"]
    model.n_features_in_, model.classes_ = 21, np.array([0,1])
    pca, lda = PCANumpy(2), LDANumpy(ridge=p["lda_ridge"])
    for obj,key in ((pca,"pca"),(lda,"lda")):
        obj.mean_, obj.components_ = np.array(p[f"{key}_mean"]), np.array(p[f"{key}_components"])
        obj.n_features_in_ = 21
    return {**p,"_preprocessor":preprocessor,"_model":model,"_pca":pca,"_lda":lda}


def bien_doi(p, X):
    Z = p["_preprocessor"].transform(X)
    if list(Z.columns) != p["feature_names"]:
        raise ValueError("Thứ tự đặc trưng không khớp hiện vật.")
    return Z.to_numpy()


def chieu_diem(p, X):
    Z = bien_doi(p, X)
    with np.errstate(over="raise", invalid="raise"):
        scores = p["_model"].predict_proba(Z)[:,1]
        pca = p["_pca"].transform(Z)
        lda = p["_lda"].transform(Z)
    values = np.column_stack([scores, pca, lda])
    if not np.isfinite(values).all():
        raise ValueError("Inference không hữu hạn.")
    return values


def doc_nguong(folder, csv, split):
    folder = Path(folder)
    meta = json.loads((folder/"nguong.json").read_bytes())
    raw_csv, raw_split = Path(csv).read_bytes(), Path(split).read_bytes()
    if (meta["schema_version"] != 2 or meta["versions"] != _versions()
            or meta["scope"] != "demo_validation_threshold_exploration_not_final_test"
            or meta["model_id"] != "logistic_balanced_demo_threshold" or meta["n_test_used"] != 0
            or meta["default_threshold"] != .5 or meta["calibration"] != "none"
            or meta["source_sha256"] != sha(raw_csv) or meta["holdout_manifest_sha256"] != sha(raw_split)
            or set(meta["artifact_sha256"]) != HIEN_VAT):
        raise ValueError("Báo cáo không khớp giao thức/nguồn.")
    artifacts = {name: (folder/name).read_bytes() for name in meta["artifact_sha256"]}
    if any(sha(raw) != meta["artifact_sha256"][name] for name, raw in artifacts.items()):
        raise ValueError("Hiện vật đã thay đổi.")
    p = json.loads(artifacts["pipeline.json"])
    kiem_tra_pipeline(p)
    X, y = nap_du_lieu(csv)
    manifest = json.loads(raw_split)
    kiem_tra_ban_chia(manifest, len(y), meta["source_sha256"])
    dev = manifest["development_indices"]
    tr, va = train_test_split(dev, test_size=.2, random_state=SEED, stratify=y.iloc[dev])
    if (meta["train_indices"] != list(tr) or meta["validation_indices"] != list(va)
            or meta["n_train"] != len(tr) or meta["n_validation"] != len(va)
            or not 0 < len(va) < 5000 or meta["n_test_reserved"] != len(manifest["test_indices"])):
        raise ValueError("Sai phân hoạch demo hoặc có test cuối.")
    # Chỉ giải tuần tự hóa bộ tiền xử lý của nhóm sau kiểm tra hash/nguồn/phân hoạch.
    try:
        preprocessor = joblib.load(io.BytesIO(artifacts["preprocessor.joblib"]))
    except (EOFError,pickle.UnpicklingError,ValueError,TypeError,AttributeError,ImportError) as exc:
        raise ValueError("Không nạp được bộ tiền xử lý cục bộ hợp lệ.") from exc
    p = gan_doi_tuong_goc(p,preprocessor)
    points = pd.read_csv(io.BytesIO(artifacts["validation.csv"]), converters={k: float for k in ("score", "PC1", "PC2", "LD1")})
    if (list(points.columns) != ["csv_row_position", "y_true", "score", "PC1", "PC2", "LD1"]
            or points.csv_row_position.tolist() != list(va) or not np.array_equal(points.y_true, y.iloc[va])):
        raise ValueError("Không cùng mã mẫu/nhãn validation.")
    actual = chieu_diem(p, X.iloc[va])
    if not np.allclose(points[["score", "PC1", "PC2", "LD1"]].to_numpy(), actual, rtol=1e-12, atol=1e-12):
        raise ValueError("Score/tọa độ không khớp cùng pipeline đã lưu.")
    if Path(csv).read_bytes() != raw_csv or Path(split).read_bytes() != raw_split:
        raise ValueError("Nguồn thay đổi trong khi đọc.")
    return meta, p, points


def ket_qua_nguong(meta, points, threshold):
    if type(threshold) not in (float, int) or not np.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("Ngưỡng phải trong [0,1].")
    metrics = danh_gia_nhi_phan(points.y_true.to_numpy(), points.score.to_numpy(), threshold)
    return {"model_id": meta["model_id"], "scope": meta["scope"], "n_train": meta["n_train"],
            "n_validation": meta["n_validation"], "n_test_used": 0, "n_test_reserved": meta["n_test_reserved"],
            "source_sha256": meta["source_sha256"], "calibration": "none", "threshold_source": "interactive_not_selected_or_saved",
            "metrics": metrics, "n_alerts": metrics["tp"]+metrics["fp"], "points": points.to_dict(orient="records")}
