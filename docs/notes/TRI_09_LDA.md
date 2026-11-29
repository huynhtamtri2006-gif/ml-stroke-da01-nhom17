# DA01-014 — Fisher LDA NumPy

Phân công theo kế hoạch: Cao Minh Luân. Thực hiện trong phiên của Trí, AI hỗ
trợ mã, kiểm thử và tài liệu. Chưa ghi nhận Luân thực hiện phần mã này.
Làm đầu vào cho màn Giảm chiều DA01-017 của Trí.

## Bước đầu

`LDANumpy` tính trung bình từng lớp, scatter trong/giữa lớp, prior thực nghiệm
và hướng chiếu Fisher nhị phân. Fit bằng train và nhãn train; validation chỉ
transform. Hướng chuẩn hóa dài 1, chiều dương từ mean lớp 0 sang mean lớp 1.

Xử lý suy biến: giả nghịch đảo khi chênh lệch mean nằm trong range của scatter;
nếu có thành phần null space thì yêu cầu ridge dương. Covariance là S_W/n;
ridge cộng vào covariance, chưa phải tham số shrinkage của sklearn.

Ví dụ tổng hợp sáu hồ sơ/hai biến, ba mẫu mỗi lớp tại
`models/thu_lda_minh_hoa.py`: mean lớp 0=(5/3,2), lớp 1=(17/3,5),
S_W=diag(4/3,4), hướng chuẩn hóa (4,1)/sqrt(17). Chưa gán đơn vị/lâm sàng cho
các biến này, chưa phải bản tính tay đầy đủ PCA/LDA dùng trong báo cáo cuối.

AI chạy ví dụ và năm kiểm thử: OK; kích thước từ (6,2) thành (6,1), trung bình
chiếu hai lớp khoảng -2.304088 và 2.304088. Kiểm thử gồm nghiệm tay, giữ trạng
thái train, ma trận thiếu hạng, tín hiệu trong null space và đầu vào sai.
Trí đã gửi ảnh ví dụ khớp nghiệm trên và năm kiểm thử LDA đều OK.
Chưa dùng CSV Stroke hoặc nghiệm thu DA01-014.

## Đối chiếu hướng Fisher với sklearn

AI thêm `models/doi_chieu_lda.py`, tham chiếu sklearn solver lsqr và cùng prior
thực nghiệm. Trường hợp ridge dương dùng EmpiricalCovariance cộng ridge*I cho
từng lớp qua covariance_estimator; covariance chung khớp S_W/n + ridge*I.
So hướng coef_ đã chuẩn hóa với hướng NumPy, không dùng transform của lsqr
(solver này không hỗ trợ transform). Phép chiếu tham chiếu được tính riêng
bằng cùng trung bình train và hướng đơn vị đã căn dấu.

AI chạy bốn trường hợp: ví dụ sáu mẫu đủ hạng, số mẫu hai lớp lệch với prior
0.8/0.2, thiếu hạng dùng giả nghịch đảo, tín hiệu null space dùng ridge.
Cả bốn đạt cosine tuyệt đối hiển thị 1.000000000000, vượt mốc 0.999.
Báo cáo: [doi_chieu_lda.json](../../results/validation/doi_chieu_lda.json).
Đây là kiểm chứng hướng chiếu trên dữ liệu tổng hợp, chưa phải hiệu năng dự
đoán hoặc kết quả LDA trên CSV. Trí đã gửi ảnh chạy đối chiếu: cả bốn trường hợp
True và ba kiểm thử đều OK.

## Áp dụng lên CSV Stroke

AI thêm `models/thu_lda.py`: fit tiền xử lý và hướng chiếu bằng train 3270 mẫu,
validation 818 mẫu chỉ transform, test cuối dùng 0. Đầu vào 21 đặc trưng,
covariance trong lớp hạng 16, ridge demo cố định 1e-6. Đầu ra train (3270,1),
validation (818,1); đối chiếu sklearn cùng covariance/prior có cosine hiển thị 1.

Xuất JSON, tọa độ/hướng/tóm tắt CSV và biểu đồ ở `results/lda/`. Mỗi lớp trên
biểu đồ được chuẩn hóa riêng về 100%. AI xem hình: hai phân bố có chồng lấn;
không diễn giải tọa độ là xác suất hoặc kết luận LDA tốt hơn PCA.

AI chạy toàn bộ 96 kiểm thử: OK. Hai kiểm thử mới xác nhận không ghi CSV,
không đưa test cuối vào tọa độ, đổi đặc trưng test cuối không làm đổi mean/hướng
LDA và từ chối hash sai. Trí đã gửi ảnh chạy bước CSV khớp kích thước, ridge,
cosine trên và hai kiểm thử đều OK; Trí xác nhận đã xem biểu đồ phân bố LDA.
Chưa ghi nhận quyết định nghiệm thu/merge đầy đủ DA01-014 của Trí.
