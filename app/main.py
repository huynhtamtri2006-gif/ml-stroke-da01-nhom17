"""Màn Tổng quan và dự đoán bằng gói Logistic demo đã lưu."""

from pathlib import Path
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.du_doan import router as du_doan_router
from app.api.huan_luyen import router as huan_luyen_router
from app.api.giam_chieu import router as giam_chieu_router
from app.api.so_sanh import router as so_sanh_router
from app.api.nguong import router as nguong_router
from app.api.doi_chieu import router as doi_chieu_router
from app.api.nghien_cuu import router as nghien_cuu_router
from analysis.tong_hop_ung_dung import OUTPUT as NGHIEN_CUU
from models.ung_dung import FOLDER as BO_MO_HINH, load as nap_bo_mo_hinh
from app.du_lieu_nguong import KET_QUA as KET_QUA_NGUONG
from analysis.so_sanh import KET_QUA as KET_QUA_SO_SANH
from experiments.chia_fold import FILE_CV
from analysis.ve_hinh import KET_QUA as KET_QUA_GIAM_CHIEU
from app.tac_vu_huan_luyen import QuanLyHuanLuyen
from models.luu_mo_hinh import GOI_DEMO, nap_goi

from data.kiem_ke import inspect_csv
from data.nap import DUONG_DAN_CSV
from data.chia_du_lieu import FILE_CHIA
from data.lay_mau import lay_mau_train

STATIC = Path(__file__).resolve().parent / "static"
BAO_CAO_TRAIN = STATIC.parents[1] / "results" / "preprocessing" / "kiem_tra_tien_xu_ly.json"


