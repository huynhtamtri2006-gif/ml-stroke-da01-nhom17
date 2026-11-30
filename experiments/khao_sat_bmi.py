"""BMI 4 phương án x full/PCA90; nested CV, cùng evaluation cohort để so sánh."""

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

from data.bmi import PHUONG_AN_BMI, MOC_TUOI, BoTienXuLyBMI, mat_na_giu_mau
from data.chia_du_lieu import FILE_CHIA
from data.nap import DUONG_DAN_CSV, nap_du_lieu
from experiments.cau_hinh import INNER_FOLDS, L2_GRID, NGUONG_CO_DINH
from experiments.chia_fold import FILE_CV, ROOT, kiem_tra_cv
from experiments.chay_day_du import _atomic_text
from models.baselines import fit_baseline, diem_lop_1
from models.giam_chieu import PCANumpy
from models.metrics import danh_gia_nhi_phan, pr_auc_hinh_thang
from models.thu_pca import so_chieu_can_giu

KET_QUA = ROOT / "results" / "bmi_cv"
VIEWS = ("full", "pca90")
COMMON = "observed_bmi_common"
ALL = "all_evaluation"


def _prepare(X_train, y_train, X_eval, method):
    used_train = X_train.loc[mat_na_giu_mau(X_train, method)]
    used_eval = X_eval.loc[mat_na_giu_mau(X_eval, method)]
    truth_train = y_train.loc[used_train.index].to_numpy()
    if set(truth_train.tolist()) != {0, 1} or len(used_eval) < 1:
        raise ValueError("Lọc BMI làm train thiếu lớp hoặc evaluation rỗng; không bỏ qua fold.")
    bo = BoTienXuLyBMI(method).fit(used_train)
    tr, va = bo.transform(used_train).to_numpy(), bo.transform(used_eval).to_numpy()
    pca = PCANumpy(None).fit(tr)
    k = so_chieu_can_giu(pca.explained_variance_ratio_, .9)
    common_mask = used_eval.bmi.notna().to_numpy()
    meta = {"n_features_after_preprocessing": tr.shape[1], "n_train_used": len(tr),
            "n_train_removed": len(X_train)-len(tr),
            "train_positive_used": int(truth_train.sum()),
            "train_positive_removed": int(y_train.sum()-truth_train.sum()),
            "bmi_median_train": bo.bmi_.trung_vi_,
            "age_group_medians_train": {str(g): v for g, v in bo.bmi_.trung_vi_nhom_.items()},
            "age_group_observed_counts_train": {str(g): v for g, v in bo.bmi_.so_bmi_quan_sat_nhom_.items()},
            "pca_rank_train": pca.rank_, "pca_k90_train": k,
            "pca_variance_retained90_train": float(pca.explained_variance_ratio_[:k].sum()),
            "pca_k_thresholds_train": {str(t): so_chieu_can_giu(pca.explained_variance_ratio_, t)
                                      for t in (.8, .9, .95)},
            "pca_variance_ratios_train": pca.explained_variance_ratio_.tolist()}
    return {"full": (tr, va), "pca90": (pca.transform(tr)[:, :k], pca.transform(va)[:, :k]),
            "y_train": truth_train, "eval_indices": used_eval.index.tolist(),
            "common_mask": common_mask, "train_indices": used_train.index.tolist(), "meta": meta}


