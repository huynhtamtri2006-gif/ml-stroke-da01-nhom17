# DA01-013 — Form và kiểm tra hồ sơ dự đoán

Ngày: 29/11/2026. Người trực tiếp chạy và kiểm tra: Huỳnh Tâm Trí.
AI hỗ trợ mã ban đầu, kiểm thử và tài liệu; chưa xác nhận Luân đóng góp vào phần này.

## Đã triển khai

- `app/dau_vao.py`: kiểm tra 10 đặc trưng, giữ BMI thiếu và nhóm Unknown.
- `app/api/du_doan.py`: POST `/api/du-doan`; 422 cho dữ liệu sai, 503 khi chưa có mô hình.
- Form `/du-doan`: nhập liệu, điền ví dụ, bật/tắt BMI thiếu, gửi API và hiển thị thông báo.
- [Quy định bàn giao hiện vật](../artifact-contract.md): quy ước cần triển khai,
  chưa phải loader đã hoạt động hoặc thỏa thuận đã được Luân xác nhận.

## Kiểm tra có bằng chứng trong phiên làm việc

- Trí chạy ví dụ đầu vào: bảng `(1, 10)`, BMI NaN, Unknown được giữ.
- Trí chạy 3 kiểm thử `test_dau_vao.py`: đều OK.
- Trí thử `/docs`: hồ sơ hợp lệ trả 503; tuổi -1 trả 422 đúng trường age.
- Trí thử trình duyệt nhúng VS Code: chặn tuổi âm, chặn BMI bỏ trống khi không
  chọn thiếu, chấp nhận BMI 28.1 và BMI thiếu có chủ đích.
- Trí gửi ảnh Chrome 768 px (đầu/cuối form) và 1920 px (toàn form): phần thấy
  trong ảnh không chồng lấn; Chrome 768 px gửi hồ sơ và hiện đúng thông báo 503.
- Console Chrome: dòng POST `/api/du-doan` 503 đúng dự kiến ở giai đoạn chưa nạp mô hình.
- AI chạy toàn bộ 45 kiểm thử hiện có sau khi thêm form: đều OK.
  Các kiểm thử này chưa xác nhận hoạt động tương tác JavaScript trên trình duyệt;
  phần đó dựa trên thao tác và ảnh Trí cung cấp.

## Còn lại

Đã bổ sung Logistic demo trên CSV, lưu/nạp và nối API sau giai đoạn kiểm tra form.
Chi tiết triển khai/kiểm thử thuật toán ở [nhật ký Logistic](TRI_06_LOGISTIC.md).
Chưa có phép chiếu/hiệu chuẩn hoặc kết quả CV/test cuối. Chưa nghiệm thu đầy đủ
DA01-013; chưa có bằng chứng Luân đã bàn giao DA01-010.

## Bổ sung nối gói mô hình

Trí gửi ảnh chạy lưu/nạp: 818 mẫu validation, xác suất giống hệt, sai lệch 0.0;
bốn kiểm thử lưu/nạp đều OK. AI nối loader vào khởi tạo app và bổ sung HTTP 200,
trạng thái mô hình, kết quả trên form và xóa kết quả cũ khi sửa input.

AI chạy toàn bộ 65 kiểm thử: đều OK. Bốn kiểm thử mới xác nhận API khớp gọi trực
tiếp, không fit/nạp lại/đổi trạng thái, thiếu gói trả 503 nhưng form vẫn mở được,
và từ chối xác suất không hữu hạn. AI gọi API trong tiến trình với gói CSV demo:
hồ sơ ví dụ Female/49/BMI thiếu/Unknown trả 200, xác suất lớp 1 khoảng
0.4096339921, ngưỡng 0.5, nhãn 0, calibration none.

Trí sau đó gửi ảnh Chrome: ví dụ tuổi 49 cho 40.96%, nhãn 0; sau đổi tuổi sang 70
và dự đoán lại cho 60.33%, nhãn 1, cùng ngưỡng 0.5. Thời gian quan sát khoảng
13–30 ms tùy lần gọi; đây không phải phép đo benchmark.

Ảnh khung kết quả ở 768 px cho thấy các hàng xác suất/nhãn/thời gian và thông
báo giới hạn không chồng lấn hoặc tràn. Trí báo đã thử Offline rồi trở lại
No throttling; ảnh Network có một yêu cầu thất bại, sau đó POST trả 200 và kết
quả xuất hiện lại. Ảnh này xác nhận khả năng thử lại; không dùng dòng lỗi cũ
của lần Offline để kết luận request thành công mới bị lỗi.

Chưa có bằng chứng định lượng độ tương phản hoặc nghiệm thu toàn bộ yêu cầu
ứng dụng. Các thử nghiệm trên xác nhận luồng demo, không xác nhận chất lượng
mô hình cuối hoặc hoàn thành mọi task liên quan.
