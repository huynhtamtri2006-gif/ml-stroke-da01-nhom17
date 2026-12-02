"""Inference bằng gói demo đã nạp; không huấn luyện trong request."""

from time import perf_counter

import numpy as np
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.dau_vao import HoSoDuDoan
from models.inference import du_doan_goi


router = APIRouter()

CANH_BAO = (
    "Mô hình demo học trên train trong tập phát triển, chưa đánh giá test cuối. "
    "Xác suất chưa hiệu chuẩn; ngưỡng 0.5 cố định chưa tối ưu. "
    "Đầu ra là điểm phân loại nhãn trong bộ dữ liệu, không phải nguy cơ đột quỵ theo thời gian."
)


class KetQuaDuDoan(BaseModel):
    model_id: str
    probability_class_1: float
    threshold: float
    label: int
    calibration: str
    elapsed_ms: float
    scope: str
    warnings: list[str]


def mo_ta(meta):
    if meta.get("schema_version") != 2:
        return CANH_BAO
    return ("Gói kiểm tra tích hợp cục bộ trên dữ liệu tổng hợp, không phải kết quả Stroke. "
            + ("Có PAVA fit trên nhóm calibration riêng; chưa đánh giá chất lượng hiệu chuẩn trên Stroke. "
               if meta["calibration"] == "pava" else "Chưa hiệu chuẩn. ")
            + "Ngưỡng 0.5 cố định để kiểm thử, không phải ngưỡng tối ưu. Không dùng làm nguy cơ đột quỵ theo thời gian.")


@router.get("/api/mo-hinh")
def trang_thai_mo_hinh(request: Request):
    goi = request.app.state.goi_mo_hinh
    if goi is None:
        return {"ready": False, "description": "Chưa nạp được gói mô hình hợp lệ. Chưa thể dự đoán."}
    _, meta = goi
    return {"ready": True, "model_id": meta["model_id"], "description": mo_ta(meta),
            "calibration": meta["calibration"], "threshold": meta["threshold"]}


@router.post(
    "/api/du-doan",
    summary="Dự đoán bằng Logistic demo đã lưu",
    response_model=KetQuaDuDoan,
    responses={503: {"description": "Chưa có mô hình dự đoán được nạp."}},
)
def du_doan(ho_so: HoSoDuDoan, request: Request):
    """FastAPI kiểm tra hồ sơ trước khi vào hàm; không fit trong request."""
    goi = request.app.state.goi_mo_hinh
    if goi is None:
        raise HTTPException(
            status_code=503,
            detail="Hồ sơ hợp lệ, nhưng chưa có mô hình dự đoán được nạp. Chưa thể trả kết quả dự đoán.",
        )
    start = perf_counter()
    bundle, meta = goi
    try:
        probabilities = du_doan_goi(bundle, meta, ho_so.thanh_bang())
        if (probabilities.shape != (1, 2) or not np.isfinite(probabilities).all()
                or (probabilities < 0).any() or (probabilities > 1).any()
                or not np.allclose(probabilities.sum(axis=1), 1.)):
            raise ValueError("Xác suất không hợp lệ.")
        p = float(probabilities[0, 1])
    except (ValueError, RuntimeError, TypeError, AttributeError, FloatingPointError, OverflowError, KeyError):
        raise HTTPException(status_code=503, detail="Không thể dự đoán bằng gói hiện tại; cần kiểm tra mô hình và đầu vào.") from None
    return KetQuaDuDoan(
        model_id=meta["model_id"], probability_class_1=p, threshold=meta["threshold"],
        label=int(p >= meta["threshold"]), calibration=meta["calibration"],
        elapsed_ms=(perf_counter() - start)*1000, scope=meta["training_scope"], warnings=[mo_ta(meta)],
    )
