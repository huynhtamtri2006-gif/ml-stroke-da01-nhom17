# Kết quả runner CV

`logistic_fixed_01_folds/` là kiểm tra một outer fold r01_f01, không phải kết quả
CV 25 fold hoàn chỉnh. L2=0.1, class_weight=balanced, ngưỡng=0.5 đặt trước;
chưa tuning, hiệu chuẩn, projection, baseline hoặc đánh giá test cuối.

- `report.json`: cấu hình, phiên bản, hash nguồn/bộ chia, metrics, phạm vi và giới hạn.
- `fold_metrics.csv`: counts và metrics của từng fold đã chạy.
- `predictions.csv`: điểm số liên tục theo fold/vị trí CSV để đối chiếu metrics.

PR-AUC hình thang khác AP; precision/recall/F1 phụ thuộc ngưỡng. Chưa kết luận
mô hình tốt nhất từ kết quả này. Đọc `experiments/README.md` để chạy lại.
Các thư mục có cùng số fold được cập nhật khi chạy lại, không phải lịch sử mọi lần chạy.

## Logistic cấu hình cố định — đủ 25 fold

Trí đã chạy đủ 25 fold trên development. Kết quả gốc:

- [Báo cáo và cấu hình](logistic_fixed_25_folds/report.json)
- [Metrics của 25 fold](logistic_fixed_25_folds/fold_metrics.csv)
- [20.440 dự đoán evaluation](logistic_fixed_25_folds/predictions.csv)

Mỗi mẫu development xuất hiện ở evaluation một lần/lần lặp, tổng cộng năm lần.
Tất cả fold hội tụ; số mẫu test cuối được sử dụng bằng 0.

| Metric | Trung bình | Độ lệch chuẩn mẫu (ddof=1) |
|---|---:|---:|
| Precision | 0.133958 | 0.010032 |
| Recall | 0.837231 | 0.059029 |
| F1 | 0.230876 | 0.016569 |
| PR-AUC hình thang | 0.200469 | 0.048054 |
| Average precision (AP) | 0.210583 | 0.049083 |

L2=0.1, trọng số balanced tính từ train từng fold, ngưỡng=0.5 cố định.
Tiền xử lý học riêng trên train. Chưa tuning, hiệu chuẩn, PCA/LDA hoặc so baseline.
Recall cao đi kèm precision thấp; chưa đủ dữ liệu so sánh để kết luận mô hình tốt nhất.
Các fold có phụ thuộc; std chỉ mô tả biến thiên, không phải sai số chuẩn.

Kiểm tra lại: hash CSV/holdout/CV, chỉ số/nhãn từng dự đoán, metrics tính từ score,
mean/std trong báo cáo và CSV đều khớp. Notebook tổng hợp chưa được tạo ở bước này.
