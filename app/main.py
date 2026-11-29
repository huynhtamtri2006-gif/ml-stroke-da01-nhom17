"""Màn Tổng quan ban đầu và API thống kê CSV; chưa có mô hình dự đoán."""

from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from data.kiem_ke import inspect_csv
from data.nap import DUONG_DAN_CSV
from data.chia_du_lieu import FILE_CHIA
from data.lay_mau import lay_mau_train

STATIC = Path(__file__).resolve().parent / "static"
BAO_CAO_TRAIN = STATIC.parents[1] / "results" / "preprocessing" / "kiem_tra_tien_xu_ly.json"


def tao_ung_dung(duong_dan_csv=DUONG_DAN_CSV, file_chia=FILE_CHIA,
                 file_bao_cao_train=BAO_CAO_TRAIN):
    ung_dung = FastAPI(title="DA-01 — Phân tích dữ liệu đột quỵ", version="0.1.0")
    duong_dan_csv = Path(duong_dan_csv)
    ung_dung.mount("/static", StaticFiles(directory=STATIC), name="static")

    @ung_dung.get("/", include_in_schema=False)
    def tong_quan():
        return FileResponse(STATIC / "index.html")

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
            "model_status": "not_implemented",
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


app = tao_ung_dung()
