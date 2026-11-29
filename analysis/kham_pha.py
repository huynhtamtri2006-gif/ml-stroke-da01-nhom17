"""EDA từng bước trên tập phát triển; hiện có 6 loại biểu đồ."""

import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Lưu ảnh ngay cả khi không có cửa sổ đồ họa.
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

from data.chia_du_lieu import FILE_CHIA
from data.nap import DUONG_DAN_CSV, nap_du_lieu
from data.thu_tien_xu_ly import kiem_tra_ban_chia
from data.tien_xu_ly import MaHoaDacTrung


THU_MUC_KET_QUA = Path(__file__).resolve().parents[1] / "results" / "eda"


def nap_tap_phat_trien(duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA):
    duong_dan, file_chia = Path(duong_dan), Path(file_chia)
    source_hash = hashlib.sha256(duong_dan.read_bytes()).hexdigest()
    X, y = nap_du_lieu(duong_dan)
    if hashlib.sha256(duong_dan.read_bytes()).hexdigest() != source_hash:
        raise ValueError("CSV thay đổi trong lúc đọc.")
    split_bytes = file_chia.read_bytes()
    manifest = json.loads(split_bytes.decode("utf-8"))
    kiem_tra_ban_chia(manifest, len(y), source_hash)
    chi_so = manifest["development_indices"]
    metadata = {
        "subset": "development_only",
        "source_sha256": source_hash,
        "holdout_manifest_sha256": hashlib.sha256(split_bytes).hexdigest(),
        "n_development": len(chi_so),
        "n_test_used_for_eda": 0,
        "holdout_seed": manifest["seed"],
        "versions": {"matplotlib": matplotlib.__version__, "pandas": pd.__version__},
    }
    return X.iloc[chi_so].copy(), y.iloc[chi_so].copy(), metadata


def ve_phan_bo_nhan(y, thu_muc):
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    so_luong = y.value_counts().reindex([0, 1], fill_value=0)
    bang = pd.DataFrame({
        "stroke": [0, 1], "so_luong": so_luong.to_numpy(),
        "ty_le_phan_tram": so_luong.to_numpy() / len(y) * 100,
    })
    bang.to_csv(thu_muc / "01_phan_bo_nhan.csv", index=False, encoding="utf-8")
    fig, ax = plt.subplots(figsize=(8, 5.5), layout="constrained")
    cot = ax.bar(["Nhãn 0", "Nhãn 1"], bang["so_luong"],
                 color=["#376795", "#B55233"], edgecolor="black", width=0.55)
    cot[1].set_hatch("///")
    nhan = [f"{int(n):,} hồ sơ\n({p:.2f}%)".replace(",", ".")
            for n, p in zip(bang["so_luong"], bang["ty_le_phan_tram"])]
    ax.bar_label(cot, labels=nhan, padding=6, fontsize=11)
    ax.set_title(f"Phân bố nhãn stroke — tập phát triển (n = {len(y):,})".replace(",", "."),
                 fontsize=13, pad=15)
    ax.set_xlabel("Nhãn trong dữ liệu: 0 = không có, 1 = có nhãn đột quỵ", labelpad=12)
    ax.set_ylabel("Số hồ sơ")
    ax.set_ylim(0, max(bang["so_luong"]) * 1.20)
    ax.yaxis.grid(True, alpha=0.25)
    ax.set_axisbelow(True)
    fig.savefig(thu_muc / "01_phan_bo_nhan.png", dpi=200)
    plt.close(fig)
    return bang


