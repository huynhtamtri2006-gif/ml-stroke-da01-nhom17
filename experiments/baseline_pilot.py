"""Pilot bốn baseline, inner tuning train-only trên một outer fold đã lưu."""

import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import StratifiedKFold

from data.chia_du_lieu import FILE_CHIA
from data.nap import DUONG_DAN_CSV, nap_du_lieu
from data.tien_xu_ly import BoTienXuLy
from experiments.cau_hinh import BASELINE_GRIDS, INNER_FOLDS, NGUONG_CO_DINH
from experiments.chia_fold import FILE_CV, ROOT, kiem_tra_cv
from models.baselines import fit_baseline, diem_lop_1
from models.metrics import danh_gia_nhi_phan, pr_auc_hinh_thang

KET_QUA = ROOT / "results" / "baselines" / "pilot_r01_f01"


def chon_tham_so_train(X, y, *, seed):
    """Không nhận outer evaluation; fit tiền xử lý riêng trên từng inner train."""
    y = np.asarray(y)
    if y.shape != (len(X),) or not np.isin(y, [0, 1]).all() or min(np.bincount(y.astype(int), minlength=2)) < INNER_FOLDS:
        raise ValueError("Outer train cần đủ mẫu hai lớp cho inner 3-fold.")
    splitter = StratifiedKFold(n_splits=INNER_FOLDS, shuffle=True, random_state=seed)
    inner_data, inner_indices = [], []
    for tr, va in splitter.split(X, y):
        bo = BoTienXuLy().fit(X.iloc[tr])
        inner_data.append((bo.transform(X.iloc[tr]).to_numpy(), y[tr],
                           bo.transform(X.iloc[va]).to_numpy(), y[va]))
        inner_indices.append({"train_positions": tr.tolist(), "validation_positions": va.tolist()})
    chosen, traces = {"always_negative": {}}, []
    for model_id, grid in BASELINE_GRIDS.items():
        if model_id == "always_negative":
            continue
        best = None
        for candidate_id, params in enumerate(grid):
            scores, configs = [], []
            for Xtr, ytr, Xva, yva in inner_data:
                model, config = fit_baseline(model_id, Xtr, ytr, params, seed)
                scores.append(pr_auc_hinh_thang(yva, diem_lop_1(model, Xva)))
                configs.append(config)
            mean = float(np.mean(scores))
            traces.append({"model_id": model_id, "candidate_id": candidate_id, "params": params.copy(),
                           "inner_scores": scores, "mean_inner_pr_auc_trapezoid": mean,
                           "inner_actual_configs": configs})
            if best is None or mean > best[0] + 1e-12:
                best = mean, params.copy()
        chosen[model_id] = best[1]
    return chosen, traces, inner_indices


