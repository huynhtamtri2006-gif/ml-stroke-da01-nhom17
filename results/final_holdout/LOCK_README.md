# DA01-030 — Cấu hình đã khóa, chưa chấm test

Mô hình chính theo development: **lda_1d**.
Các cấu hình chấm cố định: always_negative, weighted_lr_full, pca_k13, lda_1d.
Chọn bằng PR-AUC hình thang mean25fold trong họ Logistic balanced tự viết; AP/F1 riêng.
Đây là lựa chọn hậu nghiệm từ development, không khẳng định cấu hình thắng độc lập.
Baseline âm chỉ là đối chứng; PR-AUC hình thang của score hằng có cảnh báo endpoint.

Fit lại trên 4088 mẫu development; inner3fold chỉ development chọn L2 .01/.1/1.
Ngưỡng .5; BMI trung vị từ phần fit, schema gốc21chiều; PCA/LDA chỉ fit cùng phần train.
Không hiệu chuẩn PAVA, không chọn tỷ số chi phí, không đổi mô hình ứng dụng.

| Cấu hình | L2 | Số chiều mô hình |
|---|---:|---:|
| always_negative | không có | 21 |
| weighted_lr_full | 0.1 | 21 |
| pca_k13 | 0.1 | 13 |
| lda_1d | 0.01 | 1 |

Test giữ riêng: 1022; đã dùng tại lúc khóa: **0**.
SHA256 lock: `864aed39a658a24871666f31afb1b60d497552f905b1dd89bba5cbc5eac7403a`

Lock ghi code/source/model/version hashes. Không sửa khóa sau khi xem test.
Chuẩn bị mã và kiểm tra lock trước; evaluate cần truyền đúng SHA đã đọc.
Nếu định tích hợp thuật toán mới từ Luân, cân nhắc đợi bản tích hợp ổn định rồi mới chấm.
Chấm bản cục bộ hiện tại sẽ làm holdout không còn mới đối với các thay đổi sau đó.
