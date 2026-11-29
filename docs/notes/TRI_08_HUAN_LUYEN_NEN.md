# DA01-015 — Huấn luyện chạy nền, tiến độ và dừng

Người phụ trách và thực hiện trong phiên: Huỳnh Tâm Trí; AI hỗ trợ mã,
kiểm thử và tài liệu. Không ghi nhận Luân thực hiện phần này.

## Bước đầu: điều khiển vòng lặp Logistic

`LogisticNumpy.fit` nhận tùy chọn `on_progress`, `should_stop`, `max_seconds`.
Tiến độ báo số lần cập nhật, loss và chuẩn gradient thật; số bước chia cho
max_iter là ngân sách bước, không phải phần trăm hội tụ.

Kiểm tra dừng diễn ra trước tính loss đầu tiên, giữa các bước, trong vòng giảm
learning rate và trước công bố trạng thái fit. Hủy hoặc timeout phát sinh lỗi
riêng và không giữ mô hình dang dở. Dừng là hợp tác, không ngắt giữa một phép
toán NumPy; đây chưa phải giới hạn thời gian cứng ở cấp tiến trình.

Ví dụ: `python -m models.thu_dung_huan_luyen`. Lần đầu chạy tới hội tụ; lần sau
chủ động yêu cầu dừng ở bước 5. Ví dụ tổng hợp này chưa tạo API, luồng nền hoặc
màn Huấn luyện. Chưa nghiệm thu DA01-015.

AI chạy ví dụ: hội tụ ở bước 215, lần sau dừng ở bước 5, không giữ hệ số.
AI chạy toàn bộ 80 kiểm thử: OK. Bốn kiểm thử mới kiểm tra tiến độ khớp loss,
không thay nghiệm, hủy rồi fit lại, timeout bằng đồng hồ giả lập và đầu vào sai.
Trí đã gửi ảnh trực tiếp chạy ví dụ khớp các số trên và bốn kiểm thử đều OK.

## Bước hai: worker và API

`app/tac_vu_huan_luyen.py` quản lý một luồng nền và tối đa 10 bản ghi tác vụ
trong RAM. API bắt đầu trả 202, xem tiến độ trả trạng thái hiện tại, yêu cầu dừng
đặt cờ để vòng lặp dừng hợp tác. Chạy trùng khi đang có job trả 409; ID không có
trả 404; cấu hình sai trả 422. Khởi động lại máy chủ làm mất lịch sử RAM.

Mỗi job tạo bộ tiền xử lý và mô hình riêng, không đổi gói phục vụ Dự đoán, không
ghi file báo cáo/bundle. Chỉ train trong development, tối đa 5000 mẫu train,
50–5000 bước, thời gian cấu hình 1–25 giây. Hết thời gian là kiểm tra hợp tác,
không phải bảo đảm dừng cứng giữa phép toán NumPy. Chạy Uvicorn một worker.

AI chạy worker trên CSV thật: completed, 3270 train/818 validation, 441 bước,
loss 0.5455723839681371, test cuối dùng 0. Thời gian quan sát khoảng 0.157 giây
trong lần chạy này, không phải benchmark hoặc cam kết cho mọi máy.

AI chạy toàn bộ 85 kiểm thử: OK. Năm kiểm thử mới xác nhận worker thật hoàn
tất; HTTP vẫn đáp ứng khi worker đang chạy; chặn job trùng; dừng; timeout/lỗi
có trạng thái cuối; cấu hình/ID sai; giới hạn train 5000 trước khi fit. Kiểm thử
dừng dùng Event để chủ động giữ worker, không giả tạo tiến độ cho ứng dụng.
Trí đã gửi ảnh thử POST nhận 202 và job_id; tiếp đó GET trả 200, completed,
441 bước, loss 0.5455723839681371, train 3270, validation 818, test cuối dùng 0.
Chưa nghiệm thu DA01-015.

## Bước ba: màn Huấn luyện

AI bổ sung `/huan-luyen` và JavaScript gọi API thật: bắt đầu, tự đọc trạng thái,
dừng và tải lại khi lỗi mạng. Mở lại trang đọc tác vụ gần nhất qua GET
`/api/huan-luyen`; lịch sử vẫn mất khi restart máy chủ. Hiển thị cấu hình của
tác vụ, bước/loss/thời gian và số đếm validation khi hoàn tất. Không tạo % hội
tụ giả hoặc cố ý kéo dài tác vụ để thấy thanh tiến độ.

AI chạy toàn bộ 86 kiểm thử sau khi thêm màn Huấn luyện: OK. Các kiểm thử
API/tài nguyên không thay thế kiểm tra JavaScript và bố cục thực tế.

## Kiểm tra trực tiếp của Trí

- Trí chạy trên trình duyệt nhúng VS Code: completed, 441/2000 bước, loss cuối
  0.545572, train/validation 3270/818, test cuối dùng 0. Số đếm validation
  TN=573, FP=205, FN=9, TP=31, khớp lượt demo đã có.
- Trí mở Chrome và gửi ảnh cùng mã tác vụ `58f8b493db504863abb9523322d049bd`,
  chứng minh trang đọc lại tác vụ hiện có thay vì khởi tạo job mới.
- Ảnh cấu hình/tiến độ tại 768 px và ảnh kết quả tại 765 px không thấy nội dung
  chồng lấn. Trí sửa đúng 768 px và thử Offline/Tải lại trạng thái, sau đó
  No throttling/Tải lại trạng thái. Ảnh Network có một lần thất bại rồi GET 200,
  giao diện phục hồi đúng tác vụ. Ảnh 1920 px cho thấy phần tiến độ/kết quả nằm
  trong khung, không cắt hoặc chồng nội dung.
- Trí thử dừng từ giao diện với L2=0.001, balanced, tối đa 5000 bước/25 giây.
  Ảnh tác vụ `799236e255fe4f0c84c7d9ff21d1e5eb` cho thấy Đã dừng tại bước
  1223/5000, loss gần nhất 0.463216, thời gian quan sát 0.672 giây; thông báo
  không lưu mô hình dang dở, không hiện kết quả huấn luyện hoàn tất cho job đó.

Chưa ghi nhận Trí quyết định nghiệm thu/merge DA01-015. Chưa đo độ tương phản
định lượng, benchmark nhiều máy hoặc kiểm tra toàn bộ yêu cầu ứng dụng cuối.
