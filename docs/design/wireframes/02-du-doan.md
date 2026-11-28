# Phác thảo màn hình 2 — Dự đoán

- Người phụ trách: Huỳnh Tâm Trí

- Nhiệm vụ: DA01-003

- Ngày thực hiện: 28/11/2026

- Trạng thái: Thiết kế dự thảo, chưa lập trình.

## 1. Mục đích

Cho phép nhập hồ sơ hoặc chọn mẫu train, chọn cấu hình

mô hình đã huấn luyện và xem kết quả dự đoán.

## 2. Bố cục

- Thanh điều hướng chung của ứng dụng.

- Khu vực nhập hồ sơ hoặc chọn mẫu train.

- Khu vực chọn mô hình và cấu hình.

- Nút Dự đoán.

- Khu vực kết quả và so sánh mô hình.

- Thông báo trạng thái hoặc lỗi.

## 3. Dữ liệu đầu vào

Nhập đủ 10 đặc trưng:

- gender

- age

- hypertension

- heart_disease

- ever_married

- work_type

- Residence_type

- avg_glucose_level

- bmi

- smoking_status

Không nhập id hoặc stroke làm đặc trưng.

Các trường phân loại dùng danh sách lựa chọn.

BMI có thể để trống nếu bộ tiền xử lý hỗ trợ.

Unknown trong smoking_status là một lựa chọn riêng.

## 4. Lựa chọn mô hình

Chọn trong các mô hình đã thực sự huấn luyện và lưu:

- Baseline.

- Logistic Regression tự viết.

- Mô hình đối chiếu bằng thư viện.

- Cấu hình dùng PCA hoặc LDA.

Cho phép chọn phương án xử lý BMI và có/không trọng số

khi đã có hiện vật tương ứng.

Chỉ hiển thị các tổ hợp cấu hình hợp lệ.

Chưa có hiện vật thì thông báo chưa có, không tạo kết quả giả.

## 5. Luồng xử lý

Nhập hồ sơ → kiểm tra đầu vào → nạp đúng cấu hình

→ tiền xử lý đã lưu → giảm chiều nếu có

→ mô hình đã lưu → hiệu chuẩn nếu có

→ xác suất → áp dụng ngưỡng → hiển thị.

Không huấn luyện lại khi người dùng bấm Dự đoán.

## 6. Kết quả hiển thị

- Xác suất lớp 0 và lớp 1.

- Ngưỡng phân loại đang sử dụng.

- Nhãn dự đoán theo ngưỡng.

- Tên mô hình và cấu hình.

- Thời gian suy luận.

- Bảng so sánh cạnh nhau nếu chọn nhiều mô hình.

Kết quả phục vụ minh họa đồ án, không diễn giải thành

khẳng định chắc chắn về biến cố đột quỵ trong tương lai.

## 7. Trạng thái và lỗi

- Chưa có mô hình: thông báo và vô hiệu hóa nút dự đoán.

- Đầu vào sai: chỉ rõ trường cần sửa.

- BMI trống nhưng cấu hình không hỗ trợ: giải thích rõ.

- Đang xử lý: hiện trạng thái chờ, tránh gửi lặp.

- Thành công: hiển thị kết quả mới.

- Lỗi backend: thông báo dễ hiểu và cho phép thử lại.

Khi người dùng sửa hồ sơ, đánh dấu kết quả trước đó

không còn tương ứng với đầu vào hiện tại.

## 8. API dự kiến

POST /api/du-doan

Gửi đặc trưng và mã cấu hình đã chọn.

Backend kiểm tra đầu vào và trả kết quả dự đoán.

Không lưu hồ sơ người dùng nhập.

API chưa được triển khai.

## 9. Tiêu chí kiểm tra khi lập trình

- Không dùng id hoặc stroke làm đầu vào.

- Nạp đúng chuỗi tiền xử lý, giảm chiều và mô hình.

- Hiển thị xác suất lớp 1 rõ ràng.

- Dự đoán khớp khi gọi trực tiếp cùng mô hình.

- Có trạng thái chờ, lỗi và chưa có mô hình.

- Không trả xác suất giả khi thiếu hiện vật.

## Sơ đồ bố cục tham khảo

Sơ đồ dùng nhãn không dấu để giữ bố cục chữ đơn giản. Đây là phác thảo, chưa phải giao diện đã chạy.

```text
+------------------------------------------------------+
| DIEU HUONG CHUNG                                     |
+--------------------------+---------------------------+
| Nhap 10 dac trung        | Chon mo hinh / cau hinh    |
| hoac chon mau train      | BMI / trong so / giam chieu|
+--------------------------+---------------------------+
| [Du doan]  Trang thai / loi                          |
+------------------------------------------------------+
| Xac suat 0/1 | Nguong | Nhan | Thoi gian              |
| Bang so sanh cac mo hinh da chon                     |
+------------------------------------------------------+
```

## AI hỗ trợ

AI hỗ trợ giải thích và soạn bản nháp. Trí đọc, đối chiếu và quyết định thiết kế.
