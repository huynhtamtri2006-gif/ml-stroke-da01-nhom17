"""DA01-020: paired repeated CV, nested tuning, checkpoint theo outer fold."""

import argparse
import hashlib
import json
import platform
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import StratifiedKFold
from threadpoolctl import threadpool_limits

from data.chia_du_lieu import FILE_CHIA
from data.nap import DUONG_DAN_CSV, nap_du_lieu
from data.tien_xu_ly import BoTienXuLy
from experiments.cau_hinh import (BASELINE_GRIDS, INNER_FOLDS, L2_GRID,
                                  LDA_RIDGE_CV, NGUONG_CO_DINH, PCA_VARIANCE_TARGETS)
from experiments.chia_fold import FILE_CV, ROOT, kiem_tra_cv
from models.baselines import fit_baseline, diem_lop_1
from models.giam_chieu import PCANumpy, LDANumpy
from models.metrics import danh_gia_nhi_phan, pr_auc_hinh_thang
from models.thu_pca import so_chieu_can_giu

KET_QUA = ROOT / "results" / "experiments" / "full_cv"
METRICS = ("precision", "recall", "f1", "pr_auc_trapezoid", "average_precision")


def danh_sach_cau_hinh(d):
    configs = [{"config_id": name, "model_id": name, "projection": "full"} for name in BASELINE_GRIDS]
    configs.append({"config_id": "weighted_lr_full", "model_id": "logistic_numpy_balanced", "projection": "full"})
    configs += [{"config_id": f"pca_k{k:02d}", "model_id": "logistic_numpy_balanced", "projection": "pca", "k": k}
                for k in range(2, d + 1)]
    configs += [{"config_id": f"pca_var{int(target*100)}", "model_id": "logistic_numpy_balanced",
                 "projection": "pca", "variance_target": target} for target in PCA_VARIANCE_TARGETS]
    configs.append({"config_id": "lda_1d", "model_id": "logistic_numpy_balanced", "projection": "lda", "ridge": LDA_RIDGE_CV})
    return configs


def _prepare(X_train, y_train, X_validation):
    """Mọi đối tượng học chỉ fit train tương ứng, gồm cả inner train."""
    bo = BoTienXuLy().fit(X_train)
    tr, va = bo.transform(X_train).to_numpy(), bo.transform(X_validation).to_numpy()
    pca = PCANumpy(None).fit(tr)
    lda = LDANumpy(ridge=LDA_RIDGE_CV).fit(tr, y_train)
    return {"full": (tr, va), "pca": (pca.transform(tr), pca.transform(va)),
            "lda": (lda.transform(tr), lda.transform(va)), "ratios": pca.explained_variance_ratio_,
            "bmi_median_train": float(bo.bmi_.trung_vi_), "feature_names": bo.feature_names_}


def _view(prepared, config):
    tr, va = prepared[config["projection"]]
    if config["projection"] == "pca":
        k = config.get("k")
        if k is None:
            k = so_chieu_can_giu(prepared["ratios"], config["variance_target"])
        if k > tr.shape[1]:
            raise ValueError("k lớn hơn số thành phần PCA khả dụng trong train fold.")
        return tr[:, :k], va[:, :k]
    return tr, va


