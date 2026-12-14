"""Gói tích hợp schema 2 cục bộ, chỉ nạp joblib từ thư mục do nhóm kiểm soát.

Phần này phụ thuộc DA01-024 đang giữ local. Không thay gói app mặc định.
Hash kiểm tra nhất quán, không chứng minh nguồn file đáng tin nếu bị thay cả manifest.
"""

from datetime import datetime, timezone
import io
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from data.nap import DAC_TRUNG
from data.tien_xu_ly import BoTienXuLy
from data.thu_tien_xu_ly import kiem_tra_ban_chia
from models.calibration import PAVACalibrator
from models.giam_chieu import PCANumpy, LDANumpy
from models.inference import du_doan_goi
from models.logistic import LogisticNumpy
from models.luu_mo_hinh import _hash, _json_bytes, _versions

ROLES = {"model_fit", "calibration", "threshold_validation", "evaluation"}
SCOPE = "synthetic_integration_check_not_stroke_performance"


def _source(meta, roles, csv, split):
    raw_csv, raw_split = Path(csv).read_bytes(), Path(split).read_bytes()
    if meta["source_sha256"] != _hash(raw_csv) or meta["holdout_manifest_sha256"] != _hash(raw_split):
        raise ValueError("Nguồn/bản chia không khớp gói tích hợp.")
    manifest = json.loads(raw_split)
    kiem_tra_ban_chia(manifest, manifest["n_rows"], meta["source_sha256"])
    if not isinstance(roles, dict) or set(roles) != ROLES:
        raise ValueError("Thiếu vai trò các nhóm dữ liệu.")
    all_indices = []
    for key, indices in roles.items():
        if not isinstance(indices,list) or any(type(i) is not int for i in indices):
            raise ValueError("Chỉ số phải là danh sách số nguyên.")
        if len(indices) != meta["counts"][key]:
            raise ValueError("Số mẫu không khớp metadata.")
        all_indices.extend(indices)
    if (len(set(all_indices)) != len(all_indices) or set(all_indices) != set(manifest["development_indices"])
            or not roles["model_fit"] or not roles["evaluation"]
            or (meta["calibration"] == "pava" and not roles["calibration"])):
        raise ValueError("Các nhóm chồng lấn/thiếu mẫu hoặc lẫn test cuối.")


def _objects(bundle, meta):
    if not isinstance(bundle,dict) or set(bundle) != {"preprocessor","projection","model","calibrator"}:
        raise ValueError("Sai cấu trúc bundle.")
    bo, projection, model, calibrator = [bundle[k] for k in ("preprocessor","projection","model","calibrator")]
    if type(bo) is not BoTienXuLy or type(model) is not LogisticNumpy or not model.converged_:
        raise ValueError("Cần bộ tiền xử lý/Logistic gốc đã fit và hội tụ.")
    if bo.feature_names_ != meta["transformed_features"] or not bo.feature_names_:
        raise ValueError("Sai schema sau tiền xử lý.")
    name = "none" if projection is None else "pca" if type(projection) is PCANumpy else "lda" if type(projection) is LDANumpy else None
    if name is None or name != meta["projection"]:
        raise ValueError("Sai loại phép chiếu.")
    if (model.n_features_in_ != meta["n_model_features"] or model.coef_ is None
            or model.coef_.shape != (model.n_features_in_,) or not np.isfinite(model.coef_).all()
            or not np.isfinite(model.intercept_)):
        raise ValueError("Mô hình sai kích thước/tham số.")
    if meta["calibration"] == "none":
        if calibrator is not None:
            raise ValueError("Hiện vật hiệu chuẩn không khớp khai báo.")
    elif type(calibrator) is not PAVACalibrator:
        raise ValueError("Cần PAVA gốc đã fit.")
    else:
        PAVACalibrator.from_dict(calibrator.to_dict())
        if calibrator.n_fit_ != meta["counts"]["calibration"]:
            raise ValueError("PAVA không khớp số mẫu calibration.")
    probe = pd.DataFrame([dict(gender="Other",age=49.,hypertension=0,heart_disease=0,ever_married="Yes",
                              work_type="Private",Residence_type="Urban",avg_glucose_level=100.,bmi=None,smoking_status="Unknown")], columns=DAC_TRUNG)
    du_doan_goi(bundle,meta,probe)


def luu_goi_tich_hop(bundle, roles, folder, csv, split):
    projection, calibrator = bundle["projection"], bundle["calibrator"]
    meta = {"schema_version":2,"model_id":"local_synthetic_integration","training_scope":SCOPE,
            "source_sha256":_hash(Path(csv).read_bytes()),"holdout_manifest_sha256":_hash(Path(split).read_bytes()),
            "versions":_versions(),"input_features":list(DAC_TRUNG),"transformed_features":bundle["preprocessor"].feature_names_,
            "projection":"none" if projection is None else "pca" if type(projection) is PCANumpy else "lda",
            "n_model_features":bundle["model"].n_features_in_,"calibration":"none" if calibrator is None else "pava",
            "threshold":.5,"threshold_source":"fixed_integration_check_not_tuned","n_test_used":0,
            "counts":{key:len(indices) for key,indices in roles.items()},
            "created_at_utc":datetime.now(timezone.utc).isoformat(),"class_labels":[0,1],"positive_class":1}
    _source(meta,roles,csv,split)
    _objects(bundle,meta)
    raw_roles = _json_bytes(roles)
    stream = io.BytesIO()
    joblib.dump(bundle,stream)
    raw_bundle = stream.getvalue()
    meta.update(roles_sha256=_hash(raw_roles),bundle_sha256=_hash(raw_bundle))
    folder = Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    for name,raw in (("roles.json",raw_roles),("bundle.joblib",raw_bundle),("manifest.json",_json_bytes(meta))):
        path = folder/(name+".tmp")
        path.write_bytes(raw)
        path.replace(folder/name)
    return meta


def nap_goi_tich_hop(folder,csv,split):
    folder = Path(folder)
    meta = json.loads((folder/"manifest.json").read_bytes())
    if (meta["schema_version"] != 2 or meta["model_id"] != "local_synthetic_integration" or meta["training_scope"] != SCOPE
            or meta["versions"] != _versions() or meta["input_features"] != list(DAC_TRUNG)
            or meta["calibration"] not in ("none","pava") or meta["projection"] not in ("none","pca","lda")
            or meta["threshold"] != .5 or meta["threshold_source"] != "fixed_integration_check_not_tuned"
            or meta["class_labels"] != [0,1] or meta["positive_class"] != 1 or meta["n_test_used"] != 0):
        raise ValueError("Manifest tích hợp không hỗ trợ hoặc khác phiên bản.")
    raw_roles, raw_bundle = (folder/"roles.json").read_bytes(), (folder/"bundle.joblib").read_bytes()
    if _hash(raw_roles) != meta["roles_sha256"] or _hash(raw_bundle) != meta["bundle_sha256"]:
        raise ValueError("Hash gói tích hợp không khớp; không giải tuần tự hóa.")
    roles = json.loads(raw_roles)
    _source(meta,roles,csv,split)
    bundle = joblib.load(io.BytesIO(raw_bundle))
    _objects(bundle,meta)
    return bundle,meta