def ve_phan_bo_tuoi(X, thu_muc):
    """Histogram các khoảng 5 năm; không làm tròn tuổi thập phân trong dữ liệu."""
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    tuoi = pd.to_numeric(X["age"], errors="raise")
    if (tuoi.empty or not np.isfinite(tuoi.to_numpy(dtype=float)).all()
            or (tuoi < 0).any()):
        raise ValueError("Tuổi phải có dữ liệu, hữu hạn, không thiếu và không âm.")
    # Bắt đầu ở 0; cạnh phải cuối nằm trên giá trị lớn nhất để không bỏ sót mẫu.
    canh_phai = (int(tuoi.max() // 5) + 1) * 5
    bins = np.arange(0, canh_phai + 1, 5)
    dem, canh = np.histogram(tuoi.to_numpy(), bins=bins)
    if int(dem.sum()) != len(tuoi):
        raise ValueError("Histogram không đếm đủ hồ sơ.")
    bang = pd.DataFrame({
        "tuoi_tu": canh[:-1], "tuoi_den": canh[1:],
        "so_ho_so": dem, "ty_le_phan_tram": dem / len(tuoi) * 100,
    })
    bang.to_csv(thu_muc / "02_phan_bo_tuoi.csv", index=False, encoding="utf-8")
    thong_ke = tuoi.describe().to_dict()
    fig, ax = plt.subplots(figsize=(9, 5.5), layout="constrained")
    ax.hist(tuoi.to_numpy(), bins=bins, color="#376795", edgecolor="white", linewidth=1)
    ax.axvline(tuoi.median(), color="#A44225", linestyle="--", linewidth=2,
               label=f"Trung vị: {tuoi.median():.2f} năm")
    ax.set_title(f"Phân bố tuổi — tập phát triển (n = {len(tuoi):,})".replace(",", "."),
                 fontsize=13, pad=15)
    ax.set_xlabel("Tuổi (năm) — mỗi khoảng rộng 5 năm")
    ax.set_ylabel("Số hồ sơ")
    ax.set_xticks(np.arange(0, canh_phai + 1, 10))
    ax.set_xlim(0, canh_phai)
    ax.set_ylim(bottom=0)
    ax.yaxis.grid(True, alpha=0.25)
    ax.set_axisbelow(True)
    ax.legend()
    fig.savefig(thu_muc / "02_phan_bo_tuoi.png", dpi=200)
    plt.close(fig)
    return thong_ke


def ve_bmi_theo_nhan(X, y, thu_muc):
    """Boxplot chỉ dùng BMI quan sát; báo riêng số và tỷ lệ thiếu theo lớp."""
    if not X.index.equals(y.index) or not y.isin([0, 1]).all():
        raise ValueError("X và y phải khớp index và có nhãn 0/1 hợp lệ.")
    bmi = pd.to_numeric(X["bmi"], errors="raise")
    quan_sat = bmi.dropna().to_numpy(dtype=float)
    if not np.isfinite(quan_sat).all() or (quan_sat < 0).any():
        raise ValueError("BMI quan sát phải hữu hạn và không âm.")
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    nhom, thong_ke = [], []
    for nhan in (0, 1):
        cot = bmi.loc[y.eq(nhan)]
        co_bmi = cot.dropna()
        if co_bmi.empty:
            raise ValueError(f"Lớp {nhan} không có BMI quan sát để vẽ boxplot.")
        nhom.append(co_bmi.to_numpy())
        q1, median, q3 = co_bmi.quantile([0.25, 0.5, 0.75])
        iqr = q3 - q1
        thong_ke.append({
            "stroke": nhan, "tong_ho_so": len(cot), "co_bmi": len(co_bmi),
            "bmi_thieu": int(cot.isna().sum()),
            "ty_le_thieu_phan_tram": float(cot.isna().mean() * 100),
            "min": float(co_bmi.min()), "q1": float(q1), "median": float(median),
            "q3": float(q3), "max": float(co_bmi.max()),
            "so_diem_ngoai_rau_1_5_iqr": int(
                ((co_bmi < q1 - 1.5 * iqr) | (co_bmi > q3 + 1.5 * iqr)).sum()),
        })
    bang = pd.DataFrame(thong_ke)
    bang.to_csv(thu_muc / "03_bmi_theo_nhan.csv", index=False, encoding="utf-8")
    fig, ax = plt.subplots(figsize=(9, 6), layout="constrained")
    labels = [f"Nhãn {r.stroke}\nCó BMI: {r.co_bmi}; thiếu: {r.bmi_thieu}"
              for r in bang.itertuples()]
    box = ax.boxplot(nhom, tick_labels=labels, patch_artist=True, whis=1.5,
                     medianprops={"color": "black", "linewidth": 2},
                     flierprops={"marker": "o", "markersize": 4, "alpha": 0.45})
    for patch, mau in zip(box["boxes"], ["#93B5D3", "#DFA587"]):
        patch.set_facecolor(mau)
    ax.set_title("BMI theo nhãn stroke — tập phát triển\nChỉ dùng BMI quan sát, chưa điền khuyết",
                 fontsize=13, pad=15)
    ax.set_ylabel("BMI (kg/m²)")
    ax.set_ylim(bottom=0)
    ax.yaxis.grid(True, alpha=0.25)
    ax.set_axisbelow(True)
    fig.savefig(thu_muc / "03_bmi_theo_nhan.png", dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5.5), layout="constrained")
    cot = ax.bar(["Nhãn 0", "Nhãn 1"], bang["ty_le_thieu_phan_tram"],
                 color=["#376795", "#B55233"], edgecolor="black", width=0.55)
    cot[1].set_hatch("///")
    ax.bar_label(cot, labels=[f"{r.bmi_thieu}/{r.tong_ho_so}\n({r.ty_le_thieu_phan_tram:.2f}%)"
                              for r in bang.itertuples()], padding=6)
    ax.set_title("Tỷ lệ thiếu BMI trong từng lớp — tập phát triển", fontsize=13, pad=15)
    ax.set_xlabel("Nhãn stroke")
    ax.set_ylabel("Tỷ lệ thiếu BMI (%)")
    ax.set_ylim(0, min(100, float(bang["ty_le_thieu_phan_tram"].max()) + 6))
    ax.yaxis.grid(True, alpha=0.25)
    ax.set_axisbelow(True)
    fig.savefig(thu_muc / "03_bmi_thieu.png", dpi=200)
    plt.close(fig)
    return bang


def ve_tuoi_duong_huyet(X, y, thu_muc):
    """Vẽ toàn bộ mẫu phát triển, không làm tròn hoặc dịch chuyển tọa độ."""
    if not X.index.equals(y.index) or not y.isin([0, 1]).all():
        raise ValueError("X và y phải khớp index và có nhãn hợp lệ.")
    bang = X[["age", "avg_glucose_level"]].apply(pd.to_numeric, errors="raise")
    if (bang.empty or not np.isfinite(bang.to_numpy(dtype=float)).all()
            or (bang < 0).any().any()):
        raise ValueError("Tuổi và đường huyết phải hữu hạn, không thiếu và không âm.")
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 6), layout="constrained")
    thong_ke = []
    for nhan, mau, marker, size, alpha in (
        (0, "#376795", "o", 16, 0.22),
        (1, "#A63C20", "^", 42, 0.90),
    ):
        nhom = bang.loc[y.eq(nhan)]
        ax.scatter(nhom["age"], nhom["avg_glucose_level"],
                   label=f"Nhãn {nhan}: {len(nhom):,} hồ sơ".replace(",", "."),
                   c=mau, marker=marker, s=size, alpha=alpha,
                   edgecolors="black" if nhan == 1 else "none", linewidths=0.35)
        thong_ke.append({"stroke": nhan, "so_ho_so": len(nhom),
                         "trung_vi_tuoi": float(nhom["age"].median()),
                         "trung_vi_avg_glucose_level": float(nhom["avg_glucose_level"].median())})
    ax.set_title(f"Tuổi và đường huyết theo nhãn — tập phát triển (n = {len(y):,})".replace(",", "."),
                 fontsize=13, pad=15)
    ax.set_xlabel("Tuổi (năm)")
    ax.set_ylabel("avg_glucose_level (đơn vị chưa được xác nhận từ nguồn)")
    ax.grid(True, alpha=0.20)
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", framealpha=0.95)
    fig.savefig(thu_muc / "04_tuoi_duong_huyet.png", dpi=200)
    plt.close(fig)
    thong_ke = pd.DataFrame(thong_ke)
    thong_ke.to_csv(thu_muc / "04_tuoi_duong_huyet.csv", index=False, encoding="utf-8")
    return thong_ke


