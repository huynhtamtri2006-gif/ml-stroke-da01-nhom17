"""Fit Fisher LDA trên train demo của CSV Stroke; validation chỉ transform."""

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
from models.doi_chieu_lda import doi_chieu_lda
from models.giam_chieu import LDANumpy


KET_QUA = Path(__file__).resolve().parents[1] / "results" / "lda"
RIDGE_DEMO = 1e-6


def thu_lda(duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA):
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
    train, val = bo.transform(X.iloc[train_idx]).to_numpy(), bo.transform(X.iloc[val_idx]).to_numpy()
    y_train, y_val = y.iloc[train_idx].to_numpy(), y.iloc[val_idx].to_numpy()
    # Ridge cố định trước khi xem kết quả demo; không tối ưu bằng nhãn validation.
    lda = LDANumpy(ridge=RIDGE_DEMO).fit(train, y_train)
    mean_before, components_before = lda.mean_.copy(), lda.components_.copy()
    Z_train, Z_val = lda.transform(train), lda.transform(val)
    if (not np.array_equal(mean_before, lda.mean_)
            or not np.array_equal(components_before, lda.components_)):
        raise ValueError("Transform đã đổi trạng thái LDA học từ train.")
    comparison = doi_chieu_lda(train, y_train, val, ridge=RIDGE_DEMO)
    if not comparison["passed"]:
        raise ValueError("Hướng LDA trên CSV chưa đạt đối chiếu.")
    rows = pd.concat([
        pd.DataFrame({"csv_row_position": train_idx, "subset": "train", "stroke": y_train, "LD1": Z_train[:, 0]}),
        pd.DataFrame({"csv_row_position": val_idx, "subset": "validation", "stroke": y_val, "LD1": Z_val[:, 0]}),
    ], ignore_index=True)
    summary = []
    for subset, labels, coords in [("train", y_train, Z_train[:, 0]), ("validation", y_val, Z_val[:, 0])]:
        for c in [0, 1]:
            values = coords[labels == c]
            summary.append({"subset": subset, "stroke": c, "n": int(values.size),
                            "mean": float(values.mean()), "median": float(np.median(values)),
                            "std_ddof1": float(values.std(ddof=1))})
    if hashlib.sha256(duong_dan.read_bytes()).hexdigest() != source_hash or file_chia.read_bytes() != split_bytes:
        raise ValueError("CSV/bản chia thay đổi trong lúc chạy.")
    report = {
        "scope": "lda_projection_on_demo_train_validation_not_classification_evaluation",
        "source_sha256": source_hash, "holdout_manifest_sha256": hashlib.sha256(split_bytes).hexdigest(),
        "seed": SEED, "ridge": RIDGE_DEMO, "ridge_selection": "fixed_demo_not_tuned",
        "n_train": len(train_idx), "n_validation": len(val_idx),
        "n_test_reserved": len(manifest["test_indices"]), "n_test_used": 0,
        "train_indices": train_idx.tolist(), "validation_indices": val_idx.tolist(),
        "feature_names": bo.feature_names_, "n_features": train.shape[1],
        "bmi_median_train": float(bo.bmi_.trung_vi_), "within_rank": lda.rank_,
        "train_shape_after_lda": list(Z_train.shape), "validation_shape_after_lda": list(Z_val.shape),
        "class_counts_train": lda.class_counts_.tolist(), "priors_train": lda.priors_.tolist(),
        "comparison": comparison, "coordinate_summary": summary,
        "train_statistics_unchanged": True,
        "limitations": ["LD1 is not a probability", "single demo split, not repeated CV",
                        "class overlap is not a classification metric", "LDA not connected to prediction API"],
    }
    return lda, report, rows


def luu_ket_qua(lda, report, rows, thu_muc=KET_QUA):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    folder = Path(thu_muc)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "lda_demo.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    rows.to_csv(folder / "toa_do_lda.csv", index=False)
    pd.DataFrame({"feature": report["feature_names"], "LD1": lda.components_[0]}).to_csv(
        folder / "huong_lda.csv", index=False)
    pd.DataFrame(report["coordinate_summary"]).to_csv(folder / "tom_tat_lda.csv", index=False)
    # Cùng khoảng chia cho hai panel, bao phủ cả train/validation chỉ để vẽ.
    # Không dùng khoảng chia biểu đồ để học hướng, chọn ridge hoặc ngưỡng phân loại.
    bins = np.histogram_bin_edges(rows["LD1"].to_numpy(), bins=30)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharex=True, sharey=True)
    for ax, subset, title in zip(axes, ["train", "validation"], ["Train", "Validation"]):
        part = rows[rows["subset"] == subset]
        for c, color in [(0, "#376795"), (1, "#a44428")]:
            values = part.loc[part["stroke"] == c, "LD1"].to_numpy()
            ax.hist(values, bins=bins, weights=np.full(len(values), 100./len(values)),
                    histtype="step", linewidth=1.8, color=color,
                    label=f"Nhãn {c}: {len(values):,} hồ sơ")
        ax.set(title=title, xlabel="LD1 (tọa độ chiếu, không phải xác suất)")
        ax.grid(axis="y", alpha=.2)
        ax.legend(fontsize=9)
    axes[0].set_ylabel("Tỷ lệ hồ sơ trong từng lớp (%)")
    fig.suptitle("Phân bố LDA 1D — chỉ fit trên train demo")
    fig.text(.5, .015, "Mỗi lớp chuẩn hóa riêng về 100%. Hai phân bố có thể chồng lấn; chưa đánh giá phân loại.",
             ha="center", fontsize=9)
    fig.tight_layout(rect=(0, .05, 1, .95))
    fig.savefig(folder / "phan_bo_lda_1d.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    lda, report, rows = thu_lda()
    luu_ket_qua(lda, report, rows)
    print("LDA TRÊN CSV STROKE, chưa đánh giá mô hình phân loại.")
    print("Train / validation:", report["n_train"], "/", report["n_validation"])
    print("Test cuối được sử dụng:", report["n_test_used"])
    print("Train sau LDA:", tuple(report["train_shape_after_lda"]))
    print("Validation sau LDA:", tuple(report["validation_shape_after_lda"]))
    print("Hạng covariance trong lớp:", report["within_rank"], "/", report["n_features"])
    print("Ridge demo:", report["ridge"])
    print(f"Cosine tuyệt đối với sklearn: {report['comparison']['cosine_abs']:.12f}")
    print("Kết quả và biểu đồ:", KET_QUA)
