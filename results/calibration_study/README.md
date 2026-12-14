# DA01-026 — Local calibration and cost study

Thực hiện trong phiên Trí có AI hỗ trợ; phân công kế hoạch thuộc Luân.
Chưa push/nghiệm thu. Thiết kế, kết quả và giới hạn:
[`LOCAL_DA01_026_HIEU_CHUAN_CHI_PHI.md`](../../docs/notes/LOCAL_DA01_026_HIEU_CHUAN_CHI_PHI.md).

25 paired outer folds đã lưu, mỗi outer train tách model-fit/calibration/
threshold-validation 60/20/20 phân tầng. 22 cấu hình (full, PCA2…21, LDA1).
Logistic balanced L2=.1 cố định, PAVA fit calibration riêng/trọng số đơn vị.
Không fit/tune/chấm test cuối; không đổi gói inference đang hoạt động.

| File | Nội dung |
|---|---|
| `identity.json` | Hash source/holdout/CV/code, versions và thiết kế |
| `status.json` | Số fold hoàn tất, cờ đủ 25, test used=0 |
| `folds/rXX_fYY.json` | Roles vị trí CSV, PAVA, metrics, threshold, bins, SHA CSV |
| `folds/rXX_fYY.csv` | Score từng mẫu ở threshold-validation/evaluation |
| `calibration.csv` | 1100 dòng metrics, ngưỡng cố định .5, Brier và PR-AUC/AP |
| `summary.csv` | Mean/sample std ddof=1/count, 44 cấu hình/phương pháp |
| `thresholds.csv` | 105600 dòng, tỷ số FN/FP=5…100, chọn validation/chấm evaluation |
| `reliability.csv` | 11000 bin từng fold; bin rỗng có count0, thống kê trống |
| `reliability.png` | Trước/sau PAVA ở PCA k=2,12,21, gộp evaluation lặp |
| `brier_pr_auc_by_k.png` | Mean±sample std theo k, không phải khoảng tin cậy |

Chi phí `(FP + ratio*FN)/n`, TP/TN=0. Ties chọn ngưỡng cao/ít cảnh báo.
`selected_threshold` được chọn trên threshold-validation; `evaluation_cost`
chấm outer evaluation. `no_alert_policy=true` là phương án không cảnh báo;
sentinel có thể bằng 1.0000000000000002, không làm tròn thành1 rồi dự đoán.
Mean ngưỡng giữa các fold không phải một ngưỡng chung cho ứng dụng.

`results/calibration.csv` ở thư mục cha là bản sao xuất khi đủ25fold.
Không gộp vào bảng DA01-020 vì các classifier ở đây fit trên ít mẫu hơn.
CV lặp phụ thuộc; reliability gộp có bệnh nhân xuất hiện nhiều lượt. PAVA có
32 ca dương calibration/fold; không khẳng định hiệu chuẩn luôn cải thiện.

Kiểm tra/chạy tiếp từ root repo:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m experiments.hieu_chuan_chi_phi --so-fold 25
```

Lệnh kiểm tra lại hash, metrics, ngưỡng và bins trước tái sử dụng checkpoint.
Thay identity phải dùng thư mục mới qua `--output`; không ghi đè hiện vật cũ.
