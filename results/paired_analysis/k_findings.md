# DA01-022 — Phân tích k và kiểm định ghép cặp cục bộ

Phân công kế hoạch: Cao Minh Luân. Triển khai trong phiên Trí có AI hỗ trợ; chưa ghi nhận Luân bàn giao.
Bản tổng hợp tự sinh từ kết quả DA01-020 đã kiểm tra; chưa nghiệm thu/đóng Issue, chưa push GitHub.

## Phạm vi và phương pháp

29 cấu hình × 25 fold (5×5), cùng development và toàn outer evaluation; BMI trung vị train, chưa hiệu chuẩn, ngưỡng .5. Test cuối dùng 0.
Mean ± sample std (ddof=1) mô tả biến thiên, không phải khoảng tin cậy; không coi 25 fold lặp là độc lập.
Các ứng viên được tinh chỉnh L2/siêu tham số bằng inner CV chỉ trong outer train. Quét k là khảo sát; cực trị của bảng không phải kết quả độc lập sau chọn k.

Logistic NumPy balanced đủ đặc trưng là mốc cố định. Kiểm tra cả 28 cấu hình còn lại theo PR-AUC hình thang (chính) và F1 (phụ), một family Holm gồm 56 phép so sánh; alpha=.05.
Ghép bằng fold_id và đối chiếu seed/counts, không theo thứ tự dòng. Δ=ứng viên−mốc. Hiệu số làm tròn 12 chữ số chỉ khi đưa vào kiểm định; bảng độ đo/mean Δ giữ giá trị gốc.
SciPy Wilcoxon hai phía, Pratt cho zero, xấp xỉ chuẩn, không continuity correction. Nếu toàn bộ hiệu số sau làm tròn bằng 0: không chạy SciPy, W để trống, quy ước p=1 bảo thủ để giữ đủ family; không coi đây là bằng chứng tương đương.
Kế hoạch phân tích này được khóa trước khi tính p-value ở bước022 nhưng sau khi đã xem bảng CV ở các bước trước; không phải tiền đăng ký từ trước thí nghiệm.

## Các số mô tả

| Cấu hình cố định để đọc | PR-AUC hình thang | AP | F1 ở .5 |
|---|---:|---:|---:|
| always_negative | 0.524339 ± 0.000241 | 0.048679 ± 0.000482 | 0.000000 ± 0.000000 |
| logistic_numpy_unweighted | 0.196709 ± 0.047929 | 0.207006 ± 0.048594 | 0.000000 ± 0.000000 |
| logistic_sklearn_balanced | 0.196092 ± 0.048616 | 0.206096 ± 0.049741 | 0.231495 ± 0.016260 |
| random_forest_balanced | 0.178149 ± 0.038793 | 0.187881 ± 0.040262 | 0.253232 ± 0.030191 |
| weighted_lr_full | 0.196092 ± 0.048616 | 0.206096 ± 0.049741 | 0.231495 ± 0.016260 |
| pca_k02 | 0.154765 ± 0.030097 | 0.164270 ± 0.030931 | 0.172352 ± 0.018615 |
| pca_k09 | 0.187695 ± 0.042986 | 0.197596 ± 0.044269 | 0.226011 ± 0.016313 |
| pca_k21 | 0.196092 ± 0.048616 | 0.206096 ± 0.049741 | 0.231495 ± 0.016260 |
| lda_1d | 0.199022 ± 0.047967 | 0.208529 ± 0.049183 | 0.240569 ± 0.020415 |

Trong nhóm PCA k cố định, mức PR-AUC trung bình lớn nhất quan sát được: pca_k13, khoảng 0.197138 (ngưỡng đồng hạng số học1e-12). Đây chỉ là mô tả sau quét, không chọn k triển khai.

Baseline score hằng có PR-AUC hình thang 0.524339 nhưng AP 0.048679, recall/F1 bằng0. PR-AUC này phụ thuộc endpoint của đường PR; không diễn giải nó là baseline phát hiện lớp hiếm tốt hơn hay cấu hình thắng.

## Kiểm định và giới hạn

Bảng đầy đủ tại `results/paired_analysis/wilcoxon.csv`; hiệu số từng cặp tại `paired_differences.csv`. Trạng thái nominal_reject_holm chỉ là quyết định theo mô hình giả định của kiểm định.
Wilcoxon giả định các hiệu số độc lập và phân phối đối xứng dưới giả thuyết không. Outer CV lặp dùng chung dữ liệu nên giả định độc lập không thỏa đầy đủ. Holm xử lý nhiều so sánh, không sửa phụ thuộc do tái sử dụng mẫu hoặc thiên lệch chọn k.
p-value không là xác suất mô hình đúng; p lớn không chứng minh tương đương; p nhỏ trong thiết kế này không đủ chứng minh cấu hình thắng trên dữ liệu mới. Với ít cặp khác0, xấp xỉ chuẩn còn yếu hơn; xem cờ normal_approximation_few_nonzero.

| Độ đo | Số so sánh | p_Holm < .05 (danh nghĩa) | Toàn hiệu số làm tròn bằng0 |
|---|---:|---:|---:|
| pr_auc_trapezoid | 28 | 2 | 8 |
| f1 | 28 | 10 | 9 |

Khi p_Holm≥.05: chưa đủ bằng chứng phân biệt theo kiểm định đã chọn, không khẳng định hai mô hình bằng nhau. Khi p_Holm<.05: chỉ báo cáo chênh lệch và tín hiệu danh nghĩa kèm giới hạn CV; không tuyên bố thắng.

Không gộp BMI common với toàn evaluation, không trộn nghiên cứu hiệu chuẩn026 có số mẫu model-fit khác. Chưa dùng test cuối hoặc huấn luyện lại, chưa thay giao diện/điểm số cũ.

## Hiện vật và tái tạo

`results/summary.csv` sao bảng29cấu hình; `results/paired_analysis/` có plan, summary, wilcoxon, paired_differences, baPNG và manifest SHA256/provenance. Giữ các nguồn cũ nguyên byte.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m analysis.phan_tich_ghep_cap
```

## Tài liệu phương pháp

- [SciPy Wilcoxon: giả định, ties/zeros và roundoff](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.wilcoxon.html).
- [statsmodels: Holm step-down Bonferroni](https://www.statsmodels.org/stable/_modules/statsmodels/stats/multitest.html).
