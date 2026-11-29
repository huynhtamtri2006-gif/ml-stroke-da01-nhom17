# DA01-012 — PCA qua SVD

Phân công theo kế hoạch: Cao Minh Luân. Triển khai trong phiên của Trí,
có AI hỗ trợ mã, kiểm thử và tài liệu; chưa ghi nhận Luân thực hiện.

## Phần đầu đã triển khai

`models/giam_chieu.py` có PCANumpy: centering theo train, NumPy SVD,
transform/inverse_transform và tỷ lệ phương sai. Không học từ validation hoặc nhãn.
Ví dụ bốn điểm hai chiều giữ một chiều: tỷ lệ phương sai 80%, khôi phục mất
phần biến thiên trên chiều còn lại. Đây là minh họa riêng, chưa phải ví dụ tay
sáu hồ sơ theo yêu cầu báo cáo cuối.

Kiểm thử gồm kết quả tính tay, khôi phục đủ chiều, hạng thiếu, dữ liệu validation
không đổi trạng thái fit, nhóm trị riêng bằng nhau và từ chối đầu vào sai.
Trí đã gửi ảnh chạy ví dụ: giữ 80% phương sai, kích thước `(4, 2)` sang `(4, 1)`;
năm kiểm thử PCA đều OK. Chưa chạy trên CSV Stroke hoặc chọn k bằng hiệu năng.

## Đối chiếu sklearn trên dữ liệu tổng hợp

AI bổ sung `models/doi_chieu_pca.py` và chạy bốn trường hợp: phương sai khác
nhau, hạng thiếu, giữ cả nhóm trị riêng bằng nhau và k cắt nhóm bằng nhau.
Cả bốn đạt ngưỡng 1e-8. Sai lệch phương sai lớn nhất quan sát khoảng 1.8e-15;
ở các trường hợp không cắt nhóm bằng nhau, sai lệch projector dưới 5e-16.
Sklearn dùng full SVD, không whitening.

Projector không phụ thuộc dấu hoặc cơ sở trực chuẩn trong cùng không gian.
Khi k cắt nhóm trị riêng bằng nhau, không gian con tối ưu không duy nhất; chỉ
xác nhận từng cơ sở trực chuẩn giữ phương sai tối ưu, không ép hai projector
hoặc dữ liệu khôi phục phải bằng nhau. Kiểm thử cố ý đổi dấu/xoay cơ sở và
thay hướng đúng bằng hướng sai để kiểm tra quy tắc đối chiếu.

Báo cáo: [doi_chieu_pca.json](../../results/validation/doi_chieu_pca.json).
Trí đã gửi ảnh trực tiếp chạy đối chiếu: cả bốn trường hợp True và bốn kiểm thử OK.
Chưa có kết quả mô hình phân loại sau PCA hoặc nghiệm thu DA01-012.

## Khảo sát phương sai trên CSV Stroke

AI thêm `models/thu_pca.py` và chạy khảo sát: train 3270, validation 818, test cuối
sử dụng 0. Tiền xử lý học từ train tạo 21 cột; hạng sau centering là 16, có phụ
thuộc tuyến tính/cột không biến thiên do one-hot. Không tự xóa cột hoặc đổi k.

Kết quả trên train: k=6 giữ 80.60%, k=9 giữ 92.01%, k=11 giữ 96.93% phương sai.
Đây là k tối thiểu cho các mốc 80/90/95% trên lượt chia demo, không phải cấu hình
tốt nhất về dự đoán. Đã xuất JSON/CSV/PNG và CSV hướng chiếu ở `results/pca/`.
AI xem biểu đồ và chạy toàn bộ 76 kiểm thử: đều OK. Hai kiểm thử mới xác nhận
chọn k tối thiểu và thay đổi đặc trưng test cuối không làm đổi PCA đã fit.
Trí đã gửi ảnh trực tiếp chạy phần CSV khớp các số trên, hai kiểm thử đều OK.
Trí xác nhận đã mở xem biểu đồ phương sai. Chưa ghi nhận Trí quyết định nghiệm
thu toàn bộ DA01-012 hoặc chạy đánh giá phân loại sau PCA.
