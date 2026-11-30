"""API chỉ đọc bảng/biểu đồ đã lưu. Không gọi runner hoặc fit trong request."""

import hashlib
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from analysis.so_sanh import FILES
from app.du_lieu_so_sanh import doc_so_sanh

router = APIRouter()


def _doc(request):
    try:
        folder, csv, split, cv = request.app.state.nguon_so_sanh
        return Path(folder), doc_so_sanh(folder, csv, split, cv)
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        raise HTTPException(status_code=503, detail="Chưa có bảng so sánh hợp lệ. Cần kiểm tra kết quả đủ 25 fold và tổng hợp offline.") from None


@router.get("/api/so-sanh")
def so_sanh(request: Request):
    _, payload = _doc(request)
    return payload


@router.get("/api/so-sanh/tep/{name}")
def tep_so_sanh(name: str, request: Request):
    if name not in FILES | {"so_sanh.json"}:
        raise HTTPException(status_code=404, detail="Không có hiện vật này.")
    folder, payload = _doc(request)
    try:
        raw = (folder/name).read_bytes()
        if name != "so_sanh.json" and hashlib.sha256(raw).hexdigest() != payload["artifact_sha256"][name]:
            raise ValueError("Hiện vật không khớp.")
    except (OSError, ValueError):
        raise HTTPException(status_code=503, detail="Hiện vật đang thiếu hoặc đã thay đổi.") from None
    media = "image/png" if name.endswith(".png") else "text/csv; charset=utf-8" if name.endswith(".csv") else "application/json"
    headers = {"Cache-Control": "no-store"}
    if not name.endswith(".png"):
        headers["Content-Disposition"] = f'attachment; filename="{name}"'
    return Response(raw, media_type=media, headers=headers)
