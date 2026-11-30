"""API ngưỡng và điểm giả định, chỉ inference bằng tham số đã lưu."""

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import Response
from app.dau_vao import HoSoDuDoan
from app.du_lieu_nguong import TEP, doc_nguong, ket_qua_nguong, chieu_diem, sha

router = APIRouter()


def _doc(request):
    try:
        folder, csv, split = request.app.state.nguon_nguong
        return folder, doc_nguong(folder, csv, split)
    except (OSError, ValueError, KeyError, TypeError, OverflowError, FloatingPointError):
        raise HTTPException(status_code=503, detail="Chưa có hiện vật Ngưỡng hợp lệ. Cần sinh hoặc kiểm tra demo validation offline.") from None


@router.get("/api/nguong")
def nguong(request: Request, threshold: float = Query(.5, ge=0, le=1, allow_inf_nan=False)):
    _, (meta, _, points) = _doc(request)
    return ket_qua_nguong(meta, points, threshold)


@router.post("/api/nguong/chieu")
def chieu(ho_so: HoSoDuDoan, request: Request, threshold: float = Query(.5, ge=0, le=1, allow_inf_nan=False)):
    _, (meta, pipeline, _) = _doc(request)
    try:
        score, pc1, pc2, ld1 = chieu_diem(pipeline, ho_so.thanh_bang())[0].tolist()
    except (ValueError, OverflowError, FloatingPointError):
        raise HTTPException(status_code=422, detail="Giá trị quá lớn để biến đổi an toàn; kiểm tra hồ sơ.") from None
    return {"model_id": meta["model_id"], "score": score, "PC1": pc1, "PC2": pc2, "LD1": ld1,
            "threshold": threshold, "label": int(score >= threshold), "included_in_metrics": False}


@router.get("/api/nguong/tep/{name}")
def tep(name: str, request: Request):
    if name not in TEP:
        raise HTTPException(status_code=404, detail="Không có hiện vật này.")
    folder, (meta, _, _) = _doc(request)
    from pathlib import Path
    try:
        raw = (Path(folder)/name).read_bytes()
        if name != "nguong.json" and sha(raw) != meta["artifact_sha256"][name]:
            raise ValueError("Hash không khớp.")
    except (OSError, ValueError):
        raise HTTPException(status_code=503, detail="Hiện vật thiếu hoặc đã thay đổi.") from None
    return Response(raw, media_type="text/csv" if name.endswith(".csv") else "application/json",
                    headers={"Cache-Control": "no-store", "Content-Disposition": f'attachment; filename="{name}"'})
