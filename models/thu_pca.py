"""Khảo sát phương sai PCA trên train của lượt chia demo, không dùng test cuối."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from data.chia_du_lieu import FILE_CHIA, SEED
from data.nap import DUONG_DAN_CSV, nap_du_lieu
from data.thu_tien_xu_ly import kiem_tra_ban_chia
from data.tien_xu_ly import BoTienXuLy
from models.giam_chieu import PCANumpy


KET_QUA = Path(__file__).resolve().parents[1] / "results" / "pca"


def so_chieu_can_giu(ratios, threshold):
    ratios = np.asarray(ratios, dtype=float)
    if (ratios.ndim != 1 or not ratios.size or not np.isfinite(ratios).all()
            or (ratios < 0).any() or not np.isclose(ratios.sum(), 1.)
            or not np.isscalar(threshold) or not 0 < threshold <= 1):
        raise ValueError("Cần đầy đủ tỷ lệ phương sai và ngưỡng trong (0, 1].")
    cumulative = np.cumsum(ratios)
    cumulative[-1] = 1.0
    return int(np.searchsorted(cumulative, threshold, side="left") + 1)


def thu_pca(duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA):
    duong_dan, file_chia = Path(duong_dan), Path(file_chia)
    source_hash = hashlib.sha256(duong_dan.read_bytes()).hexdigest()
    X, y = nap_du_lieu(duong_dan)
    split_bytes = file_chia.read_bytes()
    manifest = json.loads(split_bytes)
    kiem_tra_ban_chia(manifest, len(y), source_hash)
    dev = np.asarray(manifest["development_indices"])
    train_idx, val_idx = train_test_split(dev, test_size=.2, random_state=SEED, stratify=y.iloc[dev])
    if set(train_idx) & set(val_idx) or set(train_idx) | set(val_idx) != set(dev):
        raise ValueError("Train/validation không phủ đúng development.")
    bo = BoTienXuLy().fit(X.iloc[train_idx])
    train = bo.transform(X.iloc[train_idx]).to_numpy()
    validation = bo.transform(X.iloc[val_idx]).to_numpy()
    pca = PCANumpy(None).fit(train)
    mean_before, components_before = pca.mean_.copy(), pca.components_.copy()
    Z_train, Z_val = pca.transform(train), pca.transform(validation)
    unchanged = np.array_equal(pca.mean_, mean_before) and np.array_equal(pca.components_, components_before)
    if not unchanged or not np.isfinite(Z_train).all() or not np.isfinite(Z_val).all():
        raise ValueError("Biến đổi không hợp lệ hoặc làm thay đổi trạng thái train.")
    ratios = pca.explained_variance_ratio_
    thresholds = {}
    for target in [.8, .9, .95]:
        k = so_chieu_can_giu(ratios, target)
        thresholds[f"{target:.2f}"] = {
            "k": k, "cumulative_variance_ratio": float(ratios[:k].sum()),
            "train_shape": [len(train_idx), k], "validation_shape": [len(val_idx), k],
        }
    if hashlib.sha256(duong_dan.read_bytes()).hexdigest() != source_hash or file_chia.read_bytes() != split_bytes:
        raise ValueError("CSV hoặc bản chia thay đổi trong lúc chạy.")
    report = {
        "scope": "pca_variance_on_demo_train_not_model_performance",
        "source_sha256": source_hash, "holdout_manifest_sha256": hashlib.sha256(split_bytes).hexdigest(),
        "seed": SEED, "validation_fraction": .2,
        "n_train": len(train_idx), "n_validation": len(val_idx),
        "n_test_reserved": len(manifest["test_indices"]), "n_test_used": 0,
        "train_indices": train_idx.tolist(), "validation_indices": val_idx.tolist(),
        "feature_names": bo.feature_names_, "n_features": train.shape[1],
        "bmi_median_train": float(bo.bmi_.trung_vi_), "train_rank": pca.rank_,
        "explained_variance": pca.explained_variance_.tolist(),
        "explained_variance_ratio": ratios.tolist(), "thresholds": thresholds,
        "train_statistics_unchanged": bool(unchanged),
        "limitations": ["single demo split, not repeated CV", "variance is not classification performance",
                        "PCA not connected to prediction API", "no final test used"],
    }
    return pca, report


def luu_ket_qua(pca, report, thu_muc=KET_QUA):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    folder = Path(thu_muc)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "pca_demo.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    ratios = np.asarray(report["explained_variance_ratio"])
    ks = np.arange(1, len(ratios) + 1)
    cumulative = np.cumsum(ratios)
    pd.DataFrame({"k": ks, "explained_variance": report["explained_variance"],
                  "explained_variance_ratio": ratios, "cumulative_variance_ratio": cumulative}).to_csv(
                      folder / "phuong_sai_pca.csv", index=False)
    # Hệ số của các hướng trong không gian 21 đặc trưng sau tiền xử lý.
    pd.DataFrame(pca.components_.T, index=report["feature_names"],
                 columns=[f"PC{k}" for k in ks]).rename_axis("feature").to_csv(folder / "huong_pca.csv")
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.bar(ks, ratios * 100, color="#9cb8d3", label="Phương sai riêng từng thành phần")
    ax.plot(ks, cumulative * 100, "o-", color="#174d81", label="Phương sai tích lũy")
    for target, color in zip([.8, .9, .95], ["#955b13", "#29684b", "#8d437b"]):
        k = report["thresholds"][f"{target:.2f}"]["k"]
        ax.axhline(target * 100, color=color, linestyle="--", linewidth=1,
                   label=f"{target:.0%}: cần {k} chiều")
    ax.set(title=f"PCA trên train demo (n = {report['n_train']:,})",
           xlabel="Số thành phần chính k", ylabel="Tỷ lệ phương sai (%)", ylim=(0, 103))
    ax.set_xticks(ks)
    ax.grid(axis="y", alpha=.2)
    ax.legend(loc="lower right", fontsize=9)
    fig.text(.5, .015, "Fit tiền xử lý/PCA chỉ trên train. Phương sai không phải độ chính xác dự đoán.",
             ha="center", fontsize=9)
    fig.tight_layout(rect=(0, .04, 1, 1))
    fig.savefig(folder / "phuong_sai_pca.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    pca, report = thu_pca()
    luu_ket_qua(pca, report)
    print("PCA TRÊN CSV STROKE: phương sai train, chưa đánh giá mô hình phân loại.")
    print("Train / validation:", report["n_train"], "/", report["n_validation"])
    print("Test cuối được sử dụng:", report["n_test_used"])
    print("Số đặc trưng sau tiền xử lý:", report["n_features"])
    print("Hạng dữ liệu train sau centering:", report["train_rank"])
    for target, entry in report["thresholds"].items():
        print(f"Giữ ít nhất {float(target):.0%} phương sai: k={entry['k']}, "
              f"thực tế {entry['cumulative_variance_ratio']:.2%}")
    print("Kết quả và biểu đồ:", KET_QUA)