def chay_pilot(duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA, file_cv=FILE_CV):
    paths = [Path(p) for p in (duong_dan, file_chia, file_cv)]
    before = [p.read_bytes() for p in paths]
    hashes = [hashlib.sha256(b).hexdigest() for b in before]
    X, y = nap_du_lieu(paths[0])
    holdout, cv = [json.loads(b) for b in before[1:]]
    fold = kiem_tra_cv(cv, holdout, y.to_numpy(), hashes[0], hashes[1])[0]
    train, evaluation = fold["train_indices"], fold["evaluation_indices"]
    Xtr, ytr = X.iloc[train], y.iloc[train].to_numpy()
    seed = fold["seed"] + fold["fold"]
    tick = perf_counter()
    chosen, tuning, inner_indices = chon_tham_so_train(Xtr, ytr, seed=seed)
    bo = BoTienXuLy().fit(Xtr)
    train_so, evaluation_so = bo.transform(Xtr).to_numpy(), bo.transform(X.iloc[evaluation]).to_numpy()
    metrics, predictions = [], []
    for model_id, params in chosen.items():
        model, config = fit_baseline(model_id, train_so, ytr, params, seed)
        scores = diem_lop_1(model, evaluation_so)
        metrics.append({"model_id": model_id, "fold_id": fold["fold_id"], "seed": fold["seed"],
                        "n_train": len(train), "n_evaluation": len(evaluation),
                        "train_positive": int(ytr.sum()), "evaluation_positive": int(y.iloc[evaluation].sum()),
                        "n_test_used": 0, "selected_params": params, "actual_config": config,
                        **danh_gia_nhi_phan(y.iloc[evaluation], scores, NGUONG_CO_DINH)})
        predictions.extend({"model_id": model_id, "fold_id": fold["fold_id"], "csv_row_position": i,
                            "y_true": int(label), "score": float(score), "y_pred": int(score >= NGUONG_CO_DINH)}
                           for i, label, score in zip(evaluation, y.iloc[evaluation], scores))
    if any(p.read_bytes() != b for p, b in zip(paths, before)):
        raise ValueError("Nguồn thay đổi trong lúc chạy pilot.")
    report = {
        "schema_version": 1, "scope": "baseline_one_outer_fold_pilot_not_final_comparison",
        "source_sha256": hashes[0], "holdout_manifest_sha256": hashes[1], "cv_manifest_sha256": hashes[2],
        "versions": {"numpy": np.__version__, "pandas": pd.__version__, "sklearn": sklearn.__version__},
        "fold_id": fold["fold_id"], "train_indices": train, "evaluation_indices": evaluation,
        "n_outer_folds_completed": 1, "n_outer_folds_expected": 25, "n_test_used": 0,
        "n_test_reserved": len(holdout["test_indices"]), "bmi_median_outer_train": float(bo.bmi_.trung_vi_),
        "inner_seed": seed, "inner_folds": INNER_FOLDS, "inner_indices_local_to_outer_train": inner_indices,
        "candidate_grids": BASELINE_GRIDS, "tuning": tuning,
        "selection": "max_mean_inner_pr_auc_trapezoid_ties_1e_12_first_candidate",
        "threshold": NGUONG_CO_DINH, "calibration": "none", "metrics": metrics,
        "elapsed_seconds": perf_counter() - tick,
        "limitations": ["one outer fold pilot; not 25-fold result or final holdout",
                        "same 3 candidates x 3 inner folds per tunable family; compute costs differ",
                        "always-negative has no tuning and constant score zero",
                        "constant-score trapezoidal PR-AUC=(1+positive prevalence)/2; AP=prevalence",
                        "fixed threshold 0.5, uncalibrated outputs; no threshold search",
                        "small predefined grids, not global optimization; no PCA/LDA comparison yet",
                        "no model bundle saved or connected to API"],
    }
    return report, predictions


def luu_ket_qua(report, predictions, folder=KET_QUA):
    folder = Path(folder)
    payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "report.json").write_text(payload, encoding="utf-8")
    rows = [{k: v for k, v in r.items() if k not in ("selected_params", "actual_config")} for r in report["metrics"]]
    for name, data in (("fold_metrics.csv", rows), ("predictions.csv", predictions)):
        with (folder / name).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)


if __name__ == "__main__":
    report, predictions = chay_pilot()
    luu_ket_qua(report, predictions)
    print("BASELINE PILOT: 1/25 outer fold; chưa phải so sánh cuối.")
    print("Inner tuning: 3 ứng viên x 3 fold cho mỗi họ mô hình có tuning.")
    for row in report["metrics"]:
        print(f"{row['model_id']}: PR-AUC={row['pr_auc_trapezoid']:.6f}, AP={row['average_precision']:.6f}, "
              f"F1={row['f1']:.6f}; chọn {row['selected_params']}")
    print("Test cuối được sử dụng: 0")
    print("Lưu ý: score hằng có PR-AUC hình thang phụ thuộc endpoint; không dùng riêng chỉ số này để kết luận baseline tốt nhất.")
    print("Kết quả:", KET_QUA)