def _one_fold(X, y, fold, progress=None):
    tick = perf_counter()
    train, evaluation = fold["train_indices"], fold["evaluation_indices"]
    seed = fold["seed"] + fold["fold"]
    Xtr, ytr, Xev = X.iloc[train], y.iloc[train], X.iloc[evaluation]
    if min(np.bincount(ytr.to_numpy(), minlength=2)) < INNER_FOLDS:
        raise ValueError("Train không đủ mẫu hai lớp để inner 3-fold.")
    splits = list(StratifiedKFold(INNER_FOLDS, shuffle=True, random_state=seed).split(Xtr, ytr))
    split_records = [{"train_indices": Xtr.iloc[tr].index.tolist(),
                      "validation_indices": Xtr.iloc[va].index.tolist()} for tr, va in splits]
    rows, predictions, tuning, method_meta = [], [], [], {}
    for method in PHUONG_AN_BMI:
        inner = [_prepare(Xtr.iloc[tr], ytr.iloc[tr], Xtr.iloc[va], method) for tr, va in splits]
        outer = _prepare(Xtr, ytr, Xev, method)
        method_meta[method] = {**outer["meta"], "train_indices_used": outer["train_indices"],
                               "inner_train_indices_used": [p["train_indices"] for p in inner]}
        for view in VIEWS:
            config_id = f"bmi_{method}_{view}"
            best = None
            for candidate, l2 in enumerate(L2_GRID):
                scores = []
                for prepared in inner:
                    tr, va = prepared[view]
                    model, _ = fit_baseline("logistic_numpy_balanced", tr, prepared["y_train"], {"l2": l2}, seed)
                    mask = prepared["common_mask"]
                    indices = np.asarray(prepared["eval_indices"])[mask]
                    if indices.size == 0 or y.loc[indices].sum() == 0:
                        raise ValueError("Inner validation có BMI quan sát thiếu lớp dương; không chọn tham số âm thầm.")
                    scores.append(pr_auc_hinh_thang(y.loc[indices], diem_lop_1(model, va)[mask]))
                mean = float(np.mean(scores))
                tuning.append({"config_id": config_id, "candidate_id": candidate, "l2": l2,
                               "inner_scores_common": scores, "mean_inner_pr_auc_common": mean})
                if best is None or mean > best[0] + 1e-12:
                    best = mean, l2
            tr, va = outer[view]
            model, _ = fit_baseline("logistic_numpy_balanced", tr, outer["y_train"], {"l2": best[1]}, seed)
            scores = diem_lop_1(model, va)
            cohorts = [(COMMON, outer["common_mask"])]
            if method != "drop_rows":
                cohorts.append((ALL, np.ones(len(scores), dtype=bool)))
            for cohort, mask in cohorts:
                indices = np.asarray(outer["eval_indices"])[mask]
                truth = y.loc[indices]
                if indices.size == 0 or truth.sum() == 0:
                    raise ValueError("Evaluation cohort không có mẫu dương; không báo PR-AUC giả.")
                row = {"config_id": config_id, "bmi_method": method, "projection": view,
                       "evaluation_cohort": cohort, "fold_id": fold["fold_id"],
                       "repeat": fold["repeat"], "fold": fold["fold"], "seed": fold["seed"],
                       "inner_seed": seed, "n_train_original": len(train),
                       "n_train_used": len(tr), "n_train_removed": len(train)-len(tr),
                       "train_positive_used": int(outer["y_train"].sum()),
                       "train_positive_removed": int(ytr.sum()-outer["y_train"].sum()),
                       "n_evaluation_original": len(evaluation), "n_evaluation_used": len(indices),
                       "n_evaluation_excluded": len(evaluation)-len(indices),
                       "evaluation_positive_used": int(truth.sum()),
                       "evaluation_positive_excluded": int(y.iloc[evaluation].sum()-truth.sum()),
                       "n_features_model": tr.shape[1], "n_features_after_preprocessing": outer["meta"]["n_features_after_preprocessing"],
                       "pca_k90_train": outer["meta"]["pca_k90_train"],
                       "pca_variance_retained90_train": outer["meta"]["pca_variance_retained90_train"],
                       "selected_l2": best[1], "n_test_used": 0,
                       **danh_gia_nhi_phan(truth, scores[mask], NGUONG_CO_DINH)}
                rows.append(row)
                predictions.extend({"config_id": config_id, "evaluation_cohort": cohort,
                                    "fold_id": fold["fold_id"], "csv_row_position": int(i),
                                    "y_true": int(label), "score": float(score), "y_pred": int(score >= NGUONG_CO_DINH)}
                                   for i, label, score in zip(indices, truth, scores[mask]))
            if progress:
                progress(f"  {fold['fold_id']} {config_id}: xong; train={len(tr)}, k90={outer['meta']['pca_k90_train']}")
    return {"fold_id": fold["fold_id"], "inner_splits": split_records, "method_metadata": method_meta,
            "tuning": tuning, "metrics": rows, "elapsed_seconds": perf_counter()-tick}, pd.DataFrame(predictions)


