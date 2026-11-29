# DA01-019 — K-means trên PCA

Phụ trách: Huỳnh Tâm Trí. AI hỗ trợ mã, kiểm thử và tài liệu. Chưa nghiệm thu.

`analysis/phan_cum.py` đọc chỉ số demo đã đóng băng, kiểm tra hash CSV/holdout/demo
và phân hoạch development; không dùng test cuối. BoTienXuLy/PCA/KMeans chỉ fit
train. PCA giữ >=90% phương sai theo quy tắc đặt trước. Thử 2..6 cụm, n_init=20,
seed 20262027; chọn silhouette trên cùng mẫu train cố định tối đa 1000 điểm.
Hòa 1e-12 chọn ít cụm hơn; validation không dùng chọn mô hình/số cụm.
Nhãn chỉ dùng thống kê sau khi khóa mô hình, không đưa vào hàm gom_cum_khong_nhan.

AI chạy thật: 3270 train/818 validation, 9 chiều PCA, chọn 3 cụm,
silhouette mẫu train 0.244640, test cuối được dùng 0. Các ứng viên đều hợp lệ.
Train: cụm 0 có 1931 mẫu/97 dương; cụm 1 có 881/2; cụm 2 có 458/60.
Validation: lần lượt 500/23, 226/1, 92/16.
Hiện vật và diễn giải trong `results/phan_cum/README.md`, gồm 2 PNG, 4 CSV, 1 JSON.
AI đã mở xem hình cụm PC1–PC2.

AI chạy bốn kiểm thử `test_phan_cum.py`: OK. Đảo toàn bộ nhãn stroke và giữ chỉ số
không đổi PCA, chọn số cụm, tâm cụm hoặc gán cụm; thống kê nhãn thay đổi như dự kiến.
Thay đặc trưng validation/test không đổi mô hình chọn từ train. Counts/tỷ lệ
khớp từng mẫu, không lọt test, nguồn không đổi, tái lập kết quả, lưu PNG/CSV/JSON,
từ chối hash sai hoặc test lọt vào train.

Trí đã trực tiếp chạy CLI, kết quả 3 cụm/9 chiều PCA và silhouette 0.244640
khớp lượt chạy AI; bốn kiểm thử phân cụm: OK, 6.971 giây (ảnh terminal).
Trí chạy tiếp toàn bộ 122 kiểm thử dự án: OK, 12.051 giây (ảnh terminal).
Chưa ghi nhận Trí xác nhận đã xem hai hình hoặc nhận xét bảng hồ sơ.

Không gọi cụm là nhóm nguy cơ lâm sàng, tỷ lệ stroke quan sát không phải xác suất
cho người mới. Chỉ chọn trong 2..6, silhouette ước lượng trên mẫu train;
chưa kiểm tra độ ổn định hoặc kết quả CV. Số chiều PCA là 9; hình PC1–PC2 chỉ mô tả.

Bước tiếp: Trí xem hai PNG và đọc bảng hồ sơ; chuẩn bị commit/PR và tự nghiệm thu.
Chưa nối kết quả phân cụm vào app hoặc notebook.
