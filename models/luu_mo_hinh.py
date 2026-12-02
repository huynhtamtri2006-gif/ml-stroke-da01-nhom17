"""Lưu/nạp gói demo do nhóm tạo; không nạp joblib từ nguồn không tin cậy."""

from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import platform
import subprocess

import joblib
import numpy as np
import pandas as pd
import sklearn

from data.chia_du_lieu import FILE_CHIA
from data.nap import DAC_TRUNG, DUONG_DAN_CSV
from data.thu_tien_xu_ly import kiem_tra_ban_chia
from data.tien_xu_ly import BoTienXuLy
from models.huan_luyen_thu import huan_luyen_thu
from models.logistic import LogisticNumpy


ROOT = Path(__file__).resolve().parents[1]
GOI_DEMO = ROOT / "app" / "models" / "logistic_demo"


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf-8")


def _versions():
    return {"python": platform.python_version(), "numpy": np.__version__,
            "pandas": pd.__version__, "sklearn": sklearn.__version__, "joblib": joblib.__version__}


def _kiem_tra_nguon(meta, indices, duong_dan, file_chia):
    split_bytes = Path(file_chia).read_bytes()
    manifest = json.loads(split_bytes)
    csv_hash = _hash(Path(duong_dan).read_bytes())
    if (meta["source_sha256"] != csv_hash
            or meta["holdout_manifest_sha256"] != _hash(split_bytes)):
        raise ValueError("Gói mô hình không khớp CSV/bản chia hiện tại.")
    kiem_tra_ban_chia(manifest, manifest["n_rows"], csv_hash)
    if (not isinstance(indices, list) or not indices
            or any(type(i) is not int for i in indices)
            or len(set(indices)) != len(indices)
            or not set(indices).issubset(manifest["development_indices"])
            or len(indices) != meta["n_train"]):
        raise ValueError("Chỉ số train không hợp lệ hoặc lẫn test cuối.")


def _kiem_tra_doi_tuong(bundle, meta):
    if not isinstance(bundle, dict) or set(bundle) != {"preprocessor", "model", "projection", "calibrator"}:
        raise ValueError("Bundle sai cấu trúc.")
    if bundle["projection"] is not None or bundle["calibrator"] is not None:
        raise ValueError("Loader demo chưa hỗ trợ phép chiếu hoặc hiệu chuẩn.")
    bo, model = bundle["preprocessor"], bundle["model"]
    if not isinstance(bo, BoTienXuLy) or not isinstance(model, LogisticNumpy):
        raise ValueError("Sai loại bộ tiền xử lý hoặc mô hình.")
    if (model.coef_ is None or not model.converged_
            or not np.array_equal(model.classes_, [0, 1])
            or not np.isfinite(model.coef_).all() or not np.isfinite(model.intercept_)
            or model.n_features_in_ != meta["n_model_features"]
            or model.coef_.shape != (meta["n_model_features"],)
            or bo.feature_names_ != meta["transformed_features"]
            or len(bo.feature_names_) != model.n_features_in_):
        raise ValueError("Mô hình chưa fit/hội tụ hoặc sai cấu trúc đặc trưng.")
    # Transform một hồ sơ tổng hợp, không fit hoặc đọc đặc trưng test cuối.
    probe = pd.DataFrame([dict(gender="Other", age=49., hypertension=0, heart_disease=0,
                              ever_married="Yes", work_type="Private", Residence_type="Urban",
                              avg_glucose_level=100., bmi=None, smoking_status="Unknown")], columns=DAC_TRUNG)
    Z = bo.transform(probe)
    p = model.predict_proba(Z.to_numpy())
    if (list(Z.columns) != meta["transformed_features"] or p.shape != (1, 2)
            or not np.isfinite(p).all() or (p < 0).any() or (p > 1).any()
            or not np.allclose(p.sum(axis=1), 1.)):
        raise ValueError("Chuỗi inference không hợp lệ.")


