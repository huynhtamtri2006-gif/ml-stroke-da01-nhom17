"""DA01-026 local: paired CV, train-only PAVA and empirical cost thresholds.

Fixed design, not a continuation of DA01-020 model selection. No active app
bundle is written. Each checkpoint contains predictions, roles and checksums.
"""

import argparse
import hashlib
import io
import json
import platform
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import train_test_split
from threadpoolctl import threadpool_limits

from data.chia_du_lieu import FILE_CHIA
from data.nap import DUONG_DAN_CSV, nap_du_lieu
from data.tien_xu_ly import BoTienXuLy
from experiments.chia_fold import FILE_CV, ROOT, kiem_tra_cv
from models.calibration import PAVACalibrator, brier_score, reliability_table
from models.giam_chieu import PCANumpy, LDANumpy
from models.logistic import LogisticNumpy
from models.metrics import danh_gia_nhi_phan

OUTPUT = ROOT / "results" / "calibration_study"
RATIOS = tuple(range(5, 101))
DEFAULT_KS = tuple(range(2, 22))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def atomic(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def csv_bytes(rows):
    frame = pd.DataFrame(rows)
    return frame.reindex(columns=sorted(frame.columns)).to_csv(index=False, lineterminator="\n").encode("utf-8")


def split_roles(fold, y):
    """60/20/20 of outer train; global row positions, same for every k."""
    train = fold["train_indices"]
    if len(set(train)) != len(train) or set(train) & set(fold["evaluation_indices"]):
        raise ValueError("Outer train/evaluation overlap or duplicate.")
    seed = fold["seed"] + 1000 * fold["fold"]
    fit, rest = train_test_split(train, test_size=.4, random_state=seed,
                                 stratify=y.iloc[train])
    calibration, threshold = train_test_split(rest, test_size=.5,
                                             random_state=seed+1, stratify=y.iloc[rest])
    roles = {"model_fit": list(map(int, fit)), "calibration": list(map(int, calibration)),
             "threshold_validation": list(map(int, threshold)),
             "evaluation": fold["evaluation_indices"].copy()}
    for indices in roles.values():
        if set(y.iloc[indices].tolist()) != {0, 1}:
            raise ValueError("Each role needs both classes.")
    return roles


def threshold_scan(y, scores):
    """All distinct >= decisions, including all-negative even if max score=1.

    Final sentinel nextafter(max_score,+inf) can exceed 1 by one ULP. This is
    an explicit no-alert policy, not a probability or a rounded web threshold.
    """
    brier_score(y, scores)  # validate labels/probabilities
    y, scores = np.asarray(y, dtype=int), np.asarray(scores, dtype=float)
    order = np.argsort(scores, kind="stable")
    s, labels = scores[order], y[order]
    values, starts = np.unique(s, return_index=True)
    cumulative = np.r_[0, np.cumsum(labels)]
    thresholds = np.r_[values, np.nextafter(s[-1], np.inf)]
    removed = np.r_[starts, len(s)]
    fn = cumulative[removed]
    tp = labels.sum() - fn
    fp = len(s) - removed - tp
    tn = len(s) - labels.sum() - fp
    return thresholds, tp, fp, tn, fn


def select_thresholds(y, scores, ratios=RATIOS):
    """Minimize (FP + r*FN)/n on threshold-validation only; ties: fewer alerts."""
    thresholds, tp, fp, tn, fn = threshold_scan(y, scores)
    result = []
    for ratio in ratios:
        if type(ratio) is not int or not 5 <= ratio <= 100:
            raise ValueError("Cost ratios must be integers 5..100.")
        cost = fp + ratio*fn
        i = int(np.flatnonzero(cost == cost.min())[-1])
        result.append({"cost_ratio_fn_fp": ratio, "selected_threshold": float(thresholds[i]),
                       "validation_cost": float(cost[i]/len(y)),
                       "validation_fp": int(fp[i]), "validation_fn": int(fn[i]),
                       "no_alert_policy": bool(i == len(thresholds)-1)})
    return result


def score_costs(y, scores, selections):
    """Evaluate locked decisions; labels here never go back to selection."""
    thresholds, tp, fp, tn, fn = threshold_scan(y, scores)
    values = []
    for selected in selections:
        t = selected["selected_threshold"]
        # searchsorted reproduces score >= t, including unseen threshold values.
        i = min(int(np.searchsorted(thresholds, t, side="left")), len(thresholds)-1)
        a, b, c, d = (int(v[i]) for v in (tp, fp, tn, fn))
        values.append({**selected, "tp": a, "fp": b, "tn": c, "fn": d,
                       "precision": a/(a+b) if a+b else 0.,
                       "recall": a/(a+d) if a+d else 0.,
                       "f1": 2*a/(2*a+b+d) if 2*a+b+d else 0.,
                       "evaluation_cost": (b+selected["cost_ratio_fn_fp"]*d)/len(y)})
    return values


def fit_scores(X, y, roles, ks):
    """Fit only model_fit and calibration; return scores without evaluation y."""
    bo = BoTienXuLy().fit(X.iloc[roles["model_fit"]])
    arrays = {role: bo.transform(X.iloc[indices]).to_numpy() for role, indices in roles.items()}
    train = arrays["model_fit"]
    if any(type(k) is not int or not 2 <= k <= train.shape[1] for k in ks) or len(set(ks)) != len(ks) or not ks:
        raise ValueError("Unique PCA k must be in 2..d.")
    pca = PCANumpy(None).fit(train)
    lda = LDANumpy(ridge=1e-6).fit(train, y.iloc[roles["model_fit"]].to_numpy())
    configs = [("full", train.shape[1], arrays)]
    pc = {role: pca.transform(a) for role, a in arrays.items()}
    configs += [(f"pca_k{k:02d}", k, {role: a[:, :k] for role, a in pc.items()}) for k in ks]
    configs += [("lda_1d", 1, {role: lda.transform(a) for role, a in arrays.items()})]
    for config_id, k, views in configs:
        tick = perf_counter()
        model = LogisticNumpy(l2=.1, class_weight="balanced", tol=1e-7, max_iter=20000)
        model.fit(views["model_fit"], y.iloc[roles["model_fit"]].to_numpy())
        if not model.converged_:
            raise RuntimeError(f"{config_id}: Logistic has not converged; no checkpoint written.")
        raw = {role: model.predict_proba(views[role])[:, 1]
               for role in ("calibration", "threshold_validation", "evaluation")}
        pava = PAVACalibrator().fit(raw["calibration"], y.iloc[roles["calibration"]].to_numpy())
        predictions = {"none": raw, "pava": {role: pava.predict(p) for role, p in raw.items()}}
        yield {"config_id": config_id, "k": k, "bmi_median_model_fit": float(bo.bmi_.trung_vi_),
               "n_iter": int(model.n_iter_), "elapsed_fit_and_score_seconds": perf_counter()-tick,
               "pava": pava.to_dict()}, predictions


def one_fold(X, y, fold, ks):
    roles = split_roles(fold, y)
    metrics, thresholds, bins, predictions, models = [], [], [], [], []
    counts = {f"n_{role}": len(indices) for role, indices in roles.items()}
    counts.update({f"{role}_positive": int(y.iloc[indices].sum()) for role, indices in roles.items()})
    base = {key: fold[key] for key in ("fold_id", "repeat", "fold", "seed")}
    base.update(counts, n_test_used=0)
    for fitted, scores_by_method in fit_scores(X, y, roles, ks):
        models.append(fitted)
        for method, scores in scores_by_method.items():
            identity = {**base, "config_id": fitted["config_id"], "k": fitted["k"], "calibration": method}
            yy, pp = y.iloc[roles["evaluation"]].to_numpy(), scores["evaluation"]
            metrics.append({**identity, "brier": brier_score(yy, pp),
                            **danh_gia_nhi_phan(yy, pp, .5)})
            selections = select_thresholds(y.iloc[roles["threshold_validation"]], scores["threshold_validation"])
            thresholds.extend({**identity, **r} for r in score_costs(yy, pp, selections))
            bins.extend({**identity, **r} for r in reliability_table(yy, pp, 10))
            for role in ("threshold_validation", "evaluation"):
                predictions.extend({"config_id": fitted["config_id"], "calibration": method,
                                    "role": role, "csv_row_position": int(i), "y_true": int(label), "score": float(p)}
                                   for i, label, p in zip(roles[role], y.iloc[roles[role]], scores[role]))
    return {"fold": base, "roles": roles, "models": models,
            "metrics": metrics, "thresholds": thresholds, "reliability": bins}, predictions


def validate_checkpoint(report, predictions, fold, y, ks):
    roles = split_roles(fold, y)
    configs = ["full"] + [f"pca_k{k:02d}" for k in ks] + ["lda_1d"]
    if report["roles"] != roles or [m["config_id"] for m in report["models"]] != configs:
        raise ValueError("Checkpoint roles/configuration mismatch.")
    expected_base = {key: fold[key] for key in ("fold_id", "repeat", "fold", "seed")}
    expected_base.update({f"n_{role}": len(indices) for role, indices in roles.items()})
    expected_base.update({f"{role}_positive": int(y.iloc[indices].sum()) for role, indices in roles.items()})
    expected_base["n_test_used"] = 0
    if report["fold"] != expected_base:
        raise ValueError("Checkpoint fold metadata mismatch.")
    expected = {(config, method) for config in configs for method in ("none", "pava")}
    if len(report["metrics"]) != len(expected) or {(r["config_id"], r["calibration"]) for r in report["metrics"]} != expected:
        raise ValueError("Missing or duplicate metric rows.")
    if len(predictions) != len(expected)*sum(len(roles[r]) for r in ("threshold_validation", "evaluation")):
        raise ValueError("Missing/extra predictions.")
    if len(report["thresholds"]) != len(expected)*len(RATIOS) or len(report["reliability"]) != len(expected)*10:
        raise ValueError("Missing/extra threshold or bin rows.")
    for config, method in sorted(expected):
        p = predictions[(predictions.config_id == config) & (predictions.calibration == method)]
        blocks = {}
        for role in ("threshold_validation", "evaluation"):
            block = p[p.role == role]
            if block.csv_row_position.tolist() != roles[role] or block.y_true.tolist() != y.iloc[roles[role]].tolist():
                raise ValueError("Checkpoint labels/indices mismatch.")
            brier_score(block.y_true, block.score)
            blocks[role] = block
        ev, va = blocks["evaluation"], blocks["threshold_validation"]
        row = next(r for r in report["metrics"] if r["config_id"] == config and r["calibration"] == method)
        k = 21 if config == "full" else 1 if config == "lda_1d" else int(config[-2:])
        for rows in (report["metrics"], report["thresholds"], report["reliability"]):
            for saved_row in (r for r in rows if r["config_id"] == config and r["calibration"] == method):
                if any(saved_row.get(key) != value for key, value in {**expected_base, "k": k}.items()):
                    raise ValueError("Checkpoint row metadata mismatch.")
        calculated = {"brier": brier_score(ev.y_true, ev.score), **danh_gia_nhi_phan(ev.y_true, ev.score, .5)}
        for key, value in calculated.items():
            if not np.isclose(row[key], value, atol=1e-12, rtol=1e-12):
                raise ValueError("Checkpoint metrics differ from predictions.")
        selected = select_thresholds(va.y_true, va.score)
        actual = score_costs(ev.y_true, ev.score, selected)
        saved = [r for r in report["thresholds"] if r["config_id"] == config and r["calibration"] == method]
        if len(saved) != len(actual):
            raise ValueError("Missing/duplicate thresholds for a configuration.")
        for a, b in zip(actual, saved):
            if any(a[key] != b[key] for key in a):
                raise ValueError("Checkpoint threshold policy differs from validation selection.")
        saved_bins = [r for r in report["reliability"] if r["config_id"] == config and r["calibration"] == method]
        if len(saved_bins) != 10:
            raise ValueError("Missing/duplicate reliability bins.")
        for a, b in zip(reliability_table(ev.y_true, ev.score), saved_bins):
            for key, value in a.items():
                if value is None:
                    if b[key] is not None:
                        raise ValueError("Empty reliability bin must be null.")
                elif isinstance(value, float):
                    if not np.isclose(value, b[key], atol=1e-12, rtol=1e-12):
                        raise ValueError("Reliability differs from saved scores.")
                elif value != b[key]:
                    raise ValueError("Reliability bin mismatch.")
        if method == "pava":
            pava = PAVACalibrator.from_dict(next(m["pava"] for m in report["models"] if m["config_id"] == config))
            if pava.n_fit_ != len(roles["calibration"]):
                raise ValueError("PAVA fit count mismatch.")
            for role, calibrated in blocks.items():
                raw = predictions[(predictions.config_id == config) & (predictions.calibration == "none") & (predictions.role == role)]
                if not np.array_equal(pava.predict(raw.score.to_numpy()), calibrated.score.to_numpy()):
                    raise ValueError("Saved PAVA does not reproduce calibrated scores.")


def run(csv=DUONG_DAN_CSV, split=FILE_CHIA, cv=FILE_CV, output=OUTPUT, n_folds=1, ks=DEFAULT_KS):
    if type(n_folds) is not int or not 1 <= n_folds <= 25:
        raise ValueError("n_folds must be 1..25.")
    ks = tuple(ks)
    if not ks or any(type(k) is not int or not 2 <= k <= 21 for k in ks) or len(set(ks)) != len(ks):
        raise ValueError("PCA k must be unique integers 2..21.")
    paths = list(map(Path, (csv, split, cv)))
    source = [p.read_bytes() for p in paths]
    X, y = nap_du_lieu(paths[0])
    folds = kiem_tra_cv(json.loads(source[2]), json.loads(source[1]), y.to_numpy(), sha(source[0]), sha(source[1]))
    files = ["experiments/hieu_chuan_chi_phi.py", "experiments/ve_hieu_chuan.py", "models/calibration.py", "models/logistic.py",
             "models/giam_chieu.py", "models/metrics.py", "data/tien_xu_ly.py", "data/nap.py",
             "data/thu_tien_xu_ly.py", "experiments/chia_fold.py", "experiments/cau_hinh.py", "data/chia_du_lieu.py"]
    identity = {"schema_version": 1, "purpose": "local_calibration_cost_study", "ks": list(ks),
                "input_hashes": list(map(sha, source)), "code_hashes": {f: sha((ROOT/f).read_bytes()) for f in files},
                "versions": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__, "sklearn": sklearn.__version__},
                "design": {"model_fit_fraction": .6, "calibration_fraction": .2, "threshold_fraction": .2,
                           "l2": .1, "class_weight": "balanced", "pava_weight": "unit", "tol": 1e-7,
                           "max_iter": 20000, "lda_ridge": 1e-6, "ratios": list(RATIOS),
                           "cost": "(FP + ratio*FN)/n", "tie_break": "highest_threshold_fewest_alerts",
                           "n_test_used": 0, "k_selection": "descriptive_only_not_deployment_selection"}}
    def check_sources():
        if any(p.read_bytes() != b for p, b in zip(paths, source)) or any(sha((ROOT/f).read_bytes()) != h for f, h in identity["code_hashes"].items()):
            raise ValueError("Input or algorithm source changed during run.")
    check_sources()
    folder = Path(output)
    identity_path = folder/"identity.json"
    if identity_path.exists():
        if json.loads(identity_path.read_bytes()) != identity:
            raise ValueError("Existing study identity differs; use a new output folder, do not overwrite.")
    else:
        if folder.exists() and any(p.is_file() for p in folder.rglob("*")):
            raise ValueError("Output folder is not empty and has no identity.")
        atomic(identity_path, json_bytes(identity))
    reports = []
    with threadpool_limits(limits=1):
        for fold in folds[:n_folds]:
            check_sources()
            checkpoint = folder/"folds"/(fold["fold_id"]+".json")
            if checkpoint.exists():
                report = json.loads(checkpoint.read_bytes())
                blob = (folder/"folds"/(fold["fold_id"]+".csv")).read_bytes()
                if report.get("identity_sha256") != sha(json_bytes(identity)) or report.get("predictions_sha256") != sha(blob):
                    raise ValueError("Checkpoint hash mismatch.")
                predictions = pd.read_csv(io.BytesIO(blob), converters={"score": float})
                validate_checkpoint(report, predictions, fold, y, ks)
                print(f"{fold['fold_id']}: checkpoint verified", flush=True)
            else:
                report, rows = one_fold(X, y, fold, ks)
                blob = csv_bytes(rows)
                validate_checkpoint(report, pd.read_csv(io.BytesIO(blob), converters={"score": float}), fold, y, ks)
                check_sources()
                report.update(identity_sha256=sha(json_bytes(identity)), predictions_sha256=sha(blob))
                atomic(folder/"folds"/(fold["fold_id"]+".csv"), blob)
                atomic(checkpoint, json_bytes(report))
                print(f"{fold['fold_id']}: {len(report['metrics'])} metric rows; test used=0", flush=True)
            reports.append(report)
    # Include already completed later folds when requesting a smaller pilot again.
    saved_count = len(list((folder/"folds").glob("*.json")))
    if saved_count > n_folds:
        raise ValueError("More completed folds exist; rerun with --so-fold 25 to rebuild all aggregates.")
    for key, filename in (("metrics", "calibration.csv"), ("thresholds", "thresholds.csv"), ("reliability", "reliability.csv")):
        atomic(folder/filename, csv_bytes([r for report in reports for r in report[key]]))
    metrics = pd.DataFrame([r for report in reports for r in report["metrics"]])
    metrics = metrics.reindex(columns=sorted(metrics.columns))
    summary = metrics.groupby(["config_id", "k", "calibration"])[["brier", "pr_auc_trapezoid", "average_precision", "precision", "recall", "f1"]].agg(["mean", "std", "count"])
    summary.columns = ["_".join(c) for c in summary.columns]
    atomic(folder/"summary.csv", summary.reset_index().to_csv(index=False, lineterminator="\n").encode("utf-8"))
    # Pooled repeated-CV reliability is descriptive; repeated rows are not independent patients.
    from experiments.ve_hieu_chuan import plot_results
    plot_results(folder, reports, ks)
    atomic(folder/"status.json", json_bytes({"completed_folds": len(reports), "required_folds": 25,
                                           "complete": len(reports) == 25, "n_test_used": 0,
                                           "identity_sha256": sha(json_bytes(identity))}))
    if len(reports) == 25 and folder.resolve() == OUTPUT.resolve():
        atomic(ROOT/"results"/"calibration.csv", (folder/"calibration.csv").read_bytes())
    print(f"Saved {len(reports)}/25 folds at {folder}. No active application bundle changed.", flush=True)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--so-fold", type=int, default=1)
    parser.add_argument("--ks", type=int, nargs="+", default=list(DEFAULT_KS))
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    run(n_folds=args.so_fold, ks=args.ks, output=args.output)