def _one_fold(X, y, fold, configs, progress=None):
    train, evaluation = fold["train_indices"], fold["evaluation_indices"]
    Xtr, ytr = X.iloc[train], y.iloc[train].to_numpy()
    seed = fold["seed"] + fold["fold"]
    if min(np.bincount(ytr, minlength=2)) < INNER_FOLDS:
        raise ValueError("Thiếu mẫu dương/âm cho inner tuning.")
    inner, indices = [], []
    for tr, va in StratifiedKFold(INNER_FOLDS, shuffle=True, random_state=seed).split(Xtr, ytr):
        inner.append((_prepare(Xtr.iloc[tr], ytr[tr], Xtr.iloc[va]), ytr[tr], ytr[va]))
        indices.append({"train_indices": np.asarray(train)[tr].tolist(), "validation_indices": np.asarray(train)[va].tolist()})
    metrics, tuning, predictions = [], [], []
    # Fit outer sau khi tạo inner splits; kết quả outer không đi vào tuning.
    outer = _prepare(Xtr, ytr, X.iloc[evaluation])
    for config in configs:
        tick = perf_counter()
        model_id = config["model_id"]
        grid = ([{"l2": v} for v in L2_GRID] if model_id == "logistic_numpy_balanced" else BASELINE_GRIDS[model_id])
        best = None
        for candidate, params in enumerate(grid):
            scores = []
            if model_id != "always_negative":
                for prepared, yi_train, yi_val in inner:
                    tr, va = _view(prepared, config)
                    model, _ = fit_baseline(model_id, tr, yi_train, params, seed)
                    scores.append(pr_auc_hinh_thang(yi_val, diem_lop_1(model, va)))
                mean = float(np.mean(scores))
                tuning.append({"config_id": config["config_id"], "candidate_id": candidate,
                               "params": params.copy(), "inner_pr_auc": scores, "mean_inner_pr_auc": mean})
            else:
                mean = 0.
            if best is None or mean > best[0] + 1e-12:
                best = mean, params.copy()
        tr, va = _view(outer, config)
        model, actual = fit_baseline(model_id, tr, ytr, best[1], seed)
        scores = diem_lop_1(model, va)
        row = {"config_id": config["config_id"], "model_id": model_id,
               "fold_id": fold["fold_id"], "repeat": fold["repeat"], "fold": fold["fold"],
               "seed": fold["seed"], "inner_seed": seed, "projection": config["projection"],
               "n_features_model": tr.shape[1], "n_train": len(train), "n_evaluation": len(evaluation),
               "train_positive": int(ytr.sum()), "evaluation_positive": int(y.iloc[evaluation].sum()),
               "n_test_used": 0, "bmi_median_train": outer["bmi_median_train"],
               "selected_params_json": json.dumps(best[1], sort_keys=True),
               "actual_config_json": json.dumps(actual, sort_keys=True),
               **danh_gia_nhi_phan(y.iloc[evaluation], scores, NGUONG_CO_DINH),
               "elapsed_seconds_tuning_and_final_model": perf_counter() - tick}
        metrics.append(row)
        predictions.extend({"config_id": config["config_id"], "fold_id": fold["fold_id"],
                            "csv_row_position": i, "y_true": int(label), "score": float(score),
                            "y_pred": int(score >= NGUONG_CO_DINH)}
                           for i, label, score in zip(evaluation, y.iloc[evaluation], scores))
        if progress:
            progress(f"  {fold['fold_id']} {config['config_id']}: xong ({len(metrics)}/{len(configs)})")
    return {"fold_id": fold["fold_id"], "inner_splits": indices, "tuning": tuning, "metrics": metrics}, pd.DataFrame(predictions)


def _atomic_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(text, encoding="utf-8")
    temp.replace(path)


def _check_checkpoint(report, predictions, fold, configs, y):
    ids = [c["config_id"] for c in configs]
    if (report["fold_id"] != fold["fold_id"] or [r["config_id"] for r in report["metrics"]] != ids
            or set(predictions.config_id) != set(ids)
            or len(predictions) != len(ids)*len(fold["evaluation_indices"])):
        raise ValueError("Checkpoint thiếu/trùng cấu hình hoặc dự đoán.")
    for row in report["metrics"]:
        expected = {"fold_id": fold["fold_id"], "repeat": fold["repeat"], "fold": fold["fold"],
                    "seed": fold["seed"], "inner_seed": fold["seed"] + fold["fold"],
                    "n_train": len(fold["train_indices"]), "n_evaluation": len(fold["evaluation_indices"]),
                    "train_positive": int(y.iloc[fold["train_indices"]].sum()),
                    "evaluation_positive": int(y.iloc[fold["evaluation_indices"]].sum()), "n_test_used": 0}
        if any(row.get(k) != v for k, v in expected.items()):
            raise ValueError("Checkpoint sai metadata của fold.")
        block = predictions[predictions.config_id == row["config_id"]]
        if (block.csv_row_position.tolist() != fold["evaluation_indices"]
                or block.y_true.tolist() != y.iloc[fold["evaluation_indices"]].tolist()
                or not (block.fold_id == fold["fold_id"]).all()
                or not np.array_equal(block.y_pred, (block.score >= NGUONG_CO_DINH).astype(int))):
            raise ValueError("Checkpoint sai chỉ số/nhãn/ngưỡng.")
        for key, value in danh_gia_nhi_phan(block.y_true, block.score, NGUONG_CO_DINH).items():
            if not np.isclose(row[key], value, atol=1e-12, rtol=1e-12):
                raise ValueError("Checkpoint có metrics không khớp score.")


