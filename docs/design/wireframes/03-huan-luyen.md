# Phác thảo màn hình 3 — Huấn luyện nhỏ

- Người phụ trách: Huỳnh Tâm Trí

- Nhiệm vụ: DA01-003

- Ngày thực hiện: 28/11/2026

- Trạng thái: Thiết kế dự thảo, chưa lập trình.

## 1. Mục đích

Minh họa quá trình huấn luyện một cấu hình nhỏ trong ứng dụng.

Không thay thế quy trình thực nghiệm đầy đủ dùng cho báo cáo.

## 2. Bố cục dự kiến

- Thanh điều hướng chung.

- Khu vực chọn cấu hình.

- Nút Bắt đầu và Dừng.

- Trạng thái và tiến độ tác vụ.

- Nhật ký quá trình chạy.

- Kết quả và thông tin cấu hình.

## 3. Cấu hình đầu vào

- Chọn mô hình được hệ thống hỗ trợ.

- Chọn dùng trực tiếp, PCA hoặc LDA.

- Chọn số chiều PCA nếu áp dụng.

- Chọn có/không trọng số lớp nếu mô hình hỗ trợ.

- Chọn phương án xử lý BMI được hỗ trợ.

- Số mẫu và tham số huấn luyện trong giới hạn cho phép.

LDA của bài toán hai lớp có tối đa một chiều phân biệt.

Không hiển thị các tổ hợp tham số không hợp lệ.

## 4. Giới hạn tác vụ

- Tối đa 5.000 dòng dữ liệu.

- Chỉ dùng dữ liệu phát triển, không dùng test cuối.

- Cấu hình nhỏ cần được đo để đáp ứng yêu cầu dưới 30 giây.

- Có thời hạn chạy và cơ chế dừng khi vượt giới hạn.

- Chỉ cho phép một tác vụ demo hoạt động tại một thời điểm.

- Không ghi đè mô hình hoặc kết quả thực nghiệm chính.

Hiện chưa đo thời gian vì chức năng chưa được triển khai.

## 5. Luồng xử lý

Chọn cấu hình → kiểm tra cấu hình → tạo tác vụ chạy nền

→ trả mã tác vụ → giao diện theo dõi tiến độ

→ tác vụ hoàn thành, bị dừng hoặc gặp lỗi.

Trong tác vụ:

1. Lấy mẫu và chia train/validation theo giao thức đã chốt.

2. Học tiền xử lý chỉ từ train.

3. Học PCA/LDA từ train nếu được chọn.

4. Huấn luyện mô hình.

5. Đánh giá trên validation.

6. Lưu kết quả demo riêng.

## 6. Trạng thái tác vụ

- Chưa bắt đầu.

- Đang chờ.

- Đang tiền xử lý.

- Đang huấn luyện.

- Đang đánh giá.

- Hoàn thành.

- Đang yêu cầu dừng.

- Đã dừng.

- Thất bại hoặc vượt thời hạn.

Tiến độ phải phản ánh giai đoạn hoặc số vòng lặp thực tế.

Nếu chỉ ước lượng theo giai đoạn, ghi rõ là ước lượng.

Không dùng bộ đếm thời gian để giả tiến độ huấn luyện.

## 7. Nút Dừng

Gửi yêu cầu dừng đến backend.

Tác vụ kiểm tra yêu cầu tại các điểm phù hợp và kết thúc.

Giao diện hiển thị đang yêu cầu dừng cho đến khi backend

xác nhận đã dừng; không báo đã dừng ngay khi bấm nút.

Với thuật toán không hỗ trợ dừng hợp tác,

cần chọn cách thực thi cho phép chấm dứt tác vụ an toàn.

## 8. Kết quả hiển thị

- Mã tác vụ và cấu hình.

- Số mẫu train/validation thực tế.

- Seed và thời gian chạy.

- Precision, recall, F1 và PR-AUC.

- Confusion matrix và ngưỡng sử dụng.

- Nhật ký hoặc đường cong loss nếu thuật toán cung cấp.

Ghi rõ đây là kết quả demo trên validation.

Không gọi đây là kết quả cuối hoặc thay cho 25 lượt đánh giá.

## 9. API dự kiến

- POST /api/train: tạo tác vụ.

- GET /api/train/{job_id}: đọc trạng thái và kết quả.

- POST /api/train/{job_id}/stop: yêu cầu dừng.

API chưa được triển khai.

Tác vụ chạy nền để không chặn các yêu cầu HTTP khác.

## 10. Trạng thái lỗi

- Cấu hình không hợp lệ: chỉ rõ tham số cần sửa.

- Không đủ mẫu của mỗi lớp để chia: thông báo và không chạy.

- Đã có tác vụ hoạt động: thông báo tác vụ đang chạy.

- Lỗi huấn luyện: lưu thông tin cần kiểm tra và báo thất bại.

- Mất kết nối: không tự kết luận tác vụ đã dừng;

   kiểm tra lại bằng mã tác vụ khi kết nối phục hồi.

## 11. Tiêu chí kiểm tra khi lập trình

- Tác vụ chạy nền, giao diện vẫn phản hồi.

- Giới hạn dữ liệu và thời gian được kiểm tra thực tế.

- Không sử dụng test cuối để huấn luyện hoặc chọn cấu hình.

- Tiền xử lý và giảm chiều chỉ học trên train.

- Tiến độ, kết quả và trạng thái dừng phản ánh tác vụ thật.

- Kết quả demo được lưu riêng.

- Có kiểm tra lỗi và cơ chế dừng.

## Sơ đồ bố cục tham khảo

Sơ đồ dùng nhãn không dấu để giữ bố cục chữ đơn giản. Đây là phác thảo, chưa phải giao diện đã chạy.

```text
+------------------------------------------------------+
| DIEU HUONG CHUNG                                     |
+--------------------------+---------------------------+
| Mo hinh / PCA / LDA      | So mau / tham so / BMI    |
+--------------------------+---------------------------+
| [Bat dau] [Dung] | Ma tac vu | Trang thai             |
| Tien do thuc te / uoc luong theo giai doan           |
+--------------------------+---------------------------+
| Nhat ky chay             | Loss neu co               |
+--------------------------+---------------------------+
| Ket qua validation | Cau hinh | Thoi gian            |
+------------------------------------------------------+
```

## AI hỗ trợ

AI hỗ trợ giải thích và soạn bản nháp. Trí đọc, đối chiếu và quyết định thiết kế.
