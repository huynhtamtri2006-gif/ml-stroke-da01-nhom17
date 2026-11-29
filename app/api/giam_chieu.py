"""API hiện vật giảm chiều chỉ đọc, không fit hoặc ghi dữ liệu."""

import hashlib
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

from app.du_lieu_giam_chieu import TEP, doc_giam_chieu

router = APIRouter()


def _doc(request):
    try:
        folder, csv, split = request.app.state.nguon_giam_chieu
        return folder, doc_giam_chieu(folder, csv, split)
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        raise HTTPException(status_code=503, detail="Chưa có kết quả giảm chiều hợp lệ. Cần kiểm tra dữ liệu và sinh lại hiện vật.") from None


@router.get("/api/giam-chieu")
def giam_chieu(request: Request):
    _, payload = _doc(request)
    # Không cần gửi hàng nghìn chỉ số dòng để hiển thị phương sai/hệ số.
    return {k: payload[k] for k in ("schema_version", "scope", "source_sha256", "seed",
            "n_train", "n_validation", "n_test_used", "feature_names", "pca", "lda", "images")}


@router.get("/api/giam-chieu/tep/{ten_tep}")
def tep_giam_chieu(ten_tep: str, request: Request):
    if ten_tep not in TEP:
        raise HTTPException(status_code=404, detail="Không có hiện vật này.")
    folder, payload = _doc(request)
    try:
        raw = (Path(folder) / ten_tep).read_bytes()
        if ten_tep != "giam_chieu.json" and hashlib.sha256(raw).hexdigest() != payload["artifact_sha256"][ten_tep]:
            raise ValueError("Hiện vật đã thay đổi.")
    except (OSError, ValueError):
        raise HTTPException(status_code=503, detail="Hiện vật đang thiếu hoặc không khớp báo cáo.") from None
    media = "image/png" if ten_tep.endswith(".png") else "text/csv" if ten_tep.endswith(".csv") else "application/json"
    return Response(content=raw, media_type=media, headers={"Cache-Control": "no-store"})
