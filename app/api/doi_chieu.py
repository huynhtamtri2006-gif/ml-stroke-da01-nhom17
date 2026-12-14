"""Compare saved demo models on one validated profile; no training in HTTP."""

from time import perf_counter
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import Response
import json
from pydantic import BaseModel, ConfigDict, Field
from app.dau_vao import HoSoDuDoan
from models.ung_dung import IDS, predict

router = APIRouter()


class ComparisonInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profile: HoSoDuDoan
    model_ids: list[str] = Field(min_length=1, max_length=5)


@router.get("/api/doi-chieu-mo-hinh")
def available(request: Request):
    saved = request.app.state.bo_mo_hinh
    if saved is None:
        return {"ready": False, "description": "Chưa có bộ mô hình so sánh. Chạy bước chuẩn bị ứng dụng rồi khởi động lại máy chủ."}
    _, meta = saved
    return {"ready": True, "models": [{k: row[k] for k in ("model_id", "title", "n_features")} for row in meta["models"]],
            "n_train": meta["n_train"], "n_validation": meta["n_validation"], "n_test_used": 0,
            "description": "Cùng lượt train demo; chưa hiệu chuẩn, ngưỡng 0,5 cố định. Chưa đánh giá test cuối."}


@router.post("/api/doi-chieu-mo-hinh")
def compare(data: ComparisonInput, request: Request):
    ids = data.model_ids
    if len(ids) != len(set(ids)) or any(i not in IDS for i in ids):
        raise HTTPException(422, "Chọn các mô hình hợp lệ, không trùng.")
    saved = request.app.state.bo_mo_hinh
    if saved is None:
        raise HTTPException(503, "Chưa nạp được bộ mô hình so sánh.")
    collection, meta = saved
    rows = []
    try:
        X = data.profile.thanh_bang()
        for model_id in ids:
            start = perf_counter()
            p = float(predict(collection, X, [model_id])[model_id][0])
            title = next(r["title"] for r in meta["models"] if r["model_id"] == model_id)
            rows.append({"model_id": model_id, "title": title, "probability_class_0": 1-p,
                         "probability_class_1": p, "label": int(p >= .5), "threshold": .5,
                         "calibration": "none", "elapsed_ms": (perf_counter()-start)*1000})
    except (ValueError, RuntimeError, TypeError, KeyError, AttributeError, FloatingPointError, OverflowError):
        raise HTTPException(503, "Chưa thể so sánh bằng các gói hiện tại; không trả dự đoán thay thế.") from None
    return {"rows": rows, "scope": meta["scope"], "n_test_used": 0,
            "warning": "Điểm phân loại nhãn dữ liệu, chưa hiệu chuẩn; không phải nguy cơ đột quỵ theo thời gian. Thời gian gồm tiền xử lý và inference, không gồm mạng."}


@router.get("/api/doi-chieu-mo-hinh/nguon")
def source(request: Request):
    saved = request.app.state.bo_mo_hinh
    if saved is None:
        raise HTTPException(503, "Chưa có nguồn mô hình so sánh.")
    return Response(json.dumps(saved[1], ensure_ascii=False, allow_nan=False), media_type="application/json",
                    headers={"Cache-Control": "no-store", "Content-Disposition": 'attachment; filename="model_demo.json"'})
