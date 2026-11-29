"""Đọc hồ sơ train minh họa theo chỉ số đã lưu, không lấy mẫu test cuối."""

import hashlib
import json
from pathlib import Path

from data.nap import nap_du_lieu
from data.thu_tien_xu_ly import kiem_tra_ban_chia


def lay_mau_train(duong_dan_csv, file_chia, file_bao_cao, limit=5):
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("Số mẫu phải nằm trong khoảng 1–20.")
    duong_dan_csv = Path(duong_dan_csv)
    source_hash = hashlib.sha256(duong_dan_csv.read_bytes()).hexdigest()
    X, y = nap_du_lieu(duong_dan_csv)
    if hashlib.sha256(duong_dan_csv.read_bytes()).hexdigest() != source_hash:
        raise ValueError("CSV thay đổi trong lúc đọc.")
    split_bytes = Path(file_chia).read_bytes()
    chia = json.loads(split_bytes.decode("utf-8"))
    kiem_tra_ban_chia(chia, len(y), source_hash)
    bao_cao = json.loads(Path(file_bao_cao).read_text(encoding="utf-8"))
    if (bao_cao.get("source_sha256") != source_hash
            or bao_cao.get("holdout_manifest_sha256") != hashlib.sha256(split_bytes).hexdigest()
            or bao_cao.get("purpose") != "preprocessing_smoke_check_not_model_evaluation"
            or bao_cao.get("n_test_used") != 0):
        raise ValueError("Báo cáo train không khớp dữ liệu hoặc bản chia hiện tại.")
    train, validation = bao_cao.get("train_indices"), bao_cao.get("validation_indices")
    if (not isinstance(train, list) or not train or not isinstance(validation, list)
            or any(type(i) is not int for i in train + validation)
            or sorted(train + validation) != sorted(chia["development_indices"])):
        raise ValueError("Chỉ số train/validation không hợp lệ hoặc lẫn test cuối.")
    vi_tri = train[:limit]
    bang = X.iloc[vi_tri].copy()
    bang["stroke"] = y.iloc[vi_tri]
    bang.insert(0, "csv_row_position", vi_tri)
    # to_json chuyển BMI thiếu thành null hợp lệ, không gửi NaN qua JSON.
    records = json.loads(bang.to_json(orient="records", double_precision=15))
    return {
        "scope": "preprocessing_demo_train_subset_of_development",
        "description": "Mẫu từ train của lượt kiểm tra tiền xử lý, chưa phải train mô hình cuối.",
        "selection": "first_saved_train_positions_no_label_filtering",
        "n_train": len(train), "n_returned": len(records),
        "columns": bang.columns.tolist(), "records": records,
        "source_sha256": source_hash,
    }
