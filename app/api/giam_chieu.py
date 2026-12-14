"""API hiện vật giảm chiều chỉ đọc, không fit hoặc ghi dữ liệu."""

import hashlib
import io
from pathlib import Path
import numpy as np
import pandas as pd

from fastapi import APIRouter, HTTPException, Request, Query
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


@router.get("/api/giam-chieu/diem")
def diem_giam_chieu(request: Request, subset: str = Query("validation", pattern="^(train|validation)$")):
    folder, report = _doc(request)
    try:
        raw = (Path(folder)/"toa_do_pca.csv").read_bytes()
        if hashlib.sha256(raw).hexdigest() != report["artifact_sha256"]["toa_do_pca.csv"]:
            raise ValueError("Coordinates changed.")
        table = pd.read_csv(io.BytesIO(raw))
        table = table[table.subset == subset].copy()
        expected = report["train_indices" if subset == "train" else "validation_indices"]
        if (table.csv_row_position.tolist() != expected or not np.isin(table.stroke, [0, 1]).all()
                or not np.isfinite(table[["PC1", "PC2"]].to_numpy()).all()):
            raise ValueError("Invalid coordinate rows.")
        original = len(table)
        if original > 4999:
            table = table.iloc[np.sort(np.random.default_rng(report["seed"]).choice(original, 4999, replace=False))]
        return {"subset": subset, "n_original": original, "n_shown": len(table), "point_limit": 4999,
                "scope": report["scope"], "n_test_used": 0, "points": table.to_dict(orient="records")}
    except (OSError, ValueError, KeyError, TypeError):
        raise HTTPException(503, "Chưa có tọa độ PCA hợp lệ để tương tác.") from None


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