def tao_ung_dung(duong_dan_csv=DUONG_DAN_CSV, file_chia=FILE_CHIA,
                 file_bao_cao_train=BAO_CAO_TRAIN, thu_muc_mo_hinh=None,
                 thu_muc_giam_chieu=KET_QUA_GIAM_CHIEU, thu_muc_so_sanh=KET_QUA_SO_SANH,
                 thu_muc_nguong=KET_QUA_NGUONG, thu_muc_so_mo_hinh=None,
                 thu_muc_nghien_cuu=NGHIEN_CUU):
    @asynccontextmanager
    async def lifespan(application):
        try:
            yield
        finally:
            application.state.huan_luyen_jobs.close()

    ung_dung = FastAPI(title="DA-01 — Phân tích dữ liệu đột quỵ", version="0.1.0", lifespan=lifespan)
    ung_dung.include_router(du_doan_router)
    ung_dung.include_router(huan_luyen_router)
    ung_dung.include_router(giam_chieu_router)
    ung_dung.include_router(so_sanh_router)
    ung_dung.include_router(nguong_router)
    ung_dung.include_router(doi_chieu_router)
    ung_dung.include_router(nghien_cuu_router)
    ung_dung.state.nguon_nghien_cuu = (thu_muc_nghien_cuu, duong_dan_csv, file_chia)
    ung_dung.state.bo_mo_hinh = None
    if thu_muc_so_mo_hinh is not None:
        try:
            ung_dung.state.bo_mo_hinh = nap_bo_mo_hinh(thu_muc_so_mo_hinh, duong_dan_csv, file_chia)
        except Exception:
            logging.getLogger(__name__).warning("Chưa nạp được bộ mô hình đối chiếu.", exc_info=True)
    ung_dung.state.nguon_nguong = (thu_muc_nguong, duong_dan_csv, file_chia)
    ung_dung.state.nguon_so_sanh = (thu_muc_so_sanh, duong_dan_csv, file_chia, FILE_CV)
    ung_dung.state.nguon_giam_chieu = (thu_muc_giam_chieu, duong_dan_csv, file_chia)
    duong_dan_csv = Path(duong_dan_csv)
    ung_dung.state.huan_luyen_jobs = QuanLyHuanLuyen(duong_dan_csv, file_chia)
    # Chỉ nạp một lần khi tạo ứng dụng; request không fit hoặc đọc lại bundle.
    ung_dung.state.goi_mo_hinh = None
    if thu_muc_mo_hinh is not None:
        try:
            ung_dung.state.goi_mo_hinh = nap_goi(thu_muc_mo_hinh, duong_dan_csv, file_chia)
        except Exception:
            logging.getLogger(__name__).warning(
                "Không nạp được gói Logistic demo; API dự đoán sẽ trả 503.", exc_info=True)
    ung_dung.mount("/static", StaticFiles(directory=STATIC), name="static")

    @ung_dung.get("/favicon.ico", include_in_schema=False)
    def favicon():
        return FileResponse(STATIC / "favicon.svg", media_type="image/svg+xml")

    @ung_dung.get("/", include_in_schema=False)
    def tong_quan():
        return FileResponse(STATIC / "index.html")

    @ung_dung.get("/du-doan", include_in_schema=False)
    def man_du_doan():
        return FileResponse(STATIC / "du-doan.html")

    @ung_dung.get("/huan-luyen", include_in_schema=False)
    def man_huan_luyen():
        return FileResponse(STATIC / "huan-luyen.html")

    @ung_dung.get("/giam-chieu", include_in_schema=False)
    def man_giam_chieu():
        return FileResponse(STATIC / "giam-chieu.html")

    @ung_dung.get("/so-sanh", include_in_schema=False)
    def man_so_sanh():
        return FileResponse(STATIC / "so-sanh.html")

    @ung_dung.get("/nguong-canh-bao", include_in_schema=False)
    def man_nguong():
        return FileResponse(STATIC / "nguong-canh-bao.html")

    @ung_dung.get("/api/thong-ke")
    def thong_ke():
        """Đọc dữ liệu thật mỗi yêu cầu; không fit hoặc ghi đè CSV/báo cáo."""
        try:
            bao_cao = inspect_csv(duong_dan_csv)
        except FileNotFoundError:
            raise HTTPException(status_code=503, detail="Chưa tìm thấy CSV để thống kê.") from None
        except (ValueError, UnicodeError):
            raise HTTPException(status_code=503, detail="CSV không hợp lệ; cần kiểm tra dữ liệu nguồn.") from None
        except OSError:
            raise HTTPException(status_code=503, detail="Không thể đọc CSV; kiểm tra quyền truy cập.") from None

        return {
            "scope": "full_csv_descriptive_statistics",
            "description": bao_cao["scope"],
            "counts": bao_cao["counts"],
            "positive_rate": bao_cao["positive_rate"],
            "missing_by_column": bao_cao["missing_by_column"],
            "bmi_missing_by_stroke": bao_cao["bmi_missing_by_stroke"],
            "categorical_counts": bao_cao["categorical_counts"],
            "source": {
                "url": bao_cao["source_url"], "filename": bao_cao["filename"],
                "sha256": bao_cao["sha256"], "bytes": bao_cao["bytes"],
            },
            "generated_at_utc": bao_cao["generated_at_utc"],
            "warnings": bao_cao["warnings"],
            "model_status": "demo_ready" if ung_dung.state.goi_mo_hinh is not None else "unavailable",
        }

    @ung_dung.get("/api/mau")
    def mau_train(limit: int = Query(default=5, ge=1, le=20)):
        try:
            return lay_mau_train(duong_dan_csv, file_chia, file_bao_cao_train, limit)
        except (OSError, ValueError, KeyError, TypeError):
            raise HTTPException(
                status_code=503,
                detail="Chưa đọc được mẫu train hợp lệ. Kiểm tra CSV, bản chia và báo cáo tiền xử lý.",
            ) from None

    return ung_dung


app = tao_ung_dung(thu_muc_mo_hinh=GOI_DEMO, thu_muc_so_mo_hinh=BO_MO_HINH)
