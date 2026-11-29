# Màn hình Tổng quan — DA01-011

* Người phụ trách: Huỳnh Tâm Trí.
* Ngày ghi nhận: 29/11/2026.
* Trạng thái: Có bản triển khai ban đầu; chờ Trí review và nghiệm thu.

## Phần đã xây dựng

* FastAPI phục vụ trang chủ và HTML/CSS/JavaScript cục bộ.
* GET /api/thong-ke đọc CSV thật, mô tả toàn bộ 5.110 hồ sơ.
* Thẻ thống kê, phân bố nhãn, bảng dữ liệu thiếu, nguồn/hash.
* GET /api/mau đọc 5 hồ sơ từ 3.270 train của lượt kiểm tra tiền xử lý.
* Xác minh hash và chỉ số để không đưa hồ sơ test cuối vào bảng mẫu.
* Sáu mục điều hướng; chỉ Tổng quan hoạt động.
* Trạng thái tải, lỗi, thử lại; thông báo chưa có mô hình.

## Kiểm tra trực tiếp của Trí

Theo thao tác và ảnh được cung cấp trong cuộc trao đổi:

* Đã chạy Uvicorn, xem JSON và mở giao diện qua localhost.
* Đã chạy riêng 7 kiểm thử API, kết quả OK.
* Đã mở chế độ Responsive và đặt chiều rộng 768 px.
* Trí báo đã hoàn thành các bước kiểm tra bảng cuộn ngang, tải lại,
lỗi mạng Offline và phục hồi sau khi bật mạng lại.

AI không trực tiếp thao tác trình duyệt của Trí.
Ảnh 768 px xác nhận phần đầu trang; không dùng nó để khẳng định
toàn bộ bố cục hoặc tất cả yêu cầu UX đã được kiểm tra.

## Kiểm tra tự động của AI trên môi trường dự án

* Chạy toàn bộ kiểm thử hiện có: 39 tests, OK.
* Kiểm thử bao gồm API đọc dữ liệu thật, lỗi CSV, tài nguyên cục bộ,
mẫu train và các kiểm thử tiền xử lý/EDA đã có.
* Đây chưa phải kiểm thử mô hình hoặc toàn bộ ứng dụng 6 màn.

## Phần còn cần xác nhận

* \[x] Kiểm tra chiều rộng đúng 1920 px theo yêu cầu.
* \[ ] Tổng hợp minh chứng kiểm tra giao diện và các điểm cần sửa nếu có.
* \[ ] Kiểm tra bộ phụ thuộc trên máy Luân; chưa ghi là đã tái lập trên máy khác.
* \[ ] Trí đọc mã, review PR và quyết định nghiệm thu DA01-011.

## Hỗ trợ và đóng góp

AI hỗ trợ tạo mã nguồn, kiểm thử, hướng dẫn và ghi chép dựa trên thao tác thật.
Trí trực tiếp chạy chương trình, kiểm thử và kiểm tra giao diện như trên.
Không xác nhận Luân đã review hoặc triển khai phần này.