def ve_heatmap_tuong_quan(X, thu_muc):
    """Pearson trên từng cặp đủ dữ liệu, không điền BMI và không đưa nhãn/id vào."""
    cot = ["age", "hypertension", "heart_disease", "avg_glucose_level", "bmi"]
    bang = X[cot].apply(pd.to_numeric, errors="raise")
    if bang.empty or np.isinf(bang.to_numpy(dtype=float)).any():
        raise ValueError("Không tính tương quan từ bảng rỗng hoặc chứa vô cực.")
    corr = bang.corr(method="pearson", min_periods=2)
    co_gia_tri = bang.notna().astype("int64")
    so_cap = co_gia_tri.T @ co_gia_tri
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    corr.to_csv(thu_muc / "05_tuong_quan.csv", encoding="utf-8")
    so_cap.to_csv(thu_muc / "05_so_mau_tung_cap.csv", encoding="utf-8")
    fig, ax = plt.subplots(figsize=(9, 7), layout="constrained")
    cmap = plt.get_cmap("RdBu_r").copy()
    cmap.set_bad("#D9D9D9")
    anh = ax.imshow(np.ma.masked_invalid(corr.to_numpy()), cmap=cmap, vmin=-1, vmax=1)
    ten = ["Tuổi", "Tăng huyết áp", "Bệnh tim", "Đường huyết", "BMI"]
    ax.set_xticks(range(len(cot)), labels=ten, rotation=25, ha="right")
    ax.set_yticks(range(len(cot)), labels=ten)
    for i in range(len(cot)):
        for j in range(len(cot)):
            r = corr.iloc[i, j]
            ax.text(j, i, "NA" if pd.isna(r) else f"{r:.2f}", ha="center", va="center",
                    color="white" if pd.notna(r) and abs(r) > 0.6 else "black", fontsize=12)
    ax.set_title("Tương quan Pearson — tập phát triển\nTính trên từng cặp đủ dữ liệu, chưa điền BMI",
                 fontsize=13, pad=16)
    fig.colorbar(anh, ax=ax, label="Hệ số tương quan r", shrink=0.8)
    fig.savefig(thu_muc / "05_heatmap_tuong_quan.png", dpi=200)
    plt.close(fig)
    return corr, so_cap


