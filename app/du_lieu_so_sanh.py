"""Đọc báo cáo tổng hợp đã sinh offline; kiểm tra nguồn và phạm vi trước hiển thị."""

import math
from pathlib import Path

from analysis.so_sanh import FILES, METRICS, SCOPES, ROOT, doc_json, sha


def doc_so_sanh(folder, csv, split, cv_file):
    report = doc_json(Path(folder)/"so_sanh.json")
    def finite(value):
        if isinstance(value, dict):
            return all(finite(v) for v in value.values())
        if isinstance(value, list):
            return all(finite(v) for v in value)
        return not isinstance(value, float) or math.isfinite(value)
    if not finite(report):
        raise ValueError("Báo cáo chứa số không hữu hạn.")
    if (report["schema_version"] != 1 or report["n_test_used"] != 0 or report["std_ddof"] != 1
            or report["threshold"] != .5 or report["n_test_reserved"] != 1022):
        raise ValueError("Sai giao thức báo cáo.")
    for key, path in zip(("source_sha256", "holdout_manifest_sha256", "cv_manifest_sha256"), (csv, split, cv_file)):
        if report[key] != sha(path):
            raise ValueError("Nguồn hoặc bản chia đã thay đổi.")
    for key, source in (("full", ROOT/"results/experiments/full_cv"), ("bmi", ROOT/"results/bmi_cv")):
        provenance = report["provenance"][key]
        for name, field in (("identity.json", "identity_sha256"), ("run.json", "run_sha256"), ("fold_metrics.csv", "fold_metrics_sha256")):
            if sha(source/name) != provenance[field]:
                raise ValueError("Kết quả nguồn đã đổi; cần tổng hợp lại.")
    if set(report["scopes"]) != set(SCOPES) or set(report["artifact_sha256"]) != FILES:
        raise ValueError("Thiếu phạm vi hoặc hiện vật.")
    expected_full = ["always_negative", "logistic_numpy_unweighted", "logistic_sklearn_balanced", "random_forest_balanced", "weighted_lr_full"]
    expected_full += [f"pca_k{k:02d}" for k in range(2, 22)] + ["pca_var80", "pca_var90", "pca_var95", "lda_1d"]
    bmi_ids = [f"bmi_{method}_{view}" for method in ("drop_rows", "median", "age_group", "median_indicator") for view in ("full", "pca90")]
    for key, ids in (("full_cv", expected_full), ("bmi_common", bmi_ids), ("bmi_all", [c for c in bmi_ids if "drop_rows" not in c])):
        scope = report["scopes"][key]
        if (scope["n_folds"] != 25 or scope["n_records"] != len(ids)*25
                or [r["config_id"] for r in scope["rows"]] != ids
                or scope["summary_csv"] != f"{key}_summary.csv" or scope["folds_csv"] != f"{key}_folds.csv"
                or scope["images"] != {m: f"{key}_{m}.png" for m in METRICS}):
            raise ValueError("Sai nhóm cấu hình/cohort hoặc số fold.")
        for row in scope["rows"]:
            if row["n_folds"] != 25 or set(row["metrics"]) != set(METRICS):
                raise ValueError("Thiếu độ đo/fold.")
            for value in row["metrics"].values():
                if any(type(value[k]) not in (int, float) or not math.isfinite(value[k]) for k in ("mean", "std")):
                    raise ValueError("Độ đo không hữu hạn.")
                if not 0 <= value["mean"] <= 1 or not 0 <= value["std"] <= 1:
                    raise ValueError("Độ đo ngoài miền.")
            for value in row["ranges"].values():
                if any(type(value[k]) is not int for k in ("min", "max")) or not 0 <= value["min"] <= value["max"]:
                    raise ValueError("Counts không hợp lệ.")
    return report
