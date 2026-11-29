"""K-means trên PCA train; stroke chỉ dùng mô tả sau khi chọn cụm."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from data.chia_du_lieu import FILE_CHIA, SEED
from data.nap import DUONG_DAN_CSV, DAC_TRUNG, nap_du_lieu
from data.thu_tien_xu_ly import kiem_tra_ban_chia
from data.tien_xu_ly import BoTienXuLy
from models.giam_chieu import PCANumpy
from models.thu_pca import so_chieu_can_giu

ROOT = Path(__file__).resolve().parents[1]
FILE_DEMO = ROOT / "results" / "pca" / "pca_demo.json"
KET_QUA = ROOT / "results" / "phan_cum"
PCA_TARGET = .90
SO_CUM_THU = (2, 3, 4, 5, 6)
SILHOUETTE_SAMPLE = 1000


def gom_cum_khong_nhan(X_train, X_validation):
    """Không nhận y; chọn số cụm chỉ bằng silhouette train, không validation.

    PCA giữ >=90% phương sai train, không whitening. Dùng cùng mẫu train
    cố định để chấm mọi ứng viên; không dùng nhãn stroke hoặc chỉ số phân loại.
    """
    if set(X_train.columns) != set(DAC_TRUNG) or set(X_validation.columns) != set(DAC_TRUNG):
        raise ValueError("Chỉ nhận đúng các đặc trưng, không nhận id/stroke.")
    if len(X_train) <= max(SO_CUM_THU):
        raise ValueError("Train quá ít mẫu để khảo sát 2..6 cụm.")
    bo = BoTienXuLy().fit(X_train)
    train = bo.transform(X_train).to_numpy()
    validation = bo.transform(X_validation).to_numpy()
    pca = PCANumpy(None).fit(train)
    d = so_chieu_can_giu(pca.explained_variance_ratio_, PCA_TARGET)
    Z_train = pca.transform(train)[:, :d]
    Z_validation = pca.transform(validation)[:, :d]
    if np.unique(Z_train, axis=0).shape[0] < max(SO_CUM_THU):
        raise ValueError("Train không có đủ sáu điểm khác nhau để khảo sát cụm.")
    sample = np.random.default_rng(SEED).choice(len(train), min(len(train), SILHOUETTE_SAMPLE), replace=False)
    candidates, best = [], None
    for c in SO_CUM_THU:
        model = KMeans(n_clusters=c, init="k-means++", n_init=20, max_iter=500,
                       tol=1e-4, algorithm="lloyd", random_state=SEED).fit(Z_train)
        labels = model.predict(Z_train)
        sampled_labels = labels[sample]
        valid = (np.unique(labels).size == c and model.n_iter_ < model.max_iter
                 and 2 <= np.unique(sampled_labels).size < len(sample))
        score = float(silhouette_score(Z_train[sample], sampled_labels)) if valid else None
        candidates.append({"n_clusters": c, "silhouette_train_sample": score,
                           "inertia_train": float(model.inertia_), "n_iter": int(model.n_iter_),
                           "eligible": bool(valid)})
        # Ứng viên tăng dần; hòa trong 1e-12 giữ số cụm nhỏ hơn.
        if valid and (best is None or score > best[0] + 1e-12):
            best = score, model
    if best is None:
        raise ValueError("Không có ứng viên cụm hợp lệ/hội tụ để lựa chọn.")
    score, model = best
    info = {
        "pca_variance_target": PCA_TARGET, "pca_n_components": d,
        "pca_retained_variance": float(pca.explained_variance_ratio_[:d].sum()),
        "n_clusters": model.n_clusters, "selected_silhouette_train_sample": score,
        "selection": "max_train_sample_silhouette_ties_1e_12_choose_fewer_clusters",
        "seed": SEED, "candidate_clusters": list(SO_CUM_THU),
        "silhouette_train_sample_positions": sample.tolist(),
        "silhouette_sample_size": len(sample), "candidates": candidates,
        "kmeans": {"init": "k-means++", "n_init": 20, "max_iter": 500, "tol": 1e-4,
                   "algorithm": "lloyd"},
        "feature_names": bo.feature_names_, "bmi_median_train": float(bo.bmi_.trung_vi_),
        "pca_mean_train": pca.mean_.tolist(), "pca_components_retained": pca.components_[:d].tolist(),
        "cluster_centers_pca": model.cluster_centers_.tolist(),
    }
    # Tọa độ để vẽ luôn là hai PC đầu của PCA đầy đủ; K-means chỉ dùng d chiều đã chọn.
    return (info, model.predict(Z_train), model.predict(Z_validation),
            pca.transform(train)[:, :2], pca.transform(validation)[:, :2])


def phan_cum(duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA, file_demo=FILE_DEMO):
    paths = [Path(p) for p in (duong_dan, file_chia, file_demo)]
    before = [p.read_bytes() for p in paths]
    sha, split_sha, demo_sha = [hashlib.sha256(b).hexdigest() for b in before]
    holdout, demo = [json.loads(b) for b in before[1:]]
    X, y = nap_du_lieu(paths[0])
    kiem_tra_ban_chia(holdout, len(y), sha)
    if (demo["source_sha256"] != sha or demo["holdout_manifest_sha256"] != split_sha
            or demo["scope"] != "pca_variance_on_demo_train_not_model_performance"
            or demo["n_test_used"] != 0):
        raise ValueError("Bản chia demo không khớp nguồn hoặc phạm vi.")
    train, validation = demo["train_indices"], demo["validation_indices"]
    if (not isinstance(train, list) or not isinstance(validation, list)
            or any(type(i) is not int for i in train + validation)
            or len(set(train + validation)) != len(train + validation)
            or set(train + validation) != set(holdout["development_indices"])
            or len(train) != demo["n_train"] or len(validation) != demo["n_validation"]):
        raise ValueError("Train/validation không tạo thành phân hoạch development.")
    # Chỉ chuyển X cho bước fit/chọn cụm; y không đi vào hàm này.
    info, train_labels, val_labels, Z_train, Z_val = gom_cum_khong_nhan(X.iloc[train], X.iloc[validation])
    blocks, profiles, categorical = [], [], []
    for subset, indices, clusters, coords in (("train", train, train_labels, Z_train),
                                              ("validation", validation, val_labels, Z_val)):
        truth = y.iloc[indices].to_numpy()  # Đọc nhãn sau khi khóa mô hình/số cụm.
        blocks.append(pd.DataFrame({"csv_row_position": indices, "subset": subset,
                                    "cluster": clusters, "stroke": truth,
                                    "PC1": coords[:, 0], "PC2": coords[:, 1]}))
        for c in range(info["n_clusters"]):
            mask = clusters == c
            raw = X.iloc[np.asarray(indices)[mask]]
            n, positives = int(mask.sum()), int(truth[mask].sum())
            profile = {"subset": subset, "cluster": c, "n": n, "stroke_positive": positives,
                       "stroke_rate": positives/n if n else None}
            for column in ("age", "avg_glucose_level", "bmi"):
                profile[column + "_median_observed"] = float(raw[column].median()) if raw[column].notna().any() else None
            profile["bmi_missing"] = int(raw.bmi.isna().sum())
            for column in ("hypertension", "heart_disease"):
                profile[column + "_rate"] = float(raw[column].mean()) if n else None
            profiles.append(profile)
            for column in ("gender", "ever_married", "work_type", "Residence_type", "smoking_status"):
                for value, count in raw[column].value_counts().sort_index().items():
                    categorical.append({"subset": subset, "cluster": c, "feature": column,
                                        "category": value, "n": int(count), "proportion": int(count)/n})
    if any(p.read_bytes() != b for p, b in zip(paths, before)):
        raise ValueError("Nguồn thay đổi trong lúc phân cụm.")
    report = {
        "schema_version": 1, "scope": "development_demo_unsupervised_clustering_not_prediction",
        "source_sha256": sha, "holdout_manifest_sha256": split_sha, "demo_manifest_sha256": demo_sha,
        "versions": {"numpy": np.__version__, "pandas": pd.__version__, "sklearn": sklearn.__version__},
        "n_train": len(train), "n_validation": len(validation), "n_test_used": 0,
        "n_test_reserved": len(holdout["test_indices"]), "train_indices": train,
        "validation_indices": validation, "labels_used_for_cluster_selection": False,
        "split_note": "Reuse frozen stratified demo split; labels not used to fit/select PCA or K-means.",
        **info, "profiles": profiles,
        "limitations": ["single development demo split; no final test",
                        "silhouette is descriptive geometry, not stroke prediction performance",
                        "cluster IDs are arbitrary, not clinical risk categories",
                        "cluster count chosen among 2..6 only; silhouette estimated on fixed train subset",
                        "stroke rates describe observed samples, not calibrated probabilities or causal effects",
                        "mixed one-hot/continuous feature scaling and PCA choice affect geometry",
                        "no stability assessment across resamples or seeds"],
    }
    return report, pd.concat(blocks, ignore_index=True), pd.DataFrame(categorical)


def luu_ket_qua(report, assignments, categorical, folder=KET_QUA):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "phan_cum.json").write_text(json.dumps(report, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    assignments.to_csv(folder / "gan_cum.csv", index=False)
    pd.DataFrame(report["profiles"]).to_csv(folder / "ho_so_cum.csv", index=False)
    categorical.to_csv(folder / "ho_so_danh_muc.csv", index=False)
    pd.DataFrame(report["candidates"]).to_csv(folder / "chon_so_cum.csv", index=False)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot([r["n_clusters"] for r in report["candidates"]],
            [r["silhouette_train_sample"] if r["eligible"] else np.nan for r in report["candidates"]], "o-")
    ax.axvline(report["n_clusters"], linestyle="--", label=f"Chọn {report['n_clusters']} cụm")
    ax.set(title="Chọn số cụm chỉ từ silhouette train", xlabel="Số cụm", ylabel="Silhouette (mẫu train cố định)", xticks=SO_CUM_THU)
    ax.legend()
    ax.grid(alpha=.2)
    fig.tight_layout()
    fig.savefig(folder / "chon_so_cum.png", dpi=150)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharex=True, sharey=True)
    for ax, subset in zip(axes, ("train", "validation")):
        part = assignments[assignments.subset == subset]
        for c in range(report["n_clusters"]):
            group = part[part.cluster == c]
            ax.scatter(group.PC1, group.PC2, s=12, alpha=.55, label=f"Cụm {c}: n={len(group)}")
        ax.set(title=subset.capitalize(), xlabel="PC1")
        ax.legend(fontsize=8)
        ax.grid(alpha=.15)
    axes[0].set_ylabel("PC2")
    fig.suptitle(f"K-means fit trong {report['pca_n_components']} chiều PCA; hình chỉ chiếu PC1–PC2")
    fig.tight_layout()
    fig.savefig(folder / "cum_pc1_pc2.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    report, assignments, categorical = phan_cum()
    luu_ket_qua(report, assignments, categorical)
    print("PHÂN CỤM MÔ TẢ; không dự đoán stroke hoặc đánh giá test cuối.")
    print("Train / validation:", report["n_train"], "/", report["n_validation"])
    print("Số chiều PCA:", report["pca_n_components"])
    print("Số cụm được chọn:", report["n_clusters"])
    print("Silhouette train (mẫu cố định):", round(report["selected_silhouette_train_sample"], 6))
    print("Test cuối được sử dụng: 0")
    print(pd.DataFrame(report["profiles"])[["subset", "cluster", "n", "stroke_positive", "stroke_rate"]].to_string(index=False))
    print("Kết quả:", KET_QUA)
