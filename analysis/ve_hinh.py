"""Sinh hiện vật màn Giảm chiều từ train demo; không fit trong request của app."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from data.chia_du_lieu import FILE_CHIA
from data.nap import DUONG_DAN_CSV, nap_du_lieu
from data.tien_xu_ly import BoTienXuLy
from models.thu_pca import thu_pca
from models.thu_lda import thu_lda

KET_QUA = Path(__file__).resolve().parents[1] / "results" / "giam_chieu"


def tao_du_lieu_hinh(duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA):
    """Fit lại chuỗi train demo xác định để sinh tọa độ thật, không dùng test cuối.

    PCA không nhìn nhãn khi fit. Nhãn chỉ dùng tô màu sau phép chiếu PCA;
    LDA học hướng từ nhãn train. Cả hai chỉ transform validation.
    """
    paths = [Path(duong_dan), Path(file_chia)]
    snapshots = [p.read_bytes() for p in paths]
    pca, pca_report = thu_pca(*paths)
    lda, lda_report, lda_rows = thu_lda(*paths)
    for key in ("source_sha256", "holdout_manifest_sha256", "train_indices", "validation_indices", "feature_names"):
        if pca_report[key] != lda_report[key]:
            raise ValueError("PCA/LDA không cùng nguồn, bản chia hoặc thứ tự đặc trưng.")
    X, y = nap_du_lieu(paths[0])
    train_indices = pca_report["train_indices"]
    bo = BoTienXuLy().fit(X.iloc[train_indices])
    train = bo.transform(X.iloc[train_indices]).to_numpy()
    if (bo.feature_names_ != pca_report["feature_names"]
            or not np.allclose(train.mean(axis=0), pca.mean_, atol=1e-12, rtol=1e-12)):
        raise ValueError("Tiền xử lý để vẽ không khớp PCA train.")
    blocks = []
    for subset, key in (("train", "train_indices"), ("validation", "validation_indices")):
        indices = pca_report[key]
        points = pca.transform(bo.transform(X.iloc[indices]).to_numpy())[:, :2]
        blocks.append(pd.DataFrame({"csv_row_position": indices, "subset": subset,
                                    "stroke": y.iloc[indices].to_numpy(),
                                    "PC1": points[:, 0], "PC2": points[:, 1]}))
    pca_rows = pd.concat(blocks, ignore_index=True)
    payload = {
        "schema_version": 1, "scope": "train_demo_projection_not_cv_or_classification_performance",
        "source_sha256": pca_report["source_sha256"],
        "holdout_manifest_sha256": pca_report["holdout_manifest_sha256"],
        "seed": pca_report["seed"], "n_train": pca_report["n_train"],
        "n_validation": pca_report["n_validation"], "n_test_used": 0,
        "n_test_reserved": pca_report["n_test_reserved"],
        "train_indices": train_indices, "validation_indices": pca_report["validation_indices"],
        "feature_names": bo.feature_names_,
        "pca": {"n_features": pca_report["n_features"], "train_rank": pca_report["train_rank"],
                "explained_variance": pca_report["explained_variance"],
                "explained_variance_ratio": pca_report["explained_variance_ratio"],
                "thresholds": pca_report["thresholds"],
                "components": pca.components_.tolist(),
                "coefficient_definition": "unit_eigenvectors_in_preprocessed_feature_space"},
        "lda": {"ridge": lda_report["ridge"], "within_rank": lda_report["within_rank"],
                "components": lda.components_.tolist(),
                "coordinate_summary": lda_report["coordinate_summary"]},
        "images": {"variance": "phuong_sai_pca.png", "pca_scatter": "pca_pc1_pc2.png",
                   "pca_coefficients": "he_so_pca.png", "lda_distribution": "phan_bo_lda.png"},
        "limitations": ["single train/validation demo split, not repeated CV",
                        "variance retained is not classification accuracy",
                        "PC1-PC2 coordinates do not move when retained k changes",
                        "PCA coefficients are eigenvector entries, not feature importance or correlations",
                        "LD1 is not a probability; no classifier evaluated",
                        "no final test used; no model connected to prediction API"],
    }
    for path, before in zip(paths, snapshots):
        if path.read_bytes() != before:
            raise ValueError("Nguồn thay đổi trong lúc sinh dữ liệu hình.")
    if hashlib.sha256(snapshots[0]).hexdigest() != payload["source_sha256"]:
        raise ValueError("Hash nguồn không khớp.")
    return payload, pca_rows, lda_rows


def luu_hinh(payload, pca_rows, lda_rows, thu_muc=KET_QUA):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    folder = Path(thu_muc)
    folder.mkdir(parents=True, exist_ok=True)
    ratios = np.asarray(payload["pca"]["explained_variance_ratio"])
    ks = np.arange(1, len(ratios) + 1)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(ks, ratios*100, color="#9cb8d3", label="Phương sai từng thành phần")
    ax.plot(ks, np.cumsum(ratios)*100, "o-", color="#174d81", label="Phương sai tích lũy")
    for target in (.8, .9, .95):
        entry = payload["pca"]["thresholds"][f"{target:.2f}"]
        ax.axhline(target*100, linestyle="--", linewidth=.8, label=f"{target:.0%}: k={entry['k']}")
    ax.set(title="Phương sai PCA trên train demo", xlabel="Số chiều k",
           ylabel="Phương sai (%)", ylim=(0, 103), xticks=ks)
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=.2)
    fig.tight_layout()
    fig.savefig(folder / payload["images"]["variance"], dpi=150)
    plt.close(fig)

    colors = {0: "#376795", 1: "#a44428"}
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharex=True, sharey=True)
    for ax, subset in zip(axes, ("train", "validation")):
        part = pca_rows[pca_rows.subset == subset]
        for label in (0, 1):
            group = part[part.stroke == label]
            ax.scatter(group.PC1, group.PC2, s=12 if label == 0 else 25,
                       alpha=.35 if label == 0 else .85, color=colors[label],
                       marker="o" if label == 0 else "^", label=f"Nhãn {label}: n={len(group)}",
                       linewidths=0)
        ax.set(title=subset.capitalize(), xlabel=f"PC1 ({ratios[0]:.2%} phương sai train)")
        ax.grid(alpha=.15)
        ax.legend(fontsize=9)
    axes[0].set_ylabel(f"PC2 ({ratios[1]:.2%} phương sai train)")
    fig.suptitle("Tọa độ PC1–PC2 thật; PCA chỉ fit trên train")
    fig.tight_layout()
    fig.savefig(folder / payload["images"]["pca_scatter"], dpi=150)
    plt.close(fig)

    components = np.asarray(payload["pca"]["components"])
    names = payload["feature_names"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 8), sharey=True)
    for i, ax in enumerate(axes):
        ax.barh(np.arange(len(names)), components[i], color=colors[i])
        ax.axvline(0, color="#444", linewidth=.8)
        ax.set(title=f"Hệ số hướng PC{i+1}", xlabel="Hệ số trong vector riêng đơn vị",
               yticks=np.arange(len(names)), yticklabels=names)
        ax.grid(axis="x", alpha=.15)
    axes[0].invert_yaxis()
    fig.suptitle("Hệ số trên đặc trưng sau tiền xử lý; không phải độ quan trọng dự đoán")
    fig.tight_layout()
    fig.savefig(folder / payload["images"]["pca_coefficients"], dpi=150)
    plt.close(fig)

    bins = np.histogram_bin_edges(lda_rows.LD1.to_numpy(), bins=30)
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharex=True, sharey=True)
    for ax, subset in zip(axes, ("train", "validation")):
        part = lda_rows[lda_rows.subset == subset]
        for label in (0, 1):
            values = part.loc[part.stroke == label, "LD1"].to_numpy()
            ax.hist(values, bins=bins, weights=np.full(len(values), 100./len(values)),
                    histtype="step", linewidth=1.8, color=colors[label],
                    label=f"Nhãn {label}: n={len(values)}")
        ax.set(title=subset.capitalize(), xlabel="LD1 (không phải xác suất)")
        ax.legend(fontsize=9)
        ax.grid(axis="y", alpha=.15)
    axes[0].set_ylabel("Tỷ lệ trong từng lớp (%)")
    fig.suptitle(f"LDA fit trên train; ridge cố định {payload['lda']['ridge']:g}")
    fig.tight_layout()
    fig.savefig(folder / payload["images"]["lda_distribution"], dpi=150)
    plt.close(fig)

    pca_rows.to_csv(folder / "toa_do_pca.csv", index=False)
    lda_rows.to_csv(folder / "toa_do_lda.csv", index=False)
    payload["artifact_sha256"] = {
        name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
        for name in [*payload["images"].values(), "toa_do_pca.csv", "toa_do_lda.csv"]
    }
    # Mảng chỉ số/hệ số một dòng, giúp tránh hàng nghìn dòng JSON lặp lại.
    (folder / "giam_chieu.json").write_text(
        json.dumps(payload, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    payload, pca_rows, lda_rows = tao_du_lieu_hinh()
    luu_hinh(payload, pca_rows, lda_rows)
    print("SINH HÌNH GIẢM CHIỀU; chưa đánh giá mô hình phân loại.")
    print("Train / validation:", payload["n_train"], "/", payload["n_validation"])
    print("Test cuối được sử dụng:", payload["n_test_used"])
    print("Tọa độ PCA / LDA:", len(pca_rows), "/", len(lda_rows))
    print("Đã lưu 4 PNG, 2 CSV tọa độ và JSON dữ liệu màn hình.")
    print("Kết quả:", KET_QUA)