def _check(report, predictions, fold, X, y):
    expected_keys = [(f"bmi_{method}_{view}", cohort) for method in PHUONG_AN_BMI for view in VIEWS
                     for cohort in ((COMMON,) if method == "drop_rows" else (COMMON, ALL))]
    actual_keys = [(r["config_id"], r["evaluation_cohort"]) for r in report["metrics"]]
    if report["fold_id"] != fold["fold_id"] or actual_keys != expected_keys:
        raise ValueError("Checkpoint BMI thiếu/trùng cấu hình/cohort.")
    if len(predictions.groupby(["config_id", "evaluation_cohort"])) != len(expected_keys):
        raise ValueError("Checkpoint BMI có cohort dự đoán thừa hoặc thiếu.")
    observed = [i for i in fold["evaluation_indices"] if pd.notna(X.iloc[i].bmi)]
    for row in report["metrics"]:
        indices = observed if row["evaluation_cohort"] == COMMON else fold["evaluation_indices"]
        tr = [i for i in fold["train_indices"] if row["bmi_method"] != "drop_rows" or pd.notna(X.iloc[i].bmi)]
        expected = {"fold_id": fold["fold_id"], "seed": fold["seed"], "repeat": fold["repeat"], "fold": fold["fold"],
                    "inner_seed": fold["seed"]+fold["fold"], "n_evaluation_used": len(indices),
                    "n_evaluation_original": len(fold["evaluation_indices"]),
                    "n_evaluation_excluded": len(fold["evaluation_indices"])-len(indices),
                    "evaluation_positive_used": int(y.iloc[indices].sum()),
                    "evaluation_positive_excluded": int(y.iloc[fold["evaluation_indices"]].sum()-y.iloc[indices].sum()),
                    "n_train_used": len(tr), "n_train_original": len(fold["train_indices"]),
                    "n_train_removed": len(fold["train_indices"])-len(tr),
                    "train_positive_used": int(y.iloc[tr].sum()),
                    "train_positive_removed": int(y.iloc[fold["train_indices"]].sum()-y.iloc[tr].sum()), "n_test_used": 0}
        if any(row.get(k) != v for k, v in expected.items()):
            raise ValueError("Checkpoint BMI sai số mẫu/metadata.")
        block = predictions[(predictions.config_id == row["config_id"]) & (predictions.evaluation_cohort == row["evaluation_cohort"])]
        if (block.csv_row_position.tolist() != indices or block.y_true.tolist() != y.iloc[indices].tolist()
                or not (block.fold_id == fold["fold_id"]).all()
                or not np.array_equal(block.y_pred, (block.score >= NGUONG_CO_DINH).astype(int))):
            raise ValueError("Checkpoint BMI sai mẫu/nhãn/score.")
        for key, value in danh_gia_nhi_phan(block.y_true, block.score, NGUONG_CO_DINH).items():
            if not np.isclose(row[key], value, rtol=1e-12, atol=1e-12):
                raise ValueError("Checkpoint BMI metrics không khớp score.")
    if len(predictions) != sum(r["n_evaluation_used"] for r in report["metrics"]):
        raise ValueError("Checkpoint BMI sai tổng dự đoán.")


