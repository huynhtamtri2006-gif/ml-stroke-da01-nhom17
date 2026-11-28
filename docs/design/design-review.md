# Rà soát bản thiết kế DA01-003

Ngày rà soát: 28/11/2026. AI hỗ trợ rà soát tài liệu và chuẩn hóa định dạng.
Trí quyết định nghiệm thu; không ghi đây là review của Luân.

## Kết quả kiểm tra tài liệu

* Có file kiến trúc và đủ 6 file phác thảo màn hình.
* Các màn hình có mục đích, bố cục, luồng xử lý và trạng thái lỗi.
* Có sơ đồ bố cục chữ; chưa có giao diện chạy được.
* Có phân biệt huấn luyện nghiên cứu, train demo và inference.
* Train demo có giới hạn mẫu/thời gian, tiến độ và yêu cầu dừng.
* PCA/LDA dùng bộ biến đổi học từ train; không fit lại khi xem trang.
* Kết quả so sánh có 25 lượt/cấu hình và phân biệt PR-AUC với AP.
* Ngưỡng cảnh báo dùng cùng hồ sơ trên PCA/LDA; không dùng test để chọn ngưỡng.
* Điểm mới chưa có nhãn không tham gia confusion matrix.
* Đã gỡ escape Markdown ở tiêu đề, danh sách và tên trường.

## Việc Trí cần làm trước khi nghiệm thu

* \[x] Điền ngày thực hiện còn để trống theo thực tế.
* \[x] Đọc lại sơ đồ và xác nhận bố cục phù hợp.
* \[x] Giải thích được đầu vào, đầu ra và trạng thái lỗi của 6 màn.
* \[x] Đối chiếu REQUIREMENTS.md và yêu cầu gốc DA-01/07b.
* \[x] Ghi link commit/PR làm minh chứng; cập nhật Issue thật nếu đã tạo.

Các kiểm tra trên chỉ áp dụng cho tài liệu. Chưa triển khai API hoặc ứng dụng,
chưa đo thời gian huấn luyện demo, chưa kiểm thử chức năng hay mô hình.
Chưa tự đánh dấu nhiệm vụ DA01-003 là Done.

