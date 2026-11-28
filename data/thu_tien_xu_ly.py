"""Kiểm tra chuỗi tiền xử lý trên một lượt chia trong tập phát triển.

Không huấn luyện mô hình, không tạo 25 fold và không biến đổi test cuối.
"""

import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import train_test_split
from pandas.testing import assert_frame_equal

from data.chia_du_lieu import FILE_CHIA, SEED, TY_LE_TEST
from data.nap import DUONG_DAN_CSV, nap_du_lieu
from data.tien_xu_ly import BoTienXuLy
from data.luu_tien_xu_ly import luu_bo_tien_xu_ly, nap_bo_tien_xu_ly


BAO_CAO = (Path(__file__).resolve().parents[1] / "results" / "preprocessing"
           / "kiem_tra_tien_xu_ly.json")
HIEN_VAT = Path(__file__).resolve().parent / "processed" / "bo_tien_xu_ly_demo.joblib"


def kiem_tra_ban_chia(manifest, n_rows, source_sha256):
    if manifest.get("schema_version") != 1:
        raise ValueError("Không hỗ trợ phiên bản cấu trúc bản chia này.")
    if manifest.get("source_sha256") != source_sha256 or manifest.get("n_rows") != n_rows:
        raise ValueError("Bản chia không khớp CSV hiện tại; không tiếp tục.")
    if manifest.get("index_kind") != "zero_based_csv_row_position_excluding_header":
        raise ValueError("Bản chia phải dùng chỉ số vị trí dòng từ 0.")
    pt, test = manifest.get("development_indices"), manifest.get("test_indices")
    if not isinstance(pt, list) or not isinstance(test, list):
        raise ValueError("Thiếu danh sách chỉ số của hai tập.")
    tat_ca = pt + test
    if (any(type(i) is not int for i in tat_ca)
            or len(tat_ca) != n_rows or sorted(tat_ca) != list(range(n_rows))):
        raise ValueError("Chỉ số bị trùng, thiếu hoặc nằm ngoài CSV.")
    if (manifest.get("test_size") != TY_LE_TEST or manifest.get("stratify") != "stroke"
            or len(test) != math.ceil(n_rows * TY_LE_TEST)):
        raise ValueError("Bản chia không đúng giao thức holdout 80/20 phân tầng.")