def chay_bmi(duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA, file_cv=FILE_CV,
            *, so_fold=1, thu_muc=KET_QUA, progress=None):
    if type(so_fold) is not int or not 1 <= so_fold <= 25:
        raise ValueError("Số fold phải là 1..25.")
    paths = [Path(p) for p in (duong_dan, file_chia, file_cv)]
    before = [p.read_bytes() for p in paths]
    hashes = [hashlib.sha256(b).hexdigest() for b in before]
    X, y = nap_du_lieu(paths[0])
    holdout, cv = [json.loads(b) for b in before[1:]]
    folds = kiem_tra_cv(cv, holdout, y.to_numpy(), hashes[0], hashes[1])
    code_files = ("experiments/khao_sat_bmi.py", "data/bmi.py", "data/tien_xu_ly.py", "data/nap.py",
                  "data/chia_du_lieu.py", "data/thu_tien_xu_ly.py", "experiments/cau_hinh.py",
                  "experiments/chia_fold.py", "experiments/chay_day_du.py", "models/baselines.py",
                  "models/logistic.py", "models/giam_chieu.py", "models/thu_pca.py", "models/metrics.py")
    identity = {"schema_version": 1, "source_sha256": hashes[0], "holdout_manifest_sha256": hashes[1],
                "cv_manifest_sha256": hashes[2], "methods": list(PHUONG_AN_BMI), "views": list(VIEWS),
                "versions": {"python": platform.python_version(), "numpy": np.__version__,
                             "pandas": pd.__version__, "sklearn": sklearn.__version__},
                "age_boundaries": list(MOC_TUOI), "pca_target": .9, "l2_grid": list(L2_GRID),
                "inner_folds": INNER_FOLDS, "inner_selection_cohort": COMMON,
                "selection": "max_mean_inner_pr_auc_common_ties_1e_12_first_candidate",
                "threshold": NGUONG_CO_DINH, "calibration": "none",
                "code_sha256": {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in code_files}}
    signature = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    folder = Path(thu_muc)
    identity_path = folder / "identity.json"
    if identity_path.exists():
        if json.loads(identity_path.read_text(encoding="utf-8")) != identity:
            raise ValueError("Kết quả BMI thuộc nguồn/mã/cấu hình khác; không ghi đè hoặc trộn.")
    else:
        if folder.exists() and any(folder.iterdir()):
            raise ValueError("Thư mục BMI có dữ liệu nhưng thiếu identity.")
        _atomic_text(identity_path, json.dumps(identity, ensure_ascii=False, indent=2) + "\n")
    def unchanged():
        if any(p.read_bytes() != b for p, b in zip(paths, before)):
            raise ValueError("Nguồn BMI thay đổi trong lúc chạy.")
        if any(hashlib.sha256((ROOT/p).read_bytes()).hexdigest() != sha for p, sha in identity["code_sha256"].items()):
            raise ValueError("Mã BMI thay đổi trong lúc chạy.")
    records = []
    for number, fold in enumerate(folds):
        checkpoint = folder / "folds" / (fold["fold_id"] + ".json")
        csv_path = checkpoint.with_suffix(".csv")
        if checkpoint.exists():
            report = json.loads(checkpoint.read_text(encoding="utf-8"))
            if report["run_signature"] != signature or report["predictions_sha256"] != hashlib.sha256(csv_path.read_bytes()).hexdigest():
                raise ValueError("Checkpoint BMI sai signature/hash.")
            _check(report, pd.read_csv(csv_path, converters={"score": float}), fold, X, y)
            if progress:
                progress(f"{fold['fold_id']}: dùng checkpoint BMI đã kiểm tra.")
        elif number < so_fold:
            unchanged()
            with threadpool_limits(limits=1):
                report, predictions = _one_fold(X, y, fold, progress)
            _check(report, predictions, fold, X, y)
            unchanged()
            _atomic_text(csv_path, predictions.to_csv(index=False, lineterminator="\n"))
            report.update(run_signature=signature, predictions_sha256=hashlib.sha256(csv_path.read_bytes()).hexdigest())
            _atomic_text(checkpoint, json.dumps(report, ensure_ascii=False, allow_nan=False) + "\n")
        else:
            continue
        records.extend(report["metrics"])
    unchanged()
    table = pd.DataFrame(records)
    counts = table.groupby(["config_id", "evaluation_cohort"]).size()
    complete = len(table) == 350 and len(counts) == 14 and counts.eq(25).all()
    state = {"schema_version": 1, "scope": "bmi_development_nested_cv_not_final_holdout", "run_signature": signature,
             "n_model_configurations": 8, "metric_groups_expected": 14, "records_expected": 350,
             "records_completed": len(table), "n_folds_completed": int(table.fold_id.nunique()),
             "counts_per_config_cohort": {f"{a}|{b}": int(n) for (a, b), n in counts.items()},
             "complete": bool(complete), "n_test_used": 0, "n_test_reserved": len(holdout["test_indices"]),
             "limitations": ["primary cohort observed BMI only, not full population",
                             "supplementary all-evaluation cohort only for three imputation methods",
                             "hyperparameters selected on inner observed-BMI cohort for all methods",
                             "no final test; fixed threshold 0.5; no calibration or best-method claim"]}
    _atomic_text(folder / "fold_metrics.csv", table.to_csv(index=False, lineterminator="\n"))
    _atomic_text(folder / "run.json", json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    return state


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--so-fold", type=int, default=1)
    args = parser.parse_args()
    state = chay_bmi(so_fold=args.so_fold, progress=lambda s: print(s, flush=True))
    print(f"BMI: {state['records_completed']}/{state['records_expected']} dòng metrics; đủ 25 fold: {state['complete']}")
    print("Bảng chính: cùng mẫu evaluation có BMI quan sát; bảng bổ sung: toàn evaluation cho ba cách điền.")
    print("Test cuối được sử dụng: 0")
    print("Kết quả:", KET_QUA)
