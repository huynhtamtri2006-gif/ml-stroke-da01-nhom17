"""Đọc CSV và tách đặc trưng/nhãn; chưa chia tập hoặc học tiền xử lý."""

from pathlib import Path

import pandas as pd


DUONG_DAN_CSV = (
    Path(__file__).resolve().parent / "raw" / "healthcare-dataset-stroke-data.csv"
)
DAC_TRUNG = [
    "gender", "age", "hypertension", "heart_disease", "ever_married",
    "work_type", "Residence_type", "avg_glucose_level", "bmi", "smoking_status",
]


def nap_du_lieu(duong_dan=DUONG_DAN_CSV):
    """Trả về X (10 cột gốc) và y (stroke), giữ BMI thiếu và Unknown.

    Đây là bộ nạp ban đầu: kiểm tra cấu trúc và nhãn, chưa thay thế
    toàn bộ kiểm tra chất lượng dữ liệu trong kiem_ke.py.
    """
    duong_dan = Path(duong_dan)
    if not duong_dan.is_file():
        raise FileNotFoundError(f"Không tìm thấy CSV: {duong_dan}")

    bang = pd.read_csv(duong_dan, encoding="utf-8-sig")
    cot_can_co = {"id", "stroke", *DAC_TRUNG}
    if len(bang.columns) != 12 or set(bang.columns) != cot_can_co:
        raise ValueError("CSV phải có đúng 12 cột của Stroke Prediction Dataset.")
    if bang.empty:
        raise ValueError("CSV không có hồ sơ dữ liệu.")
    if not bang["stroke"].isin([0, 1]).all():
        raise ValueError("Nhãn stroke phải là 0 hoặc 1, không được thiếu.")

    X = bang.loc[:, DAC_TRUNG].copy()
    y = bang["stroke"].astype("int64").copy()
    return X, y


if __name__ == "__main__":
    X, y = nap_du_lieu()
    print("Kích thước X:", X.shape)
    print("Kích thước y:", y.shape)
    print("Các cột đầu vào:", ", ".join(X.columns))
    print("Số mẫu từng nhãn:", y.value_counts().sort_index().to_dict())
    print("BMI thiếu:", int(X["bmi"].isna().sum()))
    print("Unknown hút thuốc:", int(X["smoking_status"].eq("Unknown").sum()))
