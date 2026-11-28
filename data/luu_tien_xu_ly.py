"""Lưu/nạp hiện vật tiền xử lý do nhóm tự tạo; không nạp joblib không rõ nguồn."""

from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd
import sklearn

from data.tien_xu_ly import BoTienXuLy


def phien_ban():
    return {
        "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        "numpy": np.__version__, "pandas": pd.__version__,
        "sklearn": sklearn.__version__, "joblib": joblib.__version__,
    }


def luu_bo_tien_xu_ly(bo, duong_dan, metadata):
    if not isinstance(bo, BoTienXuLy) or bo.chuan_hoa_ is None:
        raise ValueError("Chỉ lưu BoTienXuLy đã fit thành công.")
    if not isinstance(metadata, dict) or not metadata.get("source_sha256"):
        raise ValueError("Cần metadata có source_sha256 để nhận diện dữ liệu.")
    duong_dan = Path(duong_dan)
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({
        "schema_version": 1, "versions": phien_ban(),
        "feature_names": bo.feature_names_.copy(),
        "metadata": dict(metadata), "preprocessor": bo,
    }, duong_dan)


def nap_bo_tien_xu_ly(duong_dan, source_sha256=None):
    """Chỉ nạp file tin cậy do nhóm tạo; joblib lưu đối tượng Python."""
    goi = joblib.load(duong_dan)
    if not isinstance(goi, dict) or goi.get("schema_version") != 1:
        raise ValueError("Hiện vật không đúng cấu trúc được hỗ trợ.")
    if goi.get("versions") != phien_ban():
        raise ValueError("Phiên bản môi trường khác khi lưu; cần kiểm tra, không tự dùng tiếp.")
    bo, metadata = goi.get("preprocessor"), goi.get("metadata")
    if (not isinstance(bo, BoTienXuLy) or bo.chuan_hoa_ is None
            or not isinstance(metadata, dict) or not metadata.get("source_sha256")
            or goi.get("feature_names") != bo.feature_names_):
        raise ValueError("Hiện vật thiếu trạng thái fit hoặc metadata hợp lệ.")
    if source_sha256 is not None and metadata["source_sha256"] != source_sha256:
        raise ValueError("Hiện vật không thuộc phiên bản CSV được yêu cầu.")
    return bo, metadata
