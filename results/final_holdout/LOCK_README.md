# DA01-030 — Test cuối đã hoàn tất

Đã chấm một lần trên **1.022 hồ sơ, 50 nhãn dương**, sau khi khóa cấu hình.
`evaluation.json` có `complete=true`; kiểm tra lại chỉ đọc dự đoán đã lưu,
không huấn luyện, không chấm lại hoặc chọn mô hình/ngưỡng mới.

## Khóa được giữ nguyên

- SHA256 lock: `864aed39a658a24871666f31afb1b60d497552f905b1dd89bba5cbc5eac7403a`.
- Mô hình chính chọn từ development: **lda_1d**.
- Fit trên 4.088 mẫu development; LDA1 + Logistic balanced, L2=0,01.
- Đối chứng cố định: luôn âm, Logistic đủ đặc trưng và PCA13 + Logistic.
- Ngưỡng 0,5; chưa hiệu chuẩn PAVA; không tự thay mô hình Web Demo.
- `lock.json` vẫn ghi `n_test_used_at_lock=0` và trạng thái trước chấm:
  đó là thông tin lịch sử đúng lúc khóa, không phải trạng thái hoàn tất hiện tại.
- Không sửa lock, model hoặc kết quả JSON/CSV sau khi xem test.

## Kết quả một lần đánh giá độc lập

| Cấu hình | Precision | Recall | F1 | PR-AUC hình thang | AP | Brier |
|---|---:|---:|---:|---:|---:|---:|
| Luôn âm | 0.0000 | 0.0000 | 0.0000 | 0.5245 | 0.0489 | 0.0489 |
| Logistic đầy đủ | 0.1205 | 0.7400 | 0.2073 | 0.1617 | 0.1666 | 0.1765 |
| PCA13 + Logistic | 0.1205 | 0.7400 | 0.2073 | 0.1622 | 0.1671 | 0.1765 |
| LDA1 + Logistic (chính) | 0.1245 | 0.6800 | 0.2105 | 0.1790 | 0.1854 | 0.1715 |

LDA chính: TP=34, FP=239, TN=733, FN=16. Đây không phải mean ± SD của CV.
Baseline có score hằng, PR-AUC hình thang chịu ảnh hưởng endpoint; đọc thêm
AP, recall và F1. LDA có recall thấp hơn Logistic đủ đặc trưng/PCA13 (0,74);
không kết luận thắng mọi chỉ số hoặc dùng bảng test để chọn lại mô hình.

## Xác minh

```powershell
python -m experiments.danh_gia_cuoi verify
```

Các file: `lock.json`, `LOCK.sha256`, `model.joblib`, `evaluation_started.json`,
`evaluation.json`, `metrics.csv`, `predictions.csv`. Kết quả hoàn tất được
xác minh từ các file đã lưu. Không chạy evaluate hoặc prepare để tái tạo
một kết quả chấm mới. Holdout đã được xem, không còn là tập chưa từng xem
cho các thay đổi mô hình về sau.

Theo phân công thuộc Luân; bản hỗ trợ và thao tác do Trí thực hiện có AI
hỗ trợ, chưa xác nhận Luân tự thực hiện hoặc review. Nhật ký trước ngày
chấm trong docs được giữ như lịch sử, không thay trạng thái hoàn tất này.