def ve_ecdf_duong_huyet(X, y, thu_muc):
    """ECDF(x) là tỷ lệ hồ sơ có glucose <= x trong từng lớp, xử lý gộp ties."""
    if not X.index.equals(y.index) or not y.isin([0, 1]).all():
        raise ValueError("X và y phải khớp index và có nhãn hợp lệ.")
    glucose = pd.to_numeric(X["avg_glucose_level"], errors="raise")
    if glucose.empty or not np.isfinite(glucose.to_numpy(dtype=float)).all():
        raise ValueError("Đường huyết phải có dữ liệu hữu hạn và không thiếu.")
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 6), layout="constrained")
    cac_bang, tom_tat = [], []
    trai, phai = float(glucose.min()), float(glucose.max())
    for nhan, mau, net in ((0, "#376795", "-"), (1, "#A63C20", "--")):
        gia_tri = glucose.loc[y.eq(nhan)].to_numpy()
        if len(gia_tri) == 0:
            raise ValueError(f"Không có mẫu lớp {nhan} để tính ECDF.")
        muc, dem = np.unique(gia_tri, return_counts=True)
        tich_luy = np.cumsum(dem)
        ty_le = tich_luy / len(gia_tri) * 100
        ax.step(np.r_[trai, muc, phai], np.r_[0., ty_le, 100.], where="post",
                color=mau, linestyle=net, linewidth=2,
                label=f"Nhãn {nhan}: {len(gia_tri):,} hồ sơ".replace(",", "."))
        cac_bang.append(pd.DataFrame({
            "stroke": nhan, "avg_glucose_level": muc,
            "so_ho_so_tai_muc": dem, "so_ho_so_tich_luy": tich_luy,
            "ty_le_tich_luy_phan_tram": ty_le,
        }))
        tom_tat.append({"stroke": nhan, "so_ho_so": len(gia_tri),
                        "q1": float(np.quantile(gia_tri, 0.25)),
                        "median": float(np.median(gia_tri)),
                        "q3": float(np.quantile(gia_tri, 0.75))})
    ax.set_title("Phân phối tích lũy đường huyết theo nhãn — tập phát triển", fontsize=13, pad=15)
    ax.set_xlabel("avg_glucose_level (đơn vị chưa được xác nhận từ nguồn)")
    ax.set_ylabel("Tỷ lệ hồ sơ có giá trị ≤ mức trên trục ngang (%)")
    ax.set_ylim(0, 101)
    ax.set_yticks(range(0, 101, 10))
    ax.grid(True, alpha=0.25)
    ax.set_axisbelow(True)
    ax.legend(loc="lower right")
    fig.savefig(thu_muc / "06_ecdf_duong_huyet.png", dpi=200)
    plt.close(fig)
    pd.concat(cac_bang, ignore_index=True).to_csv(
        thu_muc / "06_ecdf_duong_huyet.csv", index=False, encoding="utf-8")
    tom_tat = pd.DataFrame(tom_tat)
    tom_tat.to_csv(thu_muc / "06_tom_tat_duong_huyet.csv", index=False, encoding="utf-8")
    return tom_tat


