# DA01-018 — Baseline pilot có inner tuning

Lượt chạy thử **một outer fold r01_f01**, 3.270 train / 818 evaluation, không sử
dụng test cuối. Không phải kết quả so sánh đầy đủ 25 fold hoặc test cuối.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m experiments.baseline_pilot
```

## Hiện vật đã lưu

- [report.json](pilot_r01_f01/report.json): hash CSV/holdout/CV, phiên bản, chỉ số
  outer/inner, các cấu hình ứng viên và điểm inner, tham số được chọn, metrics.
- [fold_metrics.csv](pilot_r01_f01/fold_metrics.csv): metrics của bốn baseline.
- [predictions.csv](pilot_r01_f01/predictions.csv): 3.272 dòng dự đoán evaluation,
  gồm model_id, fold_id, vị trí CSV, nhãn thật, score và nhãn dự đoán.

Mỗi model chấm đúng 818 mẫu evaluation giống nhau; mỗi mẫu xuất hiện bốn lần
trong predictions.csv (một lần cho mỗi model). Chạy lại cập nhật ba file này.

## Cấu hình và cách tuning

Mọi baseline dùng cùng chuỗi tiền xử lý, không PCA/LDA. Các họ có tuning dùng
3 ứng viên x cùng 3 inner fold phân tầng trong outer train. Fit tiền xử lý riêng
inner train, chấm PR-AUC hình thang trên inner validation, chọn mean lớn nhất;
hòa trong 1e-12 ưu tiên ứng viên đứng trước. Refit toàn outer train sau khi chọn,
chỉ chấm outer evaluation một lần. Ngưỡng cố định 0.5, không calibration/tìm ngưỡng.

Logistic thử L2=0.01/0.1/1.0. Balanced sklearn đổi C theo
`C=1/(L2*sum(sample_weight))`, tính trọng số ở từng tập train. Random Forest
thử max_depth=8/16/None, 100 cây, min_samples_leaf=5, balanced, seed cố định.
Baseline toàn âm không cần tuning. Ngân sách số ứng viên/fold bằng nhau nhưng
chi phí tính toán và không gian tìm kiếm không tương đương hoàn toàn.

| Model | Tham số chọn từ inner CV | PR-AUC hình thang | AP | F1 tại 0.5 |
|---|---|---:|---:|---:|
| Đoán toàn âm | Không tuning | 0.524450 | 0.048900 | 0.000000 |
| Logistic NumPy không trọng số | L2=0.01 | 0.210436 | 0.225589 | 0.000000 |
| Logistic sklearn balanced | L2=0.01 | 0.223661 | 0.232182 | 0.236934 |
| Random Forest balanced | max_depth=8, min_samples_leaf=5 | 0.191254 | 0.199117 | 0.242424 |

## Cách đọc kết quả

Score hằng có endpoint PR quy ước: PR-AUC hình thang=(1+tỷ lệ dương)/2;
AP=tỷ lệ dương. Với 40/818 mẫu dương, baseline toàn âm có PR-AUC hình thang
0.524450 dù recall/F1 bằng 0. Không kết luận nó tốt hơn từ riêng giá trị AUC
này; phải đọc score, AP, confusion counts và metrics tại ngưỡng cùng quy ước.
Không đổi tên AP thành PR-AUC để che khác biệt giữa hai cách tính.

Logistic không trọng số có F1=0 tại ngưỡng 0.5 trên fold này; score vẫn phân biệt
thứ hạng một phần nên AP khác baseline score hằng. Đây không phải lỗi chương trình
và không phải lý do chỉnh ngưỡng bằng outer evaluation.

Chưa đủ 25 fold để báo mean/std, so sánh ghép cặp hoặc kết luận mô hình tốt nhất.
Chưa có baseline với PCA/LDA; chưa đánh giá test cuối. Kết quả không tự thay gói
mô hình đang dùng trong app. Chi tiết triển khai tại `docs/notes/TRI_13_BASELINES.md`.

Tham khảo: [DummyClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.dummy.DummyClassifier.html),
[RandomForestClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html).
