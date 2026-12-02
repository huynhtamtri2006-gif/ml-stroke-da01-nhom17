"""Sinh demo validation và tham số PCA/LDA/Logistic offline cho màn Ngưỡng."""

import json
import io
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from app.du_lieu_nguong import KET_QUA, sha, bien_doi, chieu_diem, kiem_tra_pipeline, gan_doi_tuong_goc
from data.nap import DUONG_DAN_CSV, nap_du_lieu
from data.chia_du_lieu import FILE_CHIA
from data.tien_xu_ly import MaHoaDacTrung
from models.huan_luyen_thu import huan_luyen_thu
from models.giam_chieu import PCANumpy, LDANumpy
from models.metrics import danh_gia_nhi_phan
from models.luu_mo_hinh import _versions


def tao_hien_vat(csv=DUONG_DAN_CSV, split=FILE_CHIA, output=KET_QUA):
    before = [Path(path).read_bytes() for path in (csv, split)]
    with threadpool_limits(limits=1):
        bo, model, report = huan_luyen_thu(csv, split)
        X, y = nap_du_lieu(csv)
        train = bo.transform(X.iloc[report["train_indices"]]).to_numpy()
        validation = bo.transform(X.iloc[report["validation_indices"]]).to_numpy()
        pca = PCANumpy(2).fit(train)
        lda = LDANumpy(ridge=1e-6).fit(train, y.iloc[report["train_indices"]].to_numpy())
    p = {"feature_names": bo.feature_names_, "categories": MaHoaDacTrung.MUC_PHAN_LOAI,
         "bmi_median": bo.bmi_.trung_vi_, "mean": bo.chuan_hoa_.mean_.to_dict(), "scale": bo.chuan_hoa_.scale_.to_dict(),
         "coef": model.coef_.tolist(), "intercept": float(model.intercept_),
         "pca_mean": pca.mean_.tolist(), "pca_components": pca.components_.tolist(),
         "lda_mean": lda.mean_.tolist(), "lda_components": lda.components_.tolist(), "lda_ridge": 1e-6,
         "config": {"l2": .1, "class_weight": "balanced", "calibration": "none", "selection": "fixed_demo_not_tuned"}}
    kiem_tra_pipeline(p)
    runtime = gan_doi_tuong_goc(p,bo)
    points = chieu_diem(runtime, X.iloc[report["validation_indices"]])
    expected = np.column_stack([model.predict_proba(validation)[:,1], pca.transform(validation), lda.transform(validation)])
    if not np.allclose(bien_doi(runtime, X.iloc[report["validation_indices"]]), validation, atol=1e-12, rtol=1e-12) or not np.allclose(points, expected, atol=1e-12, rtol=1e-12):
        raise ValueError("Tham số lưu không tái tạo được pipeline gốc.")
    table = pd.DataFrame(points, columns=["score", "PC1", "PC2", "LD1"])
    table.insert(0, "y_true", y.iloc[report["validation_indices"]].to_numpy())
    table.insert(0, "csv_row_position", report["validation_indices"])
    if any(Path(path).read_bytes() != raw for path, raw in zip((csv, split), before)):
        raise ValueError("Nguồn thay đổi khi sinh hiện vật.")
    meta = {"schema_version": 2, "versions":_versions(), "scope": "demo_validation_threshold_exploration_not_final_test",
            "model_id": "logistic_balanced_demo_threshold", "source_sha256": sha(before[0]), "holdout_manifest_sha256": sha(before[1]),
            "n_train": report["n_train"], "n_validation": report["n_validation"], "n_test_reserved": report["n_test_reserved"],
            "n_test_used": 0, "train_indices": report["train_indices"], "validation_indices": report["validation_indices"],
            "default_threshold": .5, "calibration": "none", "seed": report["seed"],
            "metrics_at_0_5": danh_gia_nhi_phan(table.y_true, table.score),
            "max_abs_roundtrip_error": float(np.max(np.abs(points-expected))),
            "limitations": ["single demo validation, not CV or final test", "fixed balanced LR l2=0.1; median BMI train",
                            "interactive threshold is not optimized or saved", "PCA/LDA for visualization, classifier uses full 21 features",
                            "uncalibrated score, not temporal stroke risk", "new unlabeled profiles excluded from metrics"]}
    folder = Path(output)
    folder.mkdir(parents=True, exist_ok=True)
    from experiments.chay_day_du import _atomic_text
    stream = io.BytesIO()
    joblib.dump(bo,stream)
    path = folder/"preprocessor.joblib.tmp"
    path.write_bytes(stream.getvalue())
    path.replace(folder/"preprocessor.joblib")
    _atomic_text(folder/"pipeline.json", json.dumps(p, ensure_ascii=False, allow_nan=False)+"\n")
    _atomic_text(folder/"validation.csv", table.to_csv(index=False, lineterminator="\n"))
    meta["artifact_sha256"] = {name: sha((folder/name).read_bytes()) for name in ("pipeline.json", "validation.csv", "preprocessor.joblib")}
    metadata_path = folder/"nguong.json.tmp"
    metadata_path.write_bytes((json.dumps(meta, ensure_ascii=False, allow_nan=False)+"\n").encode("utf-8"))
    metadata_path.replace(folder/"nguong.json")
    return meta


if __name__ == "__main__":
    m = tao_hien_vat()
    print("DEMO KHÁM PHÁ NGƯỠNG, không chọn ngưỡng tối ưu.")
    print("Train / validation:", m["n_train"], "/", m["n_validation"])
    print("Test cuối được sử dụng:", m["n_test_used"])
    print("Ma trận validation ở 0.5:", {k: m["metrics_at_0_5"][k] for k in ("tn", "fp", "fn", "tp")})
    print("Sai lệch score/tọa độ khi lưu tham số:", m["max_abs_roundtrip_error"])
    print("Kết quả:", KET_QUA)
