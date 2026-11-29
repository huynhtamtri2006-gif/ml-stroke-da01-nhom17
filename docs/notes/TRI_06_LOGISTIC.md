# Logistic NumPy và đối chiếu thuật toán

Ngày: 29/11/2026. Phân công theo kế hoạch: Cao Minh Luân (DA01-008/010).
Triển khai trong phiên làm việc của Trí; AI viết mã ban đầu và kiểm thử.
Chưa có bằng chứng Luân thực hiện phần mã này.

## Đã có

- `models/logistic.py`: sigmoid ổn định, weighted BCE, L2 không phạt bias,
  gradient và full-batch gradient descent có giảm bước Armijo.
- Chuẩn hóa weighted BCE bằng tổng trọng số; balanced tính từ nhãn train.
- Mô hình trả hai cột xác suất theo lớp `[0, 1]`; cảnh báo khi chưa hội tụ.
- `models/doi_chieu.py`: khớp objective với sklearn lbfgs bằng
  `C = 1/(l2*sum(s))`, cùng xử lý bias và class weights.

## Bằng chứng đã quan sát

Trí gửi ảnh chạy ví dụ: 215 bước, hội tụ True, loss 0.415078, nhãn `[0 0 1]`.
Ảnh kiểm thử của Trí cho thấy 8 kiểm thử Logistic đều OK, gồm sai phân hữu hạn.

AI chạy đối chiếu sáu cấu hình trên dữ liệu tổng hợp, seed 20262027,
240 mẫu train và 80 mẫu so xác suất. Cả sáu đạt MAE < 0.001;
MAE quan sát khoảng 7.7e-9 đến 1.3e-8 trong môi trường này.
Báo cáo: [doi_chieu_logistic.json](../../results/validation/doi_chieu_logistic.json).
Trí sau đó gửi ảnh trực tiếp chạy đối chiếu: cả sáu cấu hình True và hai kiểm
thử đối chiếu đều OK.

Đối chiếu này kiểm tra hai cách triển khai, không đánh giá khả năng dự đoán
đột quỵ. Chưa chạy CV/test cuối, chưa chọn ngưỡng hoặc hiệu chuẩn và chưa nối
mô hình vào API. Chưa đánh dấu nghiệm thu task.

## Bổ sung demo huấn luyện CSV Stroke

AI thêm `models/huan_luyen_thu.py` và chạy thành công: train 3270, validation 818,
test cuối sử dụng 0; 21 đặc trưng, trung vị BMI train 28.1. Logistic balanced,
L2=0.1 hội tụ sau 441 bước, loss từ 0.693147 xuống khoảng 0.545572. Cấu hình
này cố định để kiểm tra tích hợp, chưa được tuning.

Validation ở ngưỡng 0.5: TN=573, FP=205, FN=9, TP=31. Chỉ là một lượt chia
trong tập phát triển, không dùng để kết luận mô hình tốt nhất hoặc hiệu năng
test cuối. Báo cáo: [logistic_demo.json](../../results/training/logistic_demo.json).
Trí đã gửi ảnh chạy demo CSV khớp các số trên và hai kiểm thử huấn luyện đều OK.

## Bổ sung lưu/nạp demo

AI thêm `models/luu_mo_hinh.py`, lưu gói có bộ tiền xử lý và Logistic đã fit,
manifest, chỉ số train kèm hash. Lần chạy của AI so trên 818 mẫu validation:
xác suất trước/sau giống hệt, sai lệch lớn nhất 0.0, không dùng test cuối.
Báo cáo: `results/validation/luu_nap_logistic.json`. API vẫn chưa nối mô hình.
Chưa ghi nhận Trí trực tiếp chạy phần lưu/nạp ở thời điểm viết phần bổ sung này.
