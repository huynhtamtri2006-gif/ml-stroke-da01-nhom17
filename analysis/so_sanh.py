"""Tổng hợp offline các checkpoint đã lưu; không huấn luyện hoặc chọn mô hình."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KET_QUA = ROOT / "results" / "comparison"
METRICS = {"pr_auc_trapezoid": "PR-AUC hình thang", "average_precision": "Average Precision",
           "precision": "Precision", "recall": "Recall", "f1": "F1"}
SCOPES = {"full_cv": "29 cấu hình · toàn evaluation",
          "bmi_common": "BMI · cùng mẫu có BMI quan sát",
          "bmi_all": "BMI · toàn evaluation (ba cách điền)"}
FILES = {f"{scope}_{kind}.csv" for scope in SCOPES for kind in ("summary", "folds")} | {
    f"{scope}_{metric}.png" for scope in SCOPES for metric in METRICS}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def doc_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def tong_hop(table, expected_ids, expected_folds):
    """Mỗi cấu hình đúng cùng 25 fold; mean và sample std, không trộn cohort."""
    import numpy as np
    import pandas as pd

    if len(expected_folds) != 25 or len(set(expected_folds)) != 25:
        raise ValueError("Cần đúng 25 fold khác nhau.")
    if table.duplicated(["config_id", "fold_id"]).any() or set(table.config_id) != set(expected_ids):
        raise ValueError("Trùng cấu hình/fold hoặc sai danh sách cấu hình.")
    if "evaluation_cohort" in table and table.evaluation_cohort.nunique() != 1:
        raise ValueError("Không được trộn cohort BMI khi tổng hợp.")
    if not table.n_test_used.eq(0).all() or not table.threshold.eq(.5).all():
        raise ValueError("Chỉ nhận CV không dùng test cuối, ngưỡng cố định 0.5.")
    values = table[list(METRICS)].to_numpy(dtype=float)
    if not np.isfinite(values).all() or ((values < 0) | (values > 1)).any():
        raise ValueError("Metrics phải hữu hạn trong [0,1].")
    counts = [c for c in table if c.startswith(("n_train", "n_evaluation", "train_positive", "evaluation_positive"))]
    counts += ["n_features_model"]
    if "pca_k90_train" in table:
        counts += ["pca_k90_train"]
    rows = []
    for config in expected_ids:
        block = table[table.config_id == config]
        if len(block) != 25 or set(block.fold_id) != set(expected_folds):
            raise ValueError("Thiếu hoặc sai mã fold; không bỏ fold âm thầm.")
        row = {"config_id": config, "n_folds": 25, "projection": str(block.projection.iloc[0]),
               "bmi_method": str(block.bmi_method.iloc[0]) if "bmi_method" in block else "median",
               "metrics": {m: {"mean": float(block[m].mean()), "std": float(block[m].std(ddof=1))} for m in METRICS},
               "ranges": {c: {"min": int(block[c].min()), "max": int(block[c].max())} for c in counts}}
        if "pca_variance_retained90_train" in block:
            row["pca_variance90"] = {"min": float(block.pca_variance_retained90_train.min()),
                                     "max": float(block.pca_variance_retained90_train.max())}
        if "elapsed_seconds_tuning_and_final_model" in block:
            times = block.elapsed_seconds_tuning_and_final_model
            if not np.isfinite(times).all() or (times < 0).any():
                raise ValueError("Thời gian không hợp lệ.")
            row["model_seconds"] = {"mean": float(times.mean()), "std": float(times.std(ddof=1))}
        rows.append(row)
    flat = []
    for row in rows:
        item = {k: row[k] for k in ("config_id", "projection", "bmi_method", "n_folds")}
        for group in ("metrics", "ranges"):
            for key, values in row[group].items():
                item.update({f"{key}_{stat}": value for stat, value in values.items()})
        for key in ("model_seconds", "pca_variance90"):
            item.update({f"{key}_{stat}": value for stat, value in row.get(key, {}).items()})
        flat.append(item)
    return rows, pd.DataFrame(flat)


def tao_so_sanh(full_folder=ROOT/"results/experiments/full_cv", bmi_folder=ROOT/"results/bmi_cv",
                output=KET_QUA, csv=None, split=None, cv_file=None):
    """Kiểm tra lại score/checkpoint trước tổng hợp; chỉ ghi vào thư mục comparison."""
    import pandas as pd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from data.nap import DUONG_DAN_CSV, nap_du_lieu
    from data.chia_du_lieu import FILE_CHIA
    from experiments.chia_fold import FILE_CV, kiem_tra_cv
    from experiments.chay_day_du import _check_checkpoint, danh_sach_cau_hinh, _atomic_text
    from experiments.khao_sat_bmi import _check, PHUONG_AN_BMI, VIEWS

    paths = [Path(csv or DUONG_DAN_CSV), Path(split or FILE_CHIA), Path(cv_file or FILE_CV)]
    hashes = dict(zip(("source_sha256", "holdout_manifest_sha256", "cv_manifest_sha256"), map(sha, paths)))
    X, y = nap_du_lieu(paths[0])
    folds = kiem_tra_cv(doc_json(paths[2]), doc_json(paths[1]), y.to_numpy(), hashes["source_sha256"], hashes["holdout_manifest_sha256"])
    configs = danh_sach_cau_hinh(21)
    tables, provenance = {}, {}
    for name, folder, expected in (("full", Path(full_folder), 725), ("bmi", Path(bmi_folder), 350)):
        identity, run = doc_json(folder/"identity.json"), doc_json(folder/"run.json")
        signature = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
        if (run["complete"] is not True or run["n_test_used"] != 0 or run["records_completed"] != expected
                or run["run_signature"] != signature or any(identity[k] != v for k, v in hashes.items())):
            raise ValueError("Kết quả chưa đủ hoặc khác nguồn/bộ chia.")
        records = []
        for fold in folds:
            checkpoint = folder/"folds"/(fold["fold_id"]+".json")
            report = doc_json(checkpoint)
            if report["run_signature"] != signature or report["predictions_sha256"] != sha(checkpoint.with_suffix(".csv")):
                raise ValueError("Checkpoint bị thay đổi.")
            predictions = pd.read_csv(checkpoint.with_suffix(".csv"), converters={"score": float})
            if name == "full":
                _check_checkpoint(report, predictions, fold, configs, y)
            else:
                _check(report, predictions, fold, X, y)
            records.extend(report["metrics"])
        table = pd.read_csv(folder/"fold_metrics.csv")
        # Báo cáo tổng không được lệch checkpoint (kể cả counts/timing/tham số).
        pd.testing.assert_frame_equal(table, pd.DataFrame(records)[table.columns], check_dtype=False,
                                      check_exact=False, rtol=1e-13, atol=1e-14)
        tables[name] = table
        provenance[name] = {"run_signature": signature, "records": expected,
                            "fold_metrics_sha256": sha(folder/"fold_metrics.csv"),
                            "identity_sha256": sha(folder/"identity.json"), "run_sha256": sha(folder/"run.json")}
    full = tables["full"]
    bmi = tables["bmi"]
    ids = [c["config_id"] for c in configs]
    bmi_ids = [f"bmi_{method}_{view}" for method in PHUONG_AN_BMI for view in VIEWS]
    blocks = {"full_cv": (full, ids),
              "bmi_common": (bmi[bmi.evaluation_cohort == "observed_bmi_common"], bmi_ids),
              "bmi_all": (bmi[bmi.evaluation_cohort == "all_evaluation"], [c for c in bmi_ids if "drop_rows" not in c])}
    # Toàn bộ kiểm tra hoàn tất trước khi ghi hiện vật.
    summaries = {key: tong_hop(table, names, [f["fold_id"] for f in folds]) for key, (table, names) in blocks.items()}
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    payload = {"schema_version": 1, **hashes, "n_test_used": 0, "n_test_reserved": len(doc_json(paths[1])["test_indices"]),
               "threshold": .5, "std_ddof": 1, "protocol": "5-fold phân tầng × 5 lần lặp; 3-fold inner tuning chỉ trong train",
               "provenance": provenance, "scopes": {}, "artifact_sha256": {}}
    for key, (table, _) in blocks.items():
        rows, summary = summaries[key]
        _atomic_text(output/f"{key}_folds.csv", table.to_csv(index=False, lineterminator="\n"))
        _atomic_text(output/f"{key}_summary.csv", summary.to_csv(index=False, lineterminator="\n"))
        payload["scopes"][key] = {"title": SCOPES[key], "rows": rows, "n_records": len(table), "n_folds": 25,
                                 "summary_csv": f"{key}_summary.csv", "folds_csv": f"{key}_folds.csv", "images": {}}
        for metric, title in METRICS.items():
            fig, ax = plt.subplots(figsize=(11, max(4, len(rows)*.32+1.8)), layout="constrained")
            positions = list(range(len(rows)))
            ax.errorbar([r["metrics"][metric]["mean"] for r in rows], positions,
                        xerr=[r["metrics"][metric]["std"] for r in rows], fmt="o", capsize=3, color="#174d81")
            ax.set_yticks(positions, [r["config_id"] for r in rows], fontsize=8)
            ax.invert_yaxis()
            ax.set(xlabel=f"{title} · mean ± sample std (ddof=1), 25 fold", title=SCOPES[key])
            # Không cắt thanh sai số về [0,1]; std mô tả biến động, không phải CI.
            ax.grid(axis="x", alpha=.25)
            filename = f"{key}_{metric}.png"
            fig.savefig(output/filename, dpi=145, bbox_inches="tight")
            plt.close(fig)
            payload["scopes"][key]["images"][metric] = filename
    payload["artifact_sha256"] = {name: sha(output/name) for name in sorted(FILES)}
    _atomic_text(output/"so_sanh.json", json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)+"\n")
    return payload


if __name__ == "__main__":
    result = tao_so_sanh()
    print("Đã kiểm tra checkpoint và tổng hợp: 29 / 8 / 6 cấu hình, mỗi cấu hình 25 fold.")
    print("Mean ± sample std (ddof=1); 725 + 350 dòng nguồn. Test cuối được sử dụng: 0.")
    print("Kết quả:", KET_QUA)
