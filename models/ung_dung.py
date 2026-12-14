"""DA01-027: prepare/load a trusted local demo model collection offline."""

import io
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.model_selection import train_test_split
from threadpoolctl import threadpool_limits

from data.nap import DUONG_DAN_CSV, nap_du_lieu
from data.chia_du_lieu import FILE_CHIA, SEED
from data.tien_xu_ly import BoTienXuLy
from data.thu_tien_xu_ly import kiem_tra_ban_chia
from models.giam_chieu import PCANumpy, LDANumpy
from models.logistic import LogisticNumpy
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from models.baselines import fit_baseline, diem_lop_1
from models.metrics import danh_gia_nhi_phan
from models.luu_mo_hinh import _versions, _hash, _json_bytes

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT/"app/models/comparison_demo"
REPORT = ROOT/"results/app/model_demo.json"
IDS = ("always_negative", "logistic_numpy", "logistic_sklearn", "pca09_numpy", "lda_numpy")
NAMES = ("Baseline luôn âm", "Logistic NumPy balanced", "Logistic scikit-learn balanced",
         "PCA 9 chiều + Logistic NumPy", "LDA 1 chiều + Logistic NumPy")


def predict(collection, X, ids):
    if len(ids) != len(set(ids)) or not ids or any(i not in IDS for i in ids):
        raise ValueError("Unknown or duplicate model selection.")
    Z = collection["preprocessor"].transform(X).to_numpy()
    result = {}
    for model_id in ids:
        entry = collection["models"][model_id]
        view = Z if entry["projection"] is None else entry["projection"].transform(Z)
        p = diem_lop_1(entry["model"], view)
        result[model_id] = p
    return result


def prepare(csv=DUONG_DAN_CSV, split=FILE_CHIA, folder=FOLDER, report=REPORT):
    source, split_raw = Path(csv).read_bytes(), Path(split).read_bytes()
    holdout = json.loads(split_raw)
    X, y = nap_du_lieu(csv)
    kiem_tra_ban_chia(holdout, len(y), _hash(source))
    train, val = train_test_split(holdout["development_indices"], test_size=.2,
                                  random_state=SEED, stratify=y.iloc[holdout["development_indices"]])
    bo = BoTienXuLy().fit(X.iloc[train])
    tr = bo.transform(X.iloc[train]).to_numpy()
    yy = y.iloc[train].to_numpy()
    models, rows = {}, []
    with threadpool_limits(limits=1):
        pca = PCANumpy(9).fit(tr)
        lda = LDANumpy(ridge=1e-6).fit(tr, yy)
        for model_id, title in zip(IDS, NAMES):
            projection = pca if model_id == "pca09_numpy" else lda if model_id == "lda_numpy" else None
            baseline_id = "always_negative" if model_id == "always_negative" else "logistic_sklearn_balanced" if model_id == "logistic_sklearn" else "logistic_numpy_balanced"
            view = tr if projection is None else projection.transform(tr)
            model, config = fit_baseline(baseline_id, view, yy, {} if baseline_id == "always_negative" else {"l2": .1}, SEED)
            models[model_id] = {"model": model, "projection": projection}
            rows.append({"model_id": model_id, "title": title, "n_features": view.shape[1], "config": config})
        collection = {"preprocessor": bo, "models": models}
        scores = predict(collection, X.iloc[val], IDS)
    for row in rows:
        row["validation_metrics"] = danh_gia_nhi_phan(y.iloc[val], scores[row["model_id"]], .5)
    meta = {"schema_version": 1, "scope": "single_development_split_demo_not_cv_or_final_test",
            "source_sha256": _hash(source), "holdout_manifest_sha256": _hash(split_raw),
            "train_indices": list(map(int, train)), "validation_indices": list(map(int, val)),
            "n_train": len(train), "n_validation": len(val), "n_test_used": 0,
            "n_test_reserved": len(holdout["test_indices"]), "seed": SEED,
            "threshold": .5, "calibration": "none", "versions": _versions(), "models": rows}
    if Path(csv).read_bytes() != source or Path(split).read_bytes() != split_raw:
        raise ValueError("Input changed while preparing models.")
    stream = io.BytesIO()
    joblib.dump(collection, stream)
    meta["bundle_sha256"] = _hash(stream.getvalue())
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder/"bundle.joblib").write_bytes(stream.getvalue())
    (folder/"manifest.json").write_bytes(_json_bytes(meta))
    Path(report).parent.mkdir(parents=True, exist_ok=True)
    Path(report).write_bytes(_json_bytes(meta))
    restored, _ = load(folder, csv, split)
    after = predict(restored, X.iloc[val], IDS)
    if any(not np.array_equal(scores[i], after[i]) for i in IDS):
        raise ValueError("Model predictions changed after save/load.")
    print(f"5 demo models: train {len(train)}, validation {len(val)}, test used=0; save/load exact.")
    return meta


def load(folder, csv=DUONG_DAN_CSV, split=FILE_CHIA):
    """Trusted files only: validate hashes/roles/versions before unpickling."""
    folder = Path(folder)
    meta = json.loads((folder/"manifest.json").read_bytes())
    source, split_raw, blob = Path(csv).read_bytes(), Path(split).read_bytes(), (folder/"bundle.joblib").read_bytes()
    holdout = json.loads(split_raw)
    kiem_tra_ban_chia(holdout, holdout["n_rows"], _hash(source))
    if (meta["schema_version"] != 1 or meta["scope"] != "single_development_split_demo_not_cv_or_final_test"
            or meta["versions"] != _versions() or meta["source_sha256"] != _hash(source)
            or meta["holdout_manifest_sha256"] != _hash(split_raw) or meta["bundle_sha256"] != _hash(blob)
            or meta["n_test_used"] != 0 or meta["threshold"] != .5 or meta["calibration"] != "none"
            or [r["model_id"] for r in meta["models"]] != list(IDS)):
        raise ValueError("Demo collection metadata mismatch.")
    train, val = meta["train_indices"], meta["validation_indices"]
    if (any(type(i) is not int for i in train+val) or len(train+val) != len(set(train+val))
            or set(train+val) != set(holdout["development_indices"])
            or len(train) != meta["n_train"] or len(val) != meta["n_validation"]):
        raise ValueError("Demo model roles overlap or include held-out test.")
    collection = joblib.load(io.BytesIO(blob))
    if type(collection["preprocessor"]) is not BoTienXuLy or set(collection["models"]) != set(IDS):
        raise ValueError("Invalid demo objects.")
    for i in IDS:
        entry = collection["models"][i]
        expected = DummyClassifier if i == "always_negative" else LogisticRegression if i == "logistic_sklearn" else LogisticNumpy
        if type(entry["model"]) is not expected or not np.array_equal(entry["model"].classes_, [0, 1]):
            raise ValueError("Invalid model type or class order.")
        if i == "pca09_numpy":
            if type(entry["projection"]) is not PCANumpy or entry["projection"].components_.shape[0] != 9:
                raise ValueError("Invalid PCA projection.")
        elif i == "lda_numpy":
            if type(entry["projection"]) is not LDANumpy or entry["projection"].components_.shape[0] != 1:
                raise ValueError("Invalid LDA projection.")
        elif entry["projection"] is not None:
            raise ValueError("Unexpected projection for full model.")
    return collection, meta


if __name__ == "__main__":
    prepare()
