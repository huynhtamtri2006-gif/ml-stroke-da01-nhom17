"""Read a compact offline research report; do not expose row-level CV predictions."""

import json
import math
from pathlib import Path
from fastapi import APIRouter, Request, HTTPException, Query
from fastapi.responses import Response
from analysis.tong_hop_ung_dung import OUTPUT, SOURCES, FILES, digest

router = APIRouter()


def read_report(folder):
    raw = (Path(folder)/"report.json").read_bytes()
    manifest = json.loads((Path(folder)/"manifest.json").read_bytes())
    if manifest.get("schema_version") != 1 or manifest.get("report_sha256") != digest(raw):
        raise ValueError("Web report hash mismatch.")
    report = json.loads(raw)
    if report["schema_version"] != 1 or report["n_folds"] != 25 or report["n_test_used"] != 0:
        raise ValueError("Invalid web study report.")
    if set(report["provenance"]) != set(SOURCES) or set(report["artifact_sha256"]) != FILES-{"report.json", "manifest.json"}:
        raise ValueError("Incomplete provenance.")
    for key, path in SOURCES.items():
        if digest(path.read_bytes()) != report["provenance"][key]:
            raise ValueError("Research source changed; export offline again.")
    if len(report["cv_curves"]) != 20 or len(report["calibration"]) != 44 or len(report["costs"]) != 4224:
        raise ValueError("Incomplete study rows.")
    def finite(value):
        if isinstance(value, dict):
            return all(finite(v) for v in value.values())
        if isinstance(value, list):
            return all(finite(v) for v in value)
        return not isinstance(value, float) or math.isfinite(value)
    if not finite(report):
        raise ValueError("Non-finite study values.")
    return report


def checked(request):
    try:
        folder, csv, split = request.app.state.nguon_nghien_cuu
        report = read_report(folder)
        if report["source_sha256"] != digest(Path(csv).read_bytes()) or report["holdout_manifest_sha256"] != digest(Path(split).read_bytes()):
            raise ValueError("Research does not match current app dataset.")
        return Path(folder), report
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        raise HTTPException(503, "Chưa có kết quả nghiên cứu hợp lệ. Cần tổng hợp lại hiện vật offline.") from None


@router.get("/api/nghien-cuu")
def research(request: Request, ratio: int = Query(20, ge=5, le=100)):
    _, report = checked(request)
    return {**report, "costs": [r for r in report["costs"] if r["cost_ratio_fn_fp"] == ratio],
            "cost_ratio": ratio}


@router.get("/api/nghien-cuu/tep/{name}")
def artifact(name: str, request: Request):
    if name not in FILES:
        raise HTTPException(404, "Không có hiện vật này.")
    folder, report = checked(request)
    try:
        raw = (folder/name).read_bytes()
        if name not in {"report.json", "manifest.json"} and digest(raw) != report["artifact_sha256"][name]:
            raise ValueError("Artifact changed.")
    except (OSError, ValueError):
        raise HTTPException(503, "Hiện vật bị thiếu hoặc không khớp nguồn.") from None
    media = "image/png" if name.endswith(".png") else "application/json" if name.endswith(".json") else "text/csv; charset=utf-8"
    headers = {"Cache-Control": "no-store"}
    if not name.endswith(".png"):
        headers["Content-Disposition"] = f'attachment; filename="{name}"'
    return Response(raw, media_type=media, headers=headers)
