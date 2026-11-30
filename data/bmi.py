"""Bốn phương án BMI của DA01-021; mọi thống kê chỉ học từ train."""

import numpy as np
import pandas as pd

from data.tien_xu_ly import (DienKhuyetBMI, MaHoaDacTrung, ChuanHoaCotSo, BoTienXuLy)

PHUONG_AN_BMI = ("drop_rows", "median", "age_group", "median_indicator")
MOC_TUOI = (18., 40., 60.)


def mat_na_giu_mau(X, phuong_an):
    """Trả mask rõ ràng để runner lọc cả X/y/indices, không tự bỏ dòng trong transform."""
    if phuong_an not in PHUONG_AN_BMI:
        raise ValueError("Phương án BMI không được hỗ trợ.")
    bmi = DienKhuyetBMI._lay_bmi(X)
    return bmi.notna() if phuong_an == "drop_rows" else pd.Series(True, index=X.index)


class DienBMI:
    """Nhóm tuổi cố định [0,18), [18,40), [40,60), [60,+inf).

    Nhóm không có BMI quan sát trên train dùng trung vị toàn train. Không nhận y.
    Chế độ drop_rows từ chối mẫu thiếu, yêu cầu runner lọc mask trước khi fit/transform.
    """

    def __init__(self, phuong_an="median"):
        if phuong_an not in PHUONG_AN_BMI:
            raise ValueError("Phương án BMI không được hỗ trợ.")
        self.phuong_an = phuong_an
        self._reset()

    def _reset(self):
        self.trung_vi_ = None
        self.trung_vi_nhom_ = None
        self.so_bmi_quan_sat_nhom_ = None

    @staticmethod
    def _nhom_tuoi(X):
        if "age" not in X.columns:
            raise ValueError("Điền BMI theo tuổi cần cột age.")
        age = pd.to_numeric(X["age"], errors="raise").to_numpy(dtype=float)
        if not np.isfinite(age).all() or (age < 0).any():
            raise ValueError("Tuổi phải hữu hạn và không âm.")
        return pd.Series(np.searchsorted(MOC_TUOI, age, side="right"), index=X.index)

    def fit(self, X_train):
        self._reset()
        if self.phuong_an not in PHUONG_AN_BMI:
            raise ValueError("Phương án BMI không được hỗ trợ.")
        bmi = DienKhuyetBMI._lay_bmi(X_train)
        if not bmi.notna().any():
            raise ValueError("Train không có BMI quan sát được.")
        if self.phuong_an == "drop_rows" and bmi.isna().any():
            raise ValueError("drop_rows: cần lọc X/y/chỉ số bằng mask trước khi fit.")
        median = float(bmi.median())
        medians, counts = {}, {}
        if self.phuong_an == "age_group":
            groups = self._nhom_tuoi(X_train)
            for group in range(len(MOC_TUOI) + 1):
                observed = bmi[(groups == group) & bmi.notna()]
                counts[group] = int(observed.size)
                medians[group] = float(observed.median()) if observed.size else median
        self.trung_vi_, self.trung_vi_nhom_, self.so_bmi_quan_sat_nhom_ = median, medians, counts
        return self

    def transform(self, X):
        if self.trung_vi_ is None:
            raise RuntimeError("Cần fit BMI trên train trước khi transform.")
        bmi = DienKhuyetBMI._lay_bmi(X)
        if self.phuong_an == "drop_rows" and bmi.isna().any():
            raise ValueError("drop_rows: cần lọc X/y/chỉ số bằng mask trước khi transform.")
        out = X.copy()
        if self.phuong_an == "age_group":
            fill = self._nhom_tuoi(X).map(self.trung_vi_nhom_)
            out["bmi"] = bmi.fillna(fill)
        else:
            out["bmi"] = bmi.fillna(self.trung_vi_)
        return out


class BoTienXuLyBMI:
    """Chuỗi BMI -> one-hot -> chuẩn hóa; cờ thiếu thêm sau chuẩn hóa khi cần.

    Ba phương án đầu có 21 đặc trưng; median_indicator có thêm bmi_missing (0/1).
    Không thay đổi BoTienXuLy hiện có hoặc các kết quả DA01-020 đã khóa.
    """

    def __init__(self, phuong_an="median"):
        if phuong_an not in PHUONG_AN_BMI:
            raise ValueError("Phương án BMI không được hỗ trợ.")
        self.phuong_an = phuong_an
        self._reset()

    def _reset(self):
        self.bmi_ = self.ma_hoa_ = self.chuan_hoa_ = self.feature_names_ = None

    def fit(self, X_train):
        self._reset()
        BoTienXuLy._kiem_tra_dau_vao(X_train)
        bmi = DienBMI(self.phuong_an).fit(X_train)
        filled = bmi.transform(X_train)
        encoder = MaHoaDacTrung().fit(filled)
        scaler = ChuanHoaCotSo().fit(encoder.transform(filled))
        names = scaler.feature_names_.copy()
        if self.phuong_an == "median_indicator":
            names.append("bmi_missing")
        self.bmi_, self.ma_hoa_, self.chuan_hoa_, self.feature_names_ = bmi, encoder, scaler, names
        return self

    def transform(self, X):
        if self.chuan_hoa_ is None:
            raise RuntimeError("Cần fit chuỗi BMI trên train trước khi transform.")
        BoTienXuLy._kiem_tra_dau_vao(X)
        missing = DienKhuyetBMI._lay_bmi(X).isna().astype(float)
        out = self.chuan_hoa_.transform(self.ma_hoa_.transform(self.bmi_.transform(X)))
        if self.phuong_an == "median_indicator":
            out["bmi_missing"] = missing
        return out.loc[:, self.feature_names_]


if __name__ == "__main__":
    train = pd.DataFrame({"age": [10., 20., 30., 50., 70., 80.],
                          "bmi": [20., 30., None, 40., None, 50.]})
    validation = pd.DataFrame({"age": [12., 30., 45., 75.], "bmi": [None]*4})
    print("VÍ DỤ CÁC PHƯƠNG ÁN BMI; chưa chạy thực nghiệm CSV Stroke.")
    for method in PHUONG_AN_BMI:
        keep = mat_na_giu_mau(train, method)
        imputer = DienBMI(method).fit(train.loc[keep])
        print(f"{method}: giữ {int(keep.sum())}/{len(train)} mẫu train; trung vị train={imputer.trung_vi_}")
        if method != "drop_rows":
            print("  BMI validation sau điền:", imputer.transform(validation).bmi.tolist())
        else:
            print("  Cần lọc evaluation rõ ràng, không so với phương án khác trên quần thể khác mà giấu số mẫu.")
    print("median_indicator thêm cờ 0/1 từ BMI thiếu trước điền, không chuẩn hóa cờ.")
