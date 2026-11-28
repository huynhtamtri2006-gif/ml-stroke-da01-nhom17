"""Tiền xử lý từng bước: điền BMI và mã hóa; chưa chuẩn hóa."""

import numpy as np
import pandas as pd
from sklearn.preprocessing import OneHotEncoder

from data.nap import DAC_TRUNG


class DienKhuyetBMI:
    """Chỉ biến đổi cột bmi; chưa mã hóa hay chuẩn hóa các đặc trưng.

    Mỗi lượt chia phải tạo một đối tượng mới và fit trên train của lượt đó.
    Validation/test chỉ được transform bằng đối tượng đã fit.
    """

    def __init__(self):
        self.trung_vi_ = None

    @staticmethod
    def _lay_bmi(X):
        if not isinstance(X, pd.DataFrame) or "bmi" not in X.columns:
            raise ValueError("Đầu vào phải là DataFrame có cột bmi.")
        if not X.columns.is_unique:
            raise ValueError("Tên cột đầu vào không được trùng.")
        # Lỗi văn bản không phải ô thiếu: báo lỗi, không âm thầm chuyển thành NaN.
        bmi = pd.to_numeric(X["bmi"], errors="raise")
        co_gia_tri = bmi.dropna().to_numpy(dtype=float)
        if not np.isfinite(co_gia_tri).all() or (co_gia_tri < 0).any():
            raise ValueError("BMI không thiếu phải hữu hạn và không âm.")
        return bmi

    def fit(self, X_train):
        """Học và lưu trung vị; không thay đổi bảng train đầu vào."""
        self.trung_vi_ = None
        bmi = self._lay_bmi(X_train)
        if bmi.notna().sum() == 0:
            raise ValueError("Train không có BMI hợp lệ để tính trung vị.")
        self.trung_vi_ = float(bmi.median())
        return self

    def transform(self, X):
        """Điền thiếu bằng trung vị đã lưu, tuyệt đối không tính lại."""
        if self.trung_vi_ is None:
            raise RuntimeError("Cần fit trên train trước khi transform.")
        bmi = self._lay_bmi(X)
        ket_qua = X.copy()
        ket_qua["bmi"] = bmi.fillna(self.trung_vi_)
        return ket_qua


class MaHoaDacTrung:
    """One-hot theo các mức khai báo từ DATA_DICTIONARY.md.

    Schema cố định, không dò mức từ validation/test. Giữ đủ cột one-hot;
    các cột phụ thuộc tuyến tính cần được xử lý khi triển khai PCA/LDA.
    """

    MUC_PHAN_LOAI = {
        "gender": ["Female", "Male", "Other"],
        "ever_married": ["No", "Yes"],
        "work_type": ["Govt_job", "Never_worked", "Private", "Self-employed", "children"],
        "Residence_type": ["Rural", "Urban"],
        "smoking_status": ["Unknown", "formerly smoked", "never smoked", "smokes"],
    }
    COT_SO = ["age", "hypertension", "heart_disease", "avg_glucose_level", "bmi"]

    def __init__(self):
        self.encoder_ = None
        self.feature_names_ = None

    def _kiem_tra(self, X):
        if (not isinstance(X, pd.DataFrame) or not X.columns.is_unique
                or set(X.columns) != set(DAC_TRUNG)):
            raise ValueError("Cần đúng 10 đặc trưng, không chứa id hoặc stroke.")
        for cot, muc in self.MUC_PHAN_LOAI.items():
            if not X[cot].isin(muc).all():
                raise ValueError(f"Cột {cot} có giá trị thiếu hoặc ngoài schema đã khai báo.")
        so = X[self.COT_SO].apply(pd.to_numeric, errors="raise").astype(float)
        if not np.isfinite(so.to_numpy()).all():
            raise ValueError("Các cột số phải hữu hạn; cần điền BMI trước khi mã hóa.")
        if not so[["hypertension", "heart_disease"]].isin([0, 1]).all().all():
            raise ValueError("hypertension và heart_disease phải là 0 hoặc 1.")
        return so

    def fit(self, X_train):
        self.encoder_ = None
        self.feature_names_ = None
        self._kiem_tra(X_train)
        cot = list(self.MUC_PHAN_LOAI)
        encoder = OneHotEncoder(
            categories=list(self.MUC_PHAN_LOAI.values()),
            handle_unknown="error", sparse_output=False, dtype=float,
        )
        encoder.fit(X_train[cot])
        self.feature_names_ = self.COT_SO + encoder.get_feature_names_out(cot).tolist()
        self.encoder_ = encoder
        return self

    def transform(self, X):
        if self.encoder_ is None:
            raise RuntimeError("Cần fit bộ mã hóa trên train trước khi transform.")
        so = self._kiem_tra(X)
        one_hot = self.encoder_.transform(X[list(self.MUC_PHAN_LOAI)])
        return pd.DataFrame(
            np.column_stack([so.to_numpy(), one_hot]),
            columns=self.feature_names_, index=X.index,
        )


if __name__ == "__main__":
    # Ví dụ nhỏ để hiểu nguyên lý; không phải dữ liệu hay kết quả thực nghiệm.
    train = pd.DataFrame({"bmi": [20.0, 30.0, None]})
    validation = pd.DataFrame({"bmi": [100.0, None]})
    bo_dien = DienKhuyetBMI().fit(train)
    print("VÍ DỤ MINH HỌA, không phải CSV Stroke.")
    print("Trung vị học từ train:", bo_dien.trung_vi_)
    print("BMI train sau điền:", bo_dien.transform(train)["bmi"].tolist())
    print("BMI validation sau điền:", bo_dien.transform(validation)["bmi"].tolist())
    print("Trung vị sau transform vẫn là:", bo_dien.trung_vi_)
    print("\nVÍ DỤ ONE-HOT, không phải CSV Stroke.")
    mau_train = pd.DataFrame({
        "gender": ["Female"], "age": [50.0], "hypertension": [0],
        "heart_disease": [1], "ever_married": ["Yes"], "work_type": ["Private"],
        "Residence_type": ["Urban"], "avg_glucose_level": [100.0],
        "bmi": [25.0], "smoking_status": ["never smoked"],
    })
    mau_validation = mau_train.copy()
    mau_validation["gender"] = "Other"
    mau_validation["smoking_status"] = "Unknown"
    ma_hoa = MaHoaDacTrung().fit(mau_train)
    Z = ma_hoa.transform(mau_validation)
    print("Số cột sau mã hóa:", Z.shape[1])
    print("gender_Other:", Z["gender_Other"].iloc[0])
    print("smoking_status_Unknown:", Z["smoking_status_Unknown"].iloc[0])