def chay_day_du(duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA, file_cv=FILE_CV,
               *, so_fold=1, thu_muc=KET_QUA, progress=None):
    if type(so_fold) is not int or not 1 <= so_fold <= 25:
        raise ValueError("Số outer fold phải là 1..25.")
    paths = [Path(p) for p in (duong_dan, file_chia, file_cv)]
    before = [p.read_bytes() for p in paths]
    hashes = [hashlib.sha256(b).hexdigest() for b in before]
    X, y = nap_du_lieu(paths[0])
    holdout, cv = [json.loads(b) for b in before[1:]]
    folds = kiem_tra_cv(cv, holdout, y.to_numpy(), hashes[0], hashes[1])
    # Schema đặc trưng cố định, không fit toàn development để đếm d.
    from data.tien_xu_ly import MaHoaDacTrung
    # Đếm theo schema khai báo cố định, không fit để biết số chiều hoặc khi resume.
    d = len(MaHoaDacTrung.COT_SO) + sum(map(len, MaHoaDacTrung.MUC_PHAN_LOAI.values()))
    configs = danh_sach_cau_hinh(d)
    files = ("experiments/chay_day_du.py", "experiments/cau_hinh.py", "models/baselines.py",
             "models/logistic.py", "models/giam_chieu.py", "models/metrics.py", "models/thu_pca.py",
             "data/tien_xu_ly.py", "experiments/chia_fold.py", "data/nap.py",
             "data/chia_du_lieu.py", "data/thu_tien_xu_ly.py")
    identity = {"schema_version": 1, "source_sha256": hashes[0], "holdout_manifest_sha256": hashes[1],
                "cv_manifest_sha256": hashes[2], "configs": configs,
                "versions": {"python": platform.python_version(), "numpy": np.__version__,
                             "pandas": pd.__version__, "sklearn": sklearn.__version__},
                "code_sha256": {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in files},
                "threshold": NGUONG_CO_DINH, "calibration": "none"}
    signature = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    folder = Path(thu_muc)
    manifest_path = folder / "identity.json"
    if manifest_path.exists():
        if json.loads(manifest_path.read_text(encoding="utf-8")) != identity:
            raise ValueError("Thư mục kết quả thuộc nguồn/mã/cấu hình khác; không trộn hoặc ghi đè.")
    else:
        if folder.exists() and any(folder.iterdir()):
            raise ValueError("Thư mục có file nhưng thiếu identity; cần kiểm tra, không ghi đè.")
        _atomic_text(manifest_path, json.dumps(identity, ensure_ascii=False, indent=2) + "\n")
    def unchanged():
        if any(p.read_bytes() != b for p, b in zip(paths, before)):
            raise ValueError("Nguồn thay đổi trong lúc chạy; không lưu fold.")
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != sha for name, sha in identity["code_sha256"].items()):
            raise ValueError("Mã thay đổi trong lúc chạy; dừng để không trộn kết quả.")
    records = []
    for number, fold in enumerate(folds):
        checkpoint = folder / "folds" / (fold["fold_id"] + ".json")
        prediction_path = checkpoint.with_suffix(".csv")
        if checkpoint.exists():
            report = json.loads(checkpoint.read_text(encoding="utf-8"))
            if report["run_signature"] != signature or report["predictions_sha256"] != hashlib.sha256(prediction_path.read_bytes()).hexdigest():
                raise ValueError("Checkpoint không khớp signature hoặc file dự đoán.")
            _check_checkpoint(report, pd.read_csv(prediction_path, converters={"score": float}), fold, configs, y)
            if progress:
                progress(f"{fold['fold_id']}: dùng checkpoint đã kiểm tra.")
        elif number < so_fold:
            unchanged()
            if progress:
                progress(f"{fold['fold_id']}: bắt đầu inner tuning cho {len(configs)} cấu hình.")
            tick = perf_counter()
            with threadpool_limits(limits=1):
                report, predictions = _one_fold(X, y, fold, configs, progress)
            report.update(run_signature=signature, elapsed_seconds=perf_counter()-tick)
            _check_checkpoint(report, predictions, fold, configs, y)
            unchanged()
            _atomic_text(prediction_path, predictions.to_csv(index=False, lineterminator="\n"))
            report["predictions_sha256"] = hashlib.sha256(prediction_path.read_bytes()).hexdigest()
            _atomic_text(checkpoint, json.dumps(report, ensure_ascii=False, allow_nan=False) + "\n")
        else:
            continue
        records.extend(report["metrics"])
    unchanged()
    counts = {config["config_id"]: sum(r["config_id"] == config["config_id"] for r in records) for config in configs}
    complete = len(records) == len(configs)*25 and all(v == 25 for v in counts.values())
    state = {"schema_version": 1, "scope": "development_nested_cv_not_final_holdout", "run_signature": signature,
             "n_configurations": len(configs), "n_folds_expected": 25, "records_expected": len(configs)*25,
             "records_completed": len(records), "fold_counts_per_configuration": counts,
             "complete": complete, "n_test_used": 0, "n_test_reserved": len(holdout["test_indices"]),
             "limitations": ["no final holdout", "fixed threshold 0.5; no calibration",
                             "PCA k sweep is exploratory; no independent best-k claim",
                             "fold dependence; no Wilcoxon or winner claim at this stage",
                             "constant-score trapezoidal PR-AUC depends on endpoint convention",
                             "same candidate count and inner folds; compute costs differ"]}
    text = pd.DataFrame(records).to_csv(index=False, lineterminator="\n")
    _atomic_text(folder / "fold_metrics.csv", text)
    _atomic_text(folder / "run.json", json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    if folder.resolve() == KET_QUA.resolve():
        _atomic_text(ROOT / "results" / "fold_metrics.csv", text)
    return state


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--so-fold", type=int, default=1)
    args = parser.parse_args()
    state = chay_day_du(so_fold=args.so_fold, progress=lambda msg: print(msg, flush=True))
    print(f"Đã lưu {state['records_completed']}/{state['records_expected']} dòng metrics; đủ 25 fold mỗi cấu hình: {state['complete']}")
    print("Test cuối được sử dụng: 0")
    print("Kết quả:", KET_QUA)
