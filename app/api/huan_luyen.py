"""API tác vụ nền: nhận nhanh, đọc trạng thái và yêu cầu dừng."""

from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.tac_vu_huan_luyen import DangHuanLuyen


router = APIRouter()


class CauHinhHuanLuyen(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    l2: float = Field(default=.1, ge=.001, le=10., allow_inf_nan=False)
    max_iter: int = Field(default=2000, ge=50, le=5000)
    class_weight: Literal["balanced"] | None = "balanced"
    time_limit_seconds: float = Field(default=20., ge=1., le=25., allow_inf_nan=False)


@router.post("/api/huan-luyen", status_code=202)
def bat_dau(config: CauHinhHuanLuyen, request: Request):
    try:
        return request.app.state.huan_luyen_jobs.start(config.model_dump())
    except DangHuanLuyen as error:
        raise HTTPException(status_code=409, detail=str(error)) from None
    except RuntimeError:
        raise HTTPException(status_code=503, detail="Bộ huấn luyện chưa sẵn sàng.") from None


@router.get("/api/huan-luyen")
def tac_vu_gan_nhat(request: Request):
    return {"job": request.app.state.huan_luyen_jobs.latest()}


@router.get("/api/huan-luyen/{job_id}")
def xem_tien_do(job_id: str, request: Request):
    try:
        return request.app.state.huan_luyen_jobs.get(job_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Không tìm thấy tác vụ; trạng thái mất sau khi khởi động lại máy chủ.") from None


@router.post("/api/huan-luyen/{job_id}/dung")
def dung(job_id: str, request: Request):
    try:
        return request.app.state.huan_luyen_jobs.cancel(job_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Không tìm thấy tác vụ.") from None
