# DA01-023 — Demo khám phá ngưỡng

```powershell
.\.venv\Scripts\python.exe -X utf8 -m analysis.nguong
```

Chỉ fit offline trên train demo thuộc development. Train 3270 / validation
818; test cuối được sử dụng 0, giữ riêng 1022. Không phải kết quả 25-fold CV.
Classifier Logistic NumPy balanced đủ 21 đặc trưng, L2=.1 đặt trước, BMI trung
vị train, chưa hiệu chuẩn. PCA 2D/LDA 1D (ridge 1e-6) chỉ làm hình minh họa,
cùng tiền xử lý và cùng train; không dùng tọa độ chiếu làm score.

- `pipeline.json`: tham số số học để inference/chiếu hồ sơ mới; không có pickle.
- `validation.csv`: 818 mẫu, mã vị trí dòng từ 0 / nhãn thật / score / PC1/PC2/LD1.
- `nguong.json`: phân hoạch, hash nguồn/holdout/hiện vật, cấu hình/phạm vi,
  metrics ngưỡng .5 và sai lệch roundtrip.
- Từ bản tích hợp cục bộ DA01-025, metadata là schema 2 và có thêm
  `preprocessor.joblib`: đối tượng BoTienXuLy gốc đã fit. Loader dùng trực tiếp
  transform gốc, không tự viết lại one-hot/scaling từ JSON; Logistic/PCA/LDA
  cũng gọi các lớp gốc sau khôi phục tham số số học. Đối chiếu phiên bản và hash
  trước nạp joblib từ thư mục nhóm kiểm soát, không nhận upload hoặc nạp file
  không tin cậy. File joblib không có trong whitelist download API.

Giữ nguyên `pipeline.json` và `validation.csv` của DA01-023 (không đổi byte),
thêm bộ tiền xử lý gốc và cập nhật metadata; score/tọa độ vẫn giữ nguyên, lỗi
roundtrip 0.0. Nếu gặp hiện vật schema 1 ở bản tích hợp này, sinh lại bằng lệnh
trên; không âm thầm quay lại công thức preprocessing sao chép.

Ở ngưỡng .5: TN=573, FP=205, FN=9, TP=31. Sai lệch tham số JSON so với
pipeline gốc: 0.0. Loader đối chiếu nhãn/chỉ số/score/tọa độ, không fit lại.
Khám phá ngưỡng qua `/nguong-canh-bao`; toàn bộ 818 điểm tính metrics và hiện
trên cả hai hình. Ngưỡng tương tác không được ghi lại, chưa tối ưu. Tăng ngưỡng
không làm tăng số cảnh báo; AUC/AP không đổi khi score giữ nguyên.

Điểm giả định không có nhãn không vào metrics, không lưu vào file; API chỉ
inference. Cảnh báo là nhãn phân loại ở ngưỡng đang thử, không phải chẩn đoán
hoặc nguy cơ đột quỵ theo thời gian. Score chưa hiệu chuẩn.

AI hỗ trợ mã/kiểm thử/tài liệu, chạy toàn bộ 158 kiểm thử OK. Trí phụ trách
kiểm tra/nghiệm thu; đã gửi ảnh desktop/768, ngưỡng .5/1, chọn cùng hồ sơ,
điểm mới/BMI thiếu và phục hồi tải lại sau request lỗi. Chưa có ảnh nhãn trục
sau cập nhật, ngưỡng 0 hoặc UI đúng lúc offline; kiểm thử API đã kiểm tra
ngưỡng 0. Chi tiết `docs/notes/DA01_023_NGUONG_CANH_BAO.md`.
