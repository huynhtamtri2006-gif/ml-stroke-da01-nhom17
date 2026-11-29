"""Hồ sơ đầu vào dự đoán; chỉ kiểm tra dữ liệu, không fit hay dự đoán."""

from typing import Annotated, Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field

from data.nap import DAC_TRUNG


SoKhongAm = Annotated[float, Field(ge=0, allow_inf_nan=False)]
NhiPhan = Annotated[int, Field(ge=0, le=1)]


class HoSoDuDoan(BaseModel):
    """Đúng 10 đặc trưng gốc; BMI thiếu phải truyền null rõ ràng."""

    model_config = ConfigDict(extra="forbid", strict=True)

    gender: Literal["Female", "Male", "Other"]
    age: SoKhongAm
    hypertension: NhiPhan
    heart_disease: NhiPhan
    ever_married: Literal["No", "Yes"]
    work_type: Literal["Govt_job", "Never_worked", "Private", "Self-employed", "children"]
    Residence_type: Literal["Rural", "Urban"]
    avg_glucose_level: SoKhongAm
    bmi: SoKhongAm | None
    smoking_status: Literal["Unknown", "formerly smoked", "never smoked", "smokes"]

    def thanh_bang(self):
        """Giữ thứ tự cột bộ tiền xử lý; null BMI trở thành NaN."""
        bang = pd.DataFrame([self.model_dump()], columns=DAC_TRUNG)
        bang["bmi"] = bang["bmi"].astype(float)
        return bang


if __name__ == "__main__":
    ho_so = HoSoDuDoan(
        gender="Female", age=49, hypertension=0, heart_disease=0,
        ever_married="Yes", work_type="Private", Residence_type="Urban",
        avg_glucose_level=112.31, bmi=None, smoking_status="Unknown",
    )
    print("HỒ SƠ MINH HỌA, chưa dự đoán bằng mô hình.")
    print(ho_so.thanh_bang().to_string(index=False))
    print("Kích thước:", ho_so.thanh_bang().shape)