def thong_ke_phan_loai(X, y, cot, cac_muc):
    """Mẫu số tỷ lệ nhãn 1 là tổng mẫu của từng nhóm, không phải cả tập."""
    if not X.index.equals(y.index) or not y.isin([0, 1]).all():
        raise ValueError("X và y phải khớp index và có nhãn hợp lệ.")
    if not X[cot].isin(cac_muc).all():
        raise ValueError(f"Cột {cot} có giá trị thiếu hoặc ngoài danh sách nhóm.")
    dem = pd.crosstab(X[cot], y).reindex(index=cac_muc, columns=[0, 1], fill_value=0)
    bang = pd.DataFrame({
        "cot": cot, "nhom": cac_muc,
        "stroke_0": dem[0].to_numpy(), "stroke_1": dem[1].to_numpy(),
    })
    bang["tong_ho_so"] = bang["stroke_0"] + bang["stroke_1"]
    bang["ty_le_nhan_1_phan_tram"] = (
        bang["stroke_1"] / bang["tong_ho_so"].replace(0, np.nan) * 100
    )
    return bang


def ve_cac_cot_phan_loai(X, y, thu_muc):
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    cac_bang = []
    for cot, cac_muc in MaHoaDacTrung.MUC_PHAN_LOAI.items():
        bang = thong_ke_phan_loai(X, y, cot, cac_muc)
        cac_bang.append(bang)
        vi_tri = np.arange(len(cac_muc))
        labels = [f"{r.nhom}\nn={r.tong_ho_so}" for r in bang.itertuples()]
        fig, axes = plt.subplots(1, 2, figsize=(13, 6), layout="constrained")
        axes[0].bar(vi_tri, bang["stroke_0"], color="#376795", label="Nhãn 0")
        axes[0].bar(vi_tri, bang["stroke_1"], bottom=bang["stroke_0"],
                    color="#B55233", hatch="///", label="Nhãn 1")
        axes[0].set_title("Số hồ sơ theo nhóm và nhãn")
        axes[0].set_ylabel("Số hồ sơ")
        axes[0].legend()
        for i, r in enumerate(bang.itertuples()):
            if r.tong_ho_so > 0:
                axes[1].bar(i, r.ty_le_nhan_1_phan_tram, color="#B55233", edgecolor="black")
                axes[1].annotate(f"{r.stroke_1}/{r.tong_ho_so}\n{r.ty_le_nhan_1_phan_tram:.2f}%",
                                  (i, r.ty_le_nhan_1_phan_tram),
                                  xytext=(0, 5), textcoords="offset points", ha="center", fontsize=9)
            else:
                axes[1].text(i, 1, "Không có mẫu", ha="center", fontsize=9)
        axes[1].set_title("Tỷ lệ nhãn 1 trong từng nhóm")
        axes[1].set_ylabel("Số hồ sơ nhãn 1 / tổng nhóm (%)")
        axes[1].set_ylim(0, min(110, max(10, bang["ty_le_nhan_1_phan_tram"].max() + 8)))
        for ax in axes:
            ax.set_xticks(vi_tri, labels=labels, rotation=18, ha="right")
            ax.yaxis.grid(True, alpha=0.25)
            ax.set_axisbelow(True)
        fig.suptitle(f"{cot} — tập phát triển\nTỷ lệ quan sát; nhóm ít mẫu không đủ để kết luận chắc chắn",
                     fontsize=13)
        fig.savefig(thu_muc / f"07_{cot}.png", dpi=200)
        plt.close(fig)
    tong_hop = pd.concat(cac_bang, ignore_index=True)
    tong_hop.to_csv(thu_muc / "07_phan_loai.csv", index=False, encoding="utf-8")
    return tong_hop


