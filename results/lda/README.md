# LDA 1D trên lượt chia demo

Tái tạo từ gốc dự án: `python -m models.thu_lda`.

Tiền xử lý và LDA chỉ fit trên 3270 mẫu train. Validation 818 mẫu chỉ transform;
1022 mẫu test cuối được giữ riêng. Nhãn train được dùng để học hướng LDA;
nhãn validation chỉ dùng mô tả phân bố sau chiếu.

Đầu vào 21 đặc trưng sau tiền xử lý, covariance trong lớp hạng 16. Ridge cộng
vào covariance là 1e-6, cố định cho demo, chưa tuning. Train/validation sau
chiếu lần lượt có kích thước (3270,1) và (818,1). Cosine tuyệt đối với hướng
sklearn cùng covariance/prior hiển thị 1.000000000000.

![Phân bố LDA 1D](phan_bo_lda_1d.png)

Mỗi lớp chuẩn hóa riêng về 100%, không thể đọc tỷ lệ lớp 1 trong toàn dữ liệu
từ độ cao hai đường. Các khoảng histogram dùng chung cho hai panel, bao phủ
cả train/validation chỉ để vẽ, không dùng để chọn ridge hoặc ngưỡng dự đoán.
Validation chỉ có 40 mẫu lớp 1 nên đường phân bố có thể gồ ghề.

Tệp kết quả:

- `lda_demo.json`: nguồn/hash, chỉ số, cấu hình và đối chiếu.
- `toa_do_lda.csv`: vị trí CSV, train/validation, nhãn và LD1; không có test cuối.
- `huong_lda.csv`: hệ số hướng chiếu trong không gian sau tiền xử lý.
- `tom_tat_lda.csv`: số mẫu, trung bình, trung vị, độ lệch chuẩn theo lớp/tập.

LD1 có thể âm hoặc lớn hơn 1; đây là tọa độ, không phải xác suất. Phân bố có
chồng lấn; biểu đồ không chứng minh LDA tốt hơn PCA hoặc cải thiện phân loại.
Chưa chạy CV 25 fold, chọn ngưỡng hay đánh giá test cuối; chưa nối LDA vào API.
