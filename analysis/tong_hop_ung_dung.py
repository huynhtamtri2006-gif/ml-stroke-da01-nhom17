"""DA01-027: compact web report from existing results; never fit models."""

import hashlib
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/"results/app/research"
SOURCES = {"comparison": ROOT/"results/comparison/so_sanh.json",
           "calibration_identity": ROOT/"results/calibration_study/identity.json",
           "calibration_status": ROOT/"results/calibration_study/status.json",
           "calibration_metrics": ROOT/"results/calibration_study/calibration.csv",
           "calibration_summary": ROOT/"results/calibration_study/summary.csv",
           "costs": ROOT/"results/calibration_study/thresholds.csv"}
IMAGES = ("reliability.png", "brier_pr_auc_by_k.png")
FILES = {*IMAGES, "calibration_summary.csv", "cost_summary.csv", "report.json", "manifest.json"}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def build(output=OUTPUT):
    # Validate original CV/BMI summary before deriving a web-only view.
    from app.du_lieu_so_sanh import doc_so_sanh
    from data.nap import DUONG_DAN_CSV
    from data.chia_du_lieu import FILE_CHIA
    from experiments.chia_fold import FILE_CV
    comparison = doc_so_sanh(ROOT/"results/comparison", DUONG_DAN_CSV, FILE_CHIA, FILE_CV)
    snapshots = {k: p.read_bytes() for k, p in SOURCES.items()}
    status = json.loads(snapshots["calibration_status"])
    identity = json.loads(snapshots["calibration_identity"])
    if status["complete"] is not True or status["completed_folds"] != 25 or status["n_test_used"] != 0:
        raise ValueError("Calibration study must have all 25 folds.")
    if status["identity_sha256"] != digest(snapshots["calibration_identity"]):
        raise ValueError("Calibration identity mismatch.")
    if identity["input_hashes"] != [comparison[k] for k in ("source_sha256", "holdout_manifest_sha256", "cv_manifest_sha256")]:
        raise ValueError("Studies have different data/splits.")
    metrics = pd.read_csv(SOURCES["calibration_metrics"])
    costs = pd.read_csv(SOURCES["costs"])
    summary = pd.read_csv(SOURCES["calibration_summary"])
    if len(metrics) != 1100 or len(summary) != 44 or len(costs) != 105600:
        raise ValueError("Incomplete calibration tables.")
    group = costs.groupby(["config_id", "k", "calibration", "cost_ratio_fn_fp"])
    if not (group.size() == 25).all():
        raise ValueError("Each cost scenario needs 25 folds.")
    aggregated = group[["selected_threshold", "evaluation_cost", "recall", "precision", "f1"]].agg(["mean", "std"])
    aggregated.columns = ["_".join(c) for c in aggregated.columns]
    aggregated = aggregated.reset_index()
    full = comparison["scopes"]["full_cv"]
    curves = [{"k": int(r["config_id"][-2:]), "metrics": r["metrics"]}
              for r in full["rows"] if r["config_id"].startswith("pca_k")]
    report = {"schema_version": 1, "n_test_used": 0, "n_folds": 25,
              "source_sha256": comparison["source_sha256"], "design": identity["design"],
              "holdout_manifest_sha256": comparison["holdout_manifest_sha256"],
              "provenance": {k: digest(raw) for k, raw in snapshots.items()},
              "cv_curves": curves, "calibration": summary.to_dict(orient="records"),
              "costs": aggregated.to_dict(orient="records")}
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    artifacts = {}
    for name in IMAGES:
        raw = (ROOT/"results/calibration_study"/name).read_bytes()
        (output/name).write_bytes(raw)
        artifacts[name] = digest(raw)
    for name, table in (("calibration_summary.csv", summary), ("cost_summary.csv", aggregated)):
        raw = table.to_csv(index=False, lineterminator="\n").encode("utf-8")
        (output/name).write_bytes(raw)
        artifacts[name] = digest(raw)
    report["artifact_sha256"] = artifacts
    if any(path.read_bytes() != snapshots[k] for k, path in SOURCES.items()):
        raise ValueError("Study sources changed during export.")
    raw = (json.dumps(report, ensure_ascii=False, allow_nan=False)+"\n").encode("utf-8")
    (output/"report.json").write_bytes(raw)
    (output/"manifest.json").write_text(json.dumps({"schema_version": 1, "report_sha256": digest(raw)}), encoding="utf-8")
    print("Web research report: 25 folds; CV/calibration/cost scopes kept separate; no fit.")
    return report


if __name__ == "__main__":
    build()