if __name__ == "__main__":
    X, y, metadata = nap_tap_phat_trien()
    bang = ve_phan_bo_nhan(y, THU_MUC_KET_QUA)
    metadata["label_counts"] = {str(int(r.stroke)): int(r.so_luong)
                                 for r in bang.itertuples()}
    metadata["purpose"] = "descriptive_eda_not_model_performance"
    (THU_MUC_KET_QUA / "01_metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print("EDA trên tập phát triển, không phân tích test cuối.")
    print(bang.to_string(index=False))
    print("Ảnh:", THU_MUC_KET_QUA / "01_phan_bo_nhan.png")
    print("Bảng số liệu:", THU_MUC_KET_QUA / "01_phan_bo_nhan.csv")
    print("Metadata:", THU_MUC_KET_QUA / "01_metadata.json")
    thong_ke_tuoi = ve_phan_bo_tuoi(X, THU_MUC_KET_QUA)
    metadata_tuoi = {
        **metadata, "column": "age", "unit": "years", "bin_width_years": 5,
        "bin_rule": "left_closed_right_open_except_final_bin_right_closed",
        "age_statistics": thong_ke_tuoi,
        "note": "Thống kê mô tả tuổi, không phải nguy cơ đột quỵ theo tuổi.",
    }
    (THU_MUC_KET_QUA / "02_metadata.json").write_text(
        json.dumps(metadata_tuoi, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print("\nThống kê tuổi trên tập phát triển:")
    print(pd.Series(thong_ke_tuoi).to_string())
    print("Ảnh:", THU_MUC_KET_QUA / "02_phan_bo_tuoi.png")
    print("Bảng số liệu:", THU_MUC_KET_QUA / "02_phan_bo_tuoi.csv")
    bang_bmi = ve_bmi_theo_nhan(X, y, THU_MUC_KET_QUA)
    (THU_MUC_KET_QUA / "03_metadata.json").write_text(
        json.dumps({**metadata, "column": "bmi", "unit": "kg/m2",
                    "imputed": False, "boxplot_whis": 1.5,
                    "missing_denominator": "all_development_rows_within_each_stroke_class",
                    "note": "Boxplot loại ô thiếu chỉ để vẽ; không xóa dòng CSV. Điểm ngoài râu không tự là lỗi."},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print("\nBMI theo nhãn trên tập phát triển:")
    print(bang_bmi.to_string(index=False))
    print("Ảnh:", THU_MUC_KET_QUA / "03_bmi_theo_nhan.png")
    print("Ảnh thiếu BMI:", THU_MUC_KET_QUA / "03_bmi_thieu.png")
    bang_scatter = ve_tuoi_duong_huyet(X, y, THU_MUC_KET_QUA)
    (THU_MUC_KET_QUA / "04_metadata.json").write_text(
        json.dumps({**metadata, "columns": ["age", "avg_glucose_level"],
                    "units": {"age": "years", "avg_glucose_level": "unconfirmed"},
                    "n_points": len(y), "sampling": "none", "jitter": False,
                    "draw_order": [0, 1], "note": "Điểm có thể chồng lấn; không suy ra hiệu năng mô hình hoặc quan hệ nhân quả."},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print("\nTuổi và đường huyết theo nhãn:")
    print(bang_scatter.to_string(index=False))
    print("Ảnh:", THU_MUC_KET_QUA / "04_tuoi_duong_huyet.png")
    corr, so_cap = ve_heatmap_tuong_quan(X, THU_MUC_KET_QUA)
    (THU_MUC_KET_QUA / "05_metadata.json").write_text(
        json.dumps({**metadata, "columns": corr.columns.tolist(), "method": "pearson",
                    "missing_strategy": "pairwise_complete_observations", "imputed": False,
                    "target_included": False, "id_included": False,
                    "pair_counts_file": "05_so_mau_tung_cap.csv",
                    "note": "Chỉ mô tả quan hệ tuyến tính; không chứng minh nhân quả hoặc hiệu năng phân loại."},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print("\nTương quan Pearson giữa các đầu vào số:")
    print(corr.round(4).to_string())
    print("Số mẫu cho cặp age/bmi:", int(so_cap.loc["age", "bmi"]))
    print("Ảnh:", THU_MUC_KET_QUA / "05_heatmap_tuong_quan.png")
    tom_tat_ecdf = ve_ecdf_duong_huyet(X, y, THU_MUC_KET_QUA)
    (THU_MUC_KET_QUA / "06_metadata.json").write_text(
        json.dumps({**metadata, "column": "avg_glucose_level", "unit": "unconfirmed",
                    "ecdf_definition": "within_class_count(value <= x) / class_count",
                    "ties": "group_equal_values_before_cumsum",
                    "normalization": "separate_100_percent_within_each_stroke_class",
                    "note": "Phân phối đặc trưng trong từng lớp, không phải xác suất stroke theo glucose."},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print("\nPhân vị đường huyết theo nhãn (ECDF):")
    print(tom_tat_ecdf.to_string(index=False))
    print("Ảnh:", THU_MUC_KET_QUA / "06_ecdf_duong_huyet.png")
    phan_loai = ve_cac_cot_phan_loai(X, y, THU_MUC_KET_QUA)
    (THU_MUC_KET_QUA / "07_metadata.json").write_text(
        json.dumps({**metadata, "columns": list(MaHoaDacTrung.MUC_PHAN_LOAI),
                    "categories_source": "declared_DATA_DICTIONARY_schema",
                    "rate_denominator": "all_development_rows_within_category",
                    "zero_sample_rate": None,
                    "note": "Không điều chỉnh yếu tố gây nhiễu; không coi tỷ lệ nhóm ít mẫu là kết luận về nguy cơ hoặc hiệu năng."},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print("\nThống kê 5 cột phân loại:")
    print(phan_loai.to_string(index=False))
    print("Bảng:", THU_MUC_KET_QUA / "07_phan_loai.csv")
