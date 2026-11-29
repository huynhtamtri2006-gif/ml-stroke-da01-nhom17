"""Huấn luyện demo Logistic trên train trong tập phát triển; không dùng test cuối."""

import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn.model_selection import train_test_split

from data.chia_du_lieu import FILE_CHIA, SEED
from data.nap import DUONG_DAN_CSV
from data.nap import nap_du_lieu
from data.thu_tien_xu_ly import kiem_tra_ban_chia
from data.tien_xu_ly import BoTienXuLy
from models.logistic import DungHuanLuyen, LogisticNumpy


BAO_CAO = Path(__file__).resolve().parents[1] / "results" / "training" / "logistic_demo.json"


def huan_luyen_thu(duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA, *,
                   l2=.1, max_iter=20000, class_weight="balanced", on_progress=None,
                   should_stop=None, max_seconds=None, max_train_rows=None):
    """Trả (bộ tiền xử lý, mô hình, báo cáo); chưa lưu bundle hoặc phục vụ API."""
    duong_dan, file_chia = Path(duong_dan), Path(file_chia)
    start = perf_counter()

    def kiem_tra_dung():
        if should_stop is not None and should_stop():
            raise DungHuanLuyen("Đã dừng huấn luyện demo.")
        if max_seconds is not None and perf_counter() - start >= max_seconds:
            raise TimeoutError("Tác vụ demo vượt giới hạn thời gian.")

    kiem_tra_dung()
    csv_hash = hashlib.sha256(duong_dan.read_bytes()).hexdigest()
    X, y = nap_du_lieu(duong_dan)
    split_bytes = file_chia.read_bytes()
    manifest = json.loads(split_bytes.decode("utf-8"))
    kiem_tra_ban_chia(manifest, len(y), csv_hash)
    dev = np.array(manifest["development_indices"])
    train_idx, val_idx = train_test_split(dev, test_size=.2, random_state=SEED, stratify=y.iloc[dev])
    if (set(train_idx) & set(val_idx)
            or set(train_idx) | set(val_idx) != set(dev)):
        raise ValueError("Train/validation không tạo thành phân hoạch của development.")
    if max_train_rows is not None and len(train_idx) > max_train_rows:
        raise ValueError("Train vượt giới hạn số mẫu của demo.")
    kiem_tra_dung()
    bo = BoTienXuLy().fit(X.iloc[train_idx])
    X_train = bo.transform(X.iloc[train_idx])
    X_val = bo.transform(X.iloc[val_idx])
    # Cấu hình demo, không chọn ngưỡng bằng validation hoặc test cuối.
    model = LogisticNumpy(l2=l2, class_weight=class_weight, tol=1e-7, max_iter=max_iter)
    kiem_tra_dung()
    remaining = None if max_seconds is None else max_seconds - (perf_counter() - start)
    model.fit(X_train.to_numpy(), y.iloc[train_idx].to_numpy(),
              on_progress=on_progress, should_stop=should_stop, max_seconds=remaining)
    if not model.converged_:
        raise RuntimeError("Chưa hội tụ; không công bố demo là đã huấn luyện thành công.")
    p = model.predict_proba(X_val.to_numpy())[:, 1]
    pred = (p >= .5).astype(int)
    truth = y.iloc[val_idx].to_numpy()
    tp = int(((pred == 1) & (truth == 1)).sum())
    fp = int(((pred == 1) & (truth == 0)).sum())
    tn = int(((pred == 0) & (truth == 0)).sum())
    fn = int(((pred == 0) & (truth == 1)).sum())
    elapsed = perf_counter() - start
    if hashlib.sha256(duong_dan.read_bytes()).hexdigest() != csv_hash:
        raise ValueError("CSV thay đổi trong lúc chạy; không dùng kết quả này.")
    if file_chia.read_bytes() != split_bytes:
        raise ValueError("Bản chia thay đổi trong lúc chạy.")
    kiem_tra_dung()
    report = {
        "scope": "development_inner_split_training_demo_not_final_evaluation",
        "source_sha256": csv_hash,
        "holdout_manifest_sha256": hashlib.sha256(split_bytes).hexdigest(),
        "seed": SEED, "validation_fraction_of_development": .2,
        "n_train": len(train_idx), "n_validation": len(val_idx),
        "n_test_reserved": len(manifest["test_indices"]), "n_test_used": 0,
        "train_indices": train_idx.tolist(), "validation_indices": val_idx.tolist(),
        "train_class_counts": {str(k): int((y.iloc[train_idx] == k).sum()) for k in [0, 1]},
        "validation_class_counts": {str(k): int((truth == k).sum()) for k in [0, 1]},
        "n_features": X_train.shape[1], "feature_names": bo.feature_names_,
        "bmi_median_train": float(bo.bmi_.trung_vi_),
        "config": {"l2": l2, "class_weight": class_weight, "threshold": .5,
                   "calibration": "none", "selection": "fixed_demo_not_tuned"},
        "converged": model.converged_, "n_iter": model.n_iter_,
        "gradient_norm": model.gradient_norm_,
        "loss_initial": model.loss_history_[0], "loss_final": model.loss_history_[-1],
        "validation_probability_finite": bool(np.isfinite(p).all()),
        "validation_probability_min": float(p.min()),
        "validation_probability_max": float(p.max()),
        "validation_confusion_at_0_5": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
        "elapsed_seconds": elapsed,
        "limitations": ["single inner split, not repeated CV", "no final holdout evaluation",
                        "uncalibrated probabilities", "threshold 0.5 is not tuned",
                        "no model bundle saved or connected to API"],
    }
    return bo, model, report


if __name__ == "__main__":
    _, _, report = huan_luyen_thu()
    BAO_CAO.parent.mkdir(parents=True, exist_ok=True)
    BAO_CAO.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print("HUẤN LUYỆN DEMO TRÊN CSV STROKE, chưa đánh giá test cuối.")
    print("Train / validation:", report["n_train"], "/", report["n_validation"])
    print("Test cuối được sử dụng:", report["n_test_used"])
    print("Số đặc trưng sau xử lý:", report["n_features"])
    print("Trung vị BMI từ train:", report["bmi_median_train"])
    print("Đã hội tụ:", report["converged"], "- số bước:", report["n_iter"])
    print(f"Loss: {report['loss_initial']:.6f} → {report['loss_final']:.6f}")
    print("Ma trận đếm validation ở ngưỡng 0.5:", report["validation_confusion_at_0_5"])
    print("Chưa hiệu chuẩn, chưa lưu/nạp mô hình hoặc nối vào API.")
    print("Báo cáo:", BAO_CAO)