def luu_goi(bo, model, report, thu_muc=GOI_DEMO, duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA):
    if (report.get("scope") != "development_inner_split_training_demo_not_final_evaluation"
            or report.get("n_test_used") != 0):
        raise ValueError("Chỉ đóng gói demo đã giữ riêng test cuối.")
    indices_bytes = _json_bytes(report["train_indices"])
    meta = {
        "schema_version": 1, "model_id": "logistic_demo",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_sha256": report["source_sha256"],
        "holdout_manifest_sha256": report["holdout_manifest_sha256"],
        "training_scope": report["scope"], "n_train": report["n_train"],
        "training_indices_sha256": _hash(indices_bytes),
        "input_features": list(DAC_TRUNG), "transformed_features": list(bo.feature_names_ or []),
        "projection": "none", "n_model_features": model.n_features_in_,
        "class_labels": [0, 1], "positive_class": 1,
        "threshold": .5, "threshold_source": "fixed_demo_not_tuned",
        "calibration": "none", "versions": _versions(),
        "config": report["config"],
    }
    git_args = ["git", "-c", f"safe.directory={ROOT.as_posix()}"]
    try:
        meta["code_commit"] = subprocess.run(git_args + ["rev-parse", "HEAD"], cwd=ROOT,
                                             capture_output=True, text=True, check=True).stdout.strip()
        meta["code_dirty"] = bool(subprocess.run(git_args + ["status", "--porcelain"], cwd=ROOT,
                                                capture_output=True, text=True, check=True).stdout.strip())
    except (OSError, subprocess.CalledProcessError):
        meta["code_commit"], meta["code_dirty"] = None, None
    _kiem_tra_nguon(meta, report["train_indices"], duong_dan, file_chia)
    bundle = {"preprocessor": bo, "model": model, "projection": None, "calibrator": None}
    _kiem_tra_doi_tuong(bundle, meta)
    if model.l2 != .1 or model.class_weight != "balanced":
        raise ValueError("Mô hình không khớp cấu hình demo cố định.")
    folder = Path(thu_muc)
    folder.mkdir(parents=True, exist_ok=True)
    tmp_bundle = folder / "bundle.joblib.tmp"
    joblib.dump(bundle, tmp_bundle)
    meta["bundle_sha256"] = _hash(tmp_bundle.read_bytes())
    tmp_bundle.replace(folder / "bundle.joblib")
    (folder / "train_indices.json").write_bytes(indices_bytes)
    # Manifest được thay cuối; đọc đồng thời khi đang ghi sẽ bị từ chối nếu hash lệch.
    tmp_meta = folder / "manifest.json.tmp"
    tmp_meta.write_bytes(_json_bytes(meta))
    tmp_meta.replace(folder / "manifest.json")
    return meta


def nap_goi(thu_muc=GOI_DEMO, duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA):
    """Chỉ dùng thư mục cục bộ tin cậy; kiểm tra hash trước giải tuần tự hóa."""
    folder = Path(thu_muc)
    meta = json.loads((folder / "manifest.json").read_bytes())
    if meta.get("schema_version") == 2:
        # Phụ thuộc hiệu chuẩn chỉ cần cho gói tích hợp local, không cho demo cũ.
        from models.goi_tich_hop import nap_goi_tich_hop
        return nap_goi_tich_hop(folder, duong_dan, file_chia)
    if (meta.get("schema_version") != 1 or meta.get("model_id") != "logistic_demo"
            or meta.get("versions") != _versions()
            or meta.get("input_features") != list(DAC_TRUNG)
            or meta.get("class_labels") != [0, 1] or meta.get("positive_class") != 1
            or meta.get("projection") != "none" or meta.get("calibration") != "none"
            or meta.get("threshold") != .5 or meta.get("threshold_source") != "fixed_demo_not_tuned"
            or meta.get("training_scope") != "development_inner_split_training_demo_not_final_evaluation"):
        raise ValueError("Manifest không hỗ trợ hoặc phiên bản/cấu hình không khớp.")
    indices_bytes = (folder / "train_indices.json").read_bytes()
    if _hash(indices_bytes) != meta["training_indices_sha256"]:
        raise ValueError("Hash danh sách train không khớp.")
    _kiem_tra_nguon(meta, json.loads(indices_bytes), duong_dan, file_chia)
    bundle_bytes = (folder / "bundle.joblib").read_bytes()
    if _hash(bundle_bytes) != meta["bundle_sha256"]:
        raise ValueError("Hash bundle không khớp; không nạp mô hình.")
    bundle = joblib.load(io.BytesIO(bundle_bytes))
    _kiem_tra_doi_tuong(bundle, meta)
    if bundle["model"].l2 != .1 or bundle["model"].class_weight != "balanced":
        raise ValueError("Mô hình không khớp cấu hình demo.")
    return bundle, meta


if __name__ == "__main__":
    bo, model, report = huan_luyen_thu()
    # So trên validation của lượt demo, tuyệt đối không dùng test cuối.
    from data.nap import nap_du_lieu
    X, _ = nap_du_lieu()
    check = X.iloc[report["validation_indices"]]
    before = model.predict_proba(bo.transform(check).to_numpy())
    luu_goi(bo, model, report)
    bundle, meta = nap_goi()
    after = bundle["model"].predict_proba(bundle["preprocessor"].transform(check).to_numpy())
    max_error = float(np.max(np.abs(before - after)))
    identical = bool(np.array_equal(before, after))
    if not identical:
        raise RuntimeError("Xác suất thay đổi sau lưu/nạp.")
    result = {"scope": "demo_save_load_check_on_validation_not_final_test",
              "model_id": meta["model_id"], "n_checked": len(check), "n_test_used": 0,
              "identical_probabilities": identical, "max_abs_error": max_error,
              "bundle_sha256": meta["bundle_sha256"]}
    path = ROOT / "results" / "validation" / "luu_nap_logistic.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_json_bytes(result))
    print("ĐÃ LƯU/NẠP MÔ HÌNH DEMO, chưa nối API.")
    print("Số hồ sơ validation kiểm tra:", len(check))
    print("Xác suất trước/sau giống hệt:", identical)
    print("Sai lệch lớn nhất:", max_error)
    print("Gói mô hình:", GOI_DEMO)
    print("Báo cáo:", path)