def thu_tien_xu_ly(duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA, file_hien_vat=None):
    duong_dan, file_chia = Path(duong_dan), Path(file_chia)
    source_sha256 = hashlib.sha256(duong_dan.read_bytes()).hexdigest()
    X, y = nap_du_lieu(duong_dan)
    if hashlib.sha256(duong_dan.read_bytes()).hexdigest() != source_sha256:
        raise ValueError("CSV thay đổi trong lúc đọc.")
    split_bytes = file_chia.read_bytes()
    manifest = json.loads(split_bytes.decode("utf-8"))
    kiem_tra_ban_chia(manifest, len(y), source_sha256)

    # Chỉ chia tiếp các chỉ số phát triển; không lấy đặc trưng/nhãn test cuối để fit.
    pt = np.asarray(manifest["development_indices"])
    train_idx, validation_idx = train_test_split(
        pt, test_size=0.20, random_state=SEED, stratify=y.iloc[pt],
    )
    if (set(train_idx) & set(validation_idx)
            or set(train_idx) | set(validation_idx) != set(pt)):
        raise ValueError("Train/validation bị chồng lấn hoặc không phủ đủ tập phát triển.")
    X_train, X_validation = X.iloc[train_idx], X.iloc[validation_idx]
    bo = BoTienXuLy().fit(X_train)
    median_truoc = bo.bmi_.trung_vi_
    mean_truoc, scale_truoc = bo.chuan_hoa_.mean_.copy(), bo.chuan_hoa_.scale_.copy()
    train_so, validation_so = bo.transform(X_train), bo.transform(X_validation)
    if (bo.bmi_.trung_vi_ != median_truoc
            or not bo.chuan_hoa_.mean_.equals(mean_truoc)
            or not bo.chuan_hoa_.scale_.equals(scale_truoc)):
        raise ValueError("Transform đã làm thay đổi thông số train.")
    if (not train_so.columns.equals(validation_so.columns)
            or not np.isfinite(train_so.to_numpy()).all()
            or not np.isfinite(validation_so.to_numpy()).all()):
        raise ValueError("Đầu ra không hữu hạn hoặc khác cấu trúc cột.")

    bao_cao = {
        "purpose": "preprocessing_smoke_check_not_model_evaluation",
        "source_sha256": source_sha256,
        "holdout_manifest_sha256": hashlib.sha256(split_bytes).hexdigest(),
        "inner_demo_seed": SEED,
        "inner_demo_validation_fraction": 0.20,
        "versions": {"numpy": np.__version__, "pandas": pd.__version__,
                     "sklearn": sklearn.__version__},
        "n_development": len(pt), "n_test_reserved": len(manifest["test_indices"]),
        "n_test_used": 0,
        "train_indices": train_idx.tolist(), "validation_indices": validation_idx.tolist(),
        "train_shape": list(train_so.shape), "validation_shape": list(validation_so.shape),
        "bmi_missing_train_before": int(X_train["bmi"].isna().sum()),
        "bmi_missing_validation_before": int(X_validation["bmi"].isna().sum()),
        "missing_train_after": int(train_so.isna().sum().sum()),
        "missing_validation_after": int(validation_so.isna().sum().sum()),
        "bmi_median_train": median_truoc,
        "continuous_mean_train": mean_truoc.to_dict(),
        "continuous_scale_train": scale_truoc.to_dict(),
        "feature_names": bo.feature_names_,
        "same_feature_order": True, "finite_outputs": True,
        "train_statistics_unchanged_after_transform": True,
    }
    if file_hien_vat is not None:
        luu_bo_tien_xu_ly(bo, file_hien_vat, {
            "source_sha256": source_sha256,
            "holdout_manifest_sha256": bao_cao["holdout_manifest_sha256"],
            "purpose": bao_cao["purpose"],
            "inner_demo_seed": SEED,
            "train_indices": train_idx.tolist(),
            "validation_indices": validation_idx.tolist(),
        })
        da_nap, _ = nap_bo_tien_xu_ly(file_hien_vat, source_sha256=source_sha256)
        assert_frame_equal(train_so, da_nap.transform(X_train), check_exact=True)
        assert_frame_equal(validation_so, da_nap.transform(X_validation), check_exact=True)
        bao_cao["save_load_outputs_identical"] = True
        bao_cao["artifact_sha256"] = hashlib.sha256(Path(file_hien_vat).read_bytes()).hexdigest()
    return bao_cao


if __name__ == "__main__":
    bao_cao = thu_tien_xu_ly(file_hien_vat=HIEN_VAT)
    BAO_CAO.parent.mkdir(parents=True, exist_ok=True)
    BAO_CAO.write_text(json.dumps(bao_cao, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("KIỂM TRA TIỀN XỬ LÝ TRÊN CSV THẬT, chưa huấn luyện mô hình.")
    print("Tập phát triển:", bao_cao["n_development"])
    print("Train sau xử lý:", tuple(bao_cao["train_shape"]))
    print("Validation sau xử lý:", tuple(bao_cao["validation_shape"]))
    print("Số hồ sơ test cuối được sử dụng:", bao_cao["n_test_used"])
    print("BMI thiếu trước xử lý (train/validation):",
          bao_cao["bmi_missing_train_before"], "/", bao_cao["bmi_missing_validation_before"])
    print("Ô thiếu sau xử lý (train/validation):",
          bao_cao["missing_train_after"], "/", bao_cao["missing_validation_after"])
    print("Trung vị BMI học từ train:", bao_cao["bmi_median_train"])
    print("Cùng thứ tự cột, đầu ra hữu hạn, thông số train không đổi: đạt.")
    print("Đầu ra giống hệt sau lưu/nạp:", bao_cao["save_load_outputs_identical"])
    print("Hiện vật demo:", HIEN_VAT)
    print("Báo cáo:", BAO_CAO)
