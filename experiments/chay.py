"""Runner Logistic cấu hình cố định trên fold đã đóng băng; không dùng test cuối."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import sklearn

from data.chia_du_lieu import FILE_CHIA
from data.nap import DUONG_DAN_CSV, nap_du_lieu
from data.tien_xu_ly import BoTienXuLy
from experiments.cau_hinh import LOGISTIC_CO_DINH, NGUONG_CO_DINH
from experiments.chia_fold import FILE_CV, ROOT, kiem_tra_cv
from models.logistic import LogisticNumpy
from models.metrics import danh_gia_nhi_phan

METRICS = ("precision", "recall", "f1", "pr_auc_trapezoid", "average_precision")


def chay_fold(duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA, file_cv=FILE_CV, *, so_fold=1):
    """Trả báo cáo và dự đoán; mọi đối tượng học được tạo mới cho mỗi fold.

    Chỉ dùng cấu hình đã định trước, không tuning/calibration/threshold search.
    Không xuất bundle, không thay mô hình đang phục vụ API.
    """
    if type(so_fold) is not int or not 1 <= so_fold <= 25:
        raise ValueError("Số fold phải là số nguyên từ 1 đến 25.")
    paths = [Path(p) for p in (duong_dan, file_chia, file_cv)]
    snapshots = [p.read_bytes() for p in paths]
    hashes = [hashlib.sha256(b).hexdigest() for b in snapshots]
    X, y = nap_du_lieu(paths[0])
    holdout, cv = [json.loads(b.decode("utf-8")) for b in snapshots[1:]]
    folds = kiem_tra_cv(cv, holdout, y.to_numpy(), hashes[0], hashes[1])
    rows, predictions = [], []
    start = perf_counter()
    for fold in folds[:so_fold]:
        train, evaluation = fold["train_indices"], fold["evaluation_indices"]
        tick = perf_counter()
        bo = BoTienXuLy().fit(X.iloc[train])
        train_so = bo.transform(X.iloc[train]).to_numpy()
        eval_so = bo.transform(X.iloc[evaluation]).to_numpy()
        model = LogisticNumpy(**LOGISTIC_CO_DINH).fit(train_so, y.iloc[train].to_numpy())
        if not model.converged_:
            raise RuntimeError(f"{fold['fold_id']} chưa hội tụ; không công bố kết quả hoàn tất.")
        scores = model.predict_proba(eval_so)[:, 1]
        truth = y.iloc[evaluation].to_numpy()
        metrics = danh_gia_nhi_phan(truth, scores, threshold=NGUONG_CO_DINH)
        row = {
            **{k: fold[k] for k in ("fold_id", "repeat", "fold", "seed")},
            "n_train": len(train), "n_evaluation": len(evaluation),
            "train_positive": int(y.iloc[train].sum()), "evaluation_positive": int(truth.sum()),
            "n_test_used": 0, "n_features": train_so.shape[1],
            "bmi_median_train": float(bo.bmi_.trung_vi_),
            "converged": bool(model.converged_), "n_iter": int(model.n_iter_),
            "loss_initial": float(model.loss_history_[0]),
            "loss_final": float(model.loss_history_[-1]),
            **metrics, "elapsed_seconds": perf_counter() - tick,
        }
        rows.append(row)
        predictions.extend({"fold_id": fold["fold_id"], "csv_row_position": i,
                            "y_true": int(label), "score": float(score),
                            "y_pred": int(score >= NGUONG_CO_DINH)}
                           for i, label, score in zip(evaluation, truth, scores))
    if any(p.read_bytes() != b for p, b in zip(paths, snapshots)):
        raise ValueError("CSV hoặc bộ chia thay đổi trong lúc chạy; không lưu kết quả.")
    complete = so_fold == len(folds)
    summary = {}
    if complete:
        for metric in METRICS:
            values = np.array([r[metric] for r in rows])
            summary[metric] = {"mean": float(values.mean()), "std_ddof1": float(values.std(ddof=1))}
    report = {
        "schema_version": 1,
        "scope": "development_repeated_cv_fixed_logistic" if complete else "development_cv_smoke_check_partial",
        "model_id": "logistic_numpy_balanced_fixed_l2_0_1",
        "source_sha256": hashes[0], "holdout_manifest_sha256": hashes[1], "cv_manifest_sha256": hashes[2],
        "versions": {"numpy": np.__version__, "pandas": pd.__version__, "sklearn": sklearn.__version__},
        "config": {**LOGISTIC_CO_DINH, "threshold": NGUONG_CO_DINH,
                   "selection": "fixed_a_priori_no_search", "calibration": "none", "projection": "none"},
        "n_development": len(holdout["development_indices"]),
        "n_test_reserved": len(holdout["test_indices"]), "n_test_used": 0,
        "n_folds_expected": len(folds), "n_folds_completed": so_fold, "complete_25_folds": complete,
        "folds": rows, "summary": summary, "elapsed_seconds": perf_counter() - start,
        "limitations": [
            "fixed configuration, no inner tuning performed", "no final holdout evaluation",
            "uncalibrated scores and fixed threshold 0.5", "no baseline or PCA/LDA comparison yet",
            "repeated fold scores are dependent; sample std is descriptive, not a standard error",
            "no model artifact saved or connected to API",
        ],
    }
    return report, predictions


def luu_ket_qua(report, predictions, thu_muc):
    """Lưu hiện vật sau khi tất cả fold yêu cầu đã hoàn tất và nguồn còn nguyên."""
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    # Serialize trước để không ghi JSON chứa NaN hoặc dữ liệu chưa hoàn tất.
    payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    (thu_muc / "report.json").write_text(payload, encoding="utf-8")
    for name, rows in (("fold_metrics.csv", report["folds"]), ("predictions.csv", predictions)):
        with (thu_muc / name).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--so-fold", type=int, default=1, help="1 để kiểm tra luồng; 25 để chạy đủ")
    args = parser.parse_args()
    report, predictions = chay_fold(so_fold=args.so_fold)
    output = ROOT / "results" / "cv" / f"logistic_fixed_{args.so_fold:02d}_folds"
    luu_ket_qua(report, predictions, output)
    print("LOGISTIC CẤU HÌNH CỐ ĐỊNH; chưa đánh giá test cuối hoặc tuning.")
    print("Số fold hoàn tất:", report["n_folds_completed"], "/", report["n_folds_expected"])
    for row in report["folds"]:
        print(f"{row['fold_id']}: train={row['n_train']}, evaluation={row['n_evaluation']}, "
              f"hội tụ={row['converged']}, bước={row['n_iter']}")
        print("  " + ", ".join(f"{m}={row[m]:.6f}" for m in METRICS))
    print("Test cuối được sử dụng: 0")
    if not report["complete_25_folds"]:
        print("Mới kiểm tra một phần; chưa tổng hợp kết quả 25 fold.")
    print("Kết quả:", output)
