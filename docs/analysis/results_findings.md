# DA01-028 — Dự thảo tổng hợp kết quả chính và mở rộng

Bản cục bộ ngày 2026-12-02. Phân công kế hoạch: Cao Minh Luân. Triển khai trong phiên Trí có AI hỗ trợ; chưa ghi nhận Luân bàn giao. Chưa nghiệm thu/đóng Issue, chưa push. Đây là dự thảo cho báo cáo, chưa phải đánh giá test cuối.

## Câu hỏi và phạm vi

Giảm chiều PCA/LDA có giữ được tín hiệu phân biệt nhãn đột quỵ hiếm không? Giữ phương sai không đồng nghĩa giữ tín hiệu nhãn. Khảo sát thêm BMI thiếu, PAVA và ngưỡng theo chi phí giả định. Đầu ra là nhãn dữ liệu, không phải nguy cơ theo thời gian.

| Phần | Model-fit và lựa chọn | Evaluation |
|---|---|---|
| Chính 020/022 | Outer train 3270–3271; inner 3-fold chọn siêu tham số | 817–818, cùng 25 fold development |
| BMI 021 | Train từng phương pháp, ghi số mẫu bị bỏ | common observed-BMI và all tách riêng |
| Hiệu chuẩn 026 | Trong outer train: model-fit 60%, calibration 20%, threshold-validation 20%; L2=.1 cố định | Cùng outer evaluation, classifier học ít mẫu hơn phần chính |

Development 4088, test giữ riêng 1022; test cuối đã dùng: 0. 5-fold phân tầng × 5 lần lặp tạo 25 lượt đánh giá, không phải 25 tập bệnh nhân độc lập. Mọi bảng sau là mean ± sample std (ddof=1), không phải khoảng tin cậy. Không xếp hạng chung hai thiết kế huấn luyện chính và hiệu chuẩn.

## 1. Baseline, Logistic và giảm chiều

| config_id | pr_auc_trapezoid | average_precision | precision | recall | f1 |
| --- | --- | --- | --- | --- | --- |
| always_negative | 0.524339 ± 0.000241 | 0.048679 ± 0.000482 | 0.000000 ± 0.000000 | 0.000000 ± 0.000000 | 0.000000 ± 0.000000 |
| logistic_numpy_unweighted | 0.196709 ± 0.047929 | 0.207006 ± 0.048594 | 0.000000 ± 0.000000 | 0.000000 ± 0.000000 | 0.000000 ± 0.000000 |
| logistic_sklearn_balanced | 0.196092 ± 0.048616 | 0.206096 ± 0.049741 | 0.134762 ± 0.009877 | 0.823205 ± 0.062473 | 0.231495 ± 0.016260 |
| random_forest_balanced | 0.178149 ± 0.038793 | 0.187881 ± 0.040262 | 0.157474 ± 0.019036 | 0.653282 ± 0.098811 | 0.253232 ± 0.030191 |
| weighted_lr_full | 0.196092 ± 0.048616 | 0.206096 ± 0.049741 | 0.134762 ± 0.009877 | 0.823205 ± 0.062473 | 0.231495 ± 0.016260 |
| pca_k02 | 0.154765 ± 0.030097 | 0.164270 ± 0.030931 | 0.099636 ± 0.010927 | 0.642333 ± 0.081062 | 0.172352 ± 0.018615 |
| pca_k09 | 0.187695 ± 0.042986 | 0.197596 ± 0.044269 | 0.131042 ± 0.009691 | 0.823128 ± 0.064414 | 0.226011 ± 0.016313 |
| pca_k13 | 0.197138 ± 0.048437 | 0.206855 ± 0.049475 | 0.134775 ± 0.009559 | 0.823205 ± 0.064926 | 0.231504 ± 0.015842 |
| pca_k21 | 0.196092 ± 0.048616 | 0.206096 ± 0.049741 | 0.134762 ± 0.009877 | 0.823205 ± 0.062473 | 0.231495 ± 0.016260 |
| lda_1d | 0.199022 ± 0.047967 | 0.208529 ± 0.049183 | 0.143180 ± 0.012033 | 0.754974 ± 0.080984 | 0.240569 ± 0.020415 |

Bảng trên là nhóm cố định để đọc; [toàn bộ 29 cấu hình](../../results/results_report/main_summary.csv) gồm cả PCA theo tỷ lệ phương sai. PR-AUC hình thang và AP là hai phép tổng hợp khác nhau, không đổi tên hoặc thay thế lẫn nhau.

![Baseline và giảm chiều](../../results/results_report/baselines.png)

Baseline score hằng có PR-AUC hình thang khoảng .524339 nhưng AP .048679, recall/F1 bằng 0. Endpoint đường PR làm diện tích hình thang cao; không coi baseline này phát hiện lớp hiếm tốt. Logistic không cân bằng có F1 bằng 0 ở ngưỡng .5. Logistic balanced phát hiện nhiều nhãn 1 hơn nhưng precision thấp; Random Forest có F1 mean cao hơn trong nhóm hiển thị song không có PR-AUC/AP cao nhất. Các độ đo trả lời các đánh đổi khác nhau.

## 2. Quét số chiều k và kiểm định ghép cặp

![PCA theo k](../../results/results_report/k_curves.png)

Trong 20 k cố định được khảo sát, k=13 có PR-AUC mean lớn nhất quan sát: 0.197138 ± 0.048437; full: 0.196092 ± 0.048616. Không chọn k chỉ theo cực trị hậu nghiệm này. k thấp, đặc biệt k=2, giảm mạnh PR-AUC/AP; đường cong về gần full khi giữ thêm chiều. Các k cao trùng nhiều kết quả; không diễn giải các cấu hình trùng như bằng chứng độc lập.

Kiểm định 022 ghép bằng fold_id: 28 ứng viên × PR-AUC/F1 = 56 so sánh, một family Holm; mốc full balanced. Có 12 quyết định danh nghĩa p_Holm<.05 trên cả hai độ đo, bao gồm chênh lệch bất lợi và baseline endpoint. Không gọi đây là số mô hình thắng. [Bảng p-value](../../results/results_report/wilcoxon.csv); [phương pháp và giới hạn chi tiết](k_findings.md).

Wilcoxon yêu cầu hiệu số độc lập và đối xứng; fold CV lặp dùng chung dữ liệu nên giới hạn độc lập vẫn còn. Holm không khắc phục phụ thuộc CV hoặc chọn k sau xem kết quả. p lớn không chứng minh tương đương; p nhỏ không chứng minh thắng trên dữ liệu mới. Toàn hiệu số làm tròn bằng 0 được ghi riêng, không chạy kiểm định và quy ước p=1 bảo thủ.

## 3. BMI thiếu — hai cohort phải đọc riêng

Common observed-BMI: chỉ so các phương pháp trên cùng mẫu evaluation có BMI. Không dùng chênh lệch với bảng all để tuyên bố cải thiện.

| config_id | pr_auc_trapezoid | average_precision | f1 |
| --- | --- | --- | --- |
| bmi_drop_rows_full | 0.200380 ± 0.058884 | 0.209916 ± 0.059702 | 0.209215 ± 0.021685 |
| bmi_drop_rows_pca90 | 0.180486 ± 0.048886 | 0.190841 ± 0.050113 | 0.201387 ± 0.019984 |
| bmi_median_full | 0.190263 ± 0.057969 | 0.201071 ± 0.059016 | 0.210925 ± 0.021929 |
| bmi_median_pca90 | 0.179079 ± 0.048762 | 0.188966 ± 0.050098 | 0.203370 ± 0.020135 |
| bmi_age_group_full | 0.191943 ± 0.059310 | 0.202589 ± 0.060572 | 0.210613 ± 0.022145 |
| bmi_age_group_pca90 | 0.179490 ± 0.051311 | 0.189381 ± 0.052520 | 0.204361 ± 0.020276 |
| bmi_median_indicator_full | 0.191594 ± 0.058031 | 0.202736 ± 0.059633 | 0.215411 ± 0.023347 |
| bmi_median_indicator_pca90 | 0.179020 ± 0.048423 | 0.189098 ± 0.049868 | 0.203767 ± 0.020172 |

Drop-row loại 113–131 mẫu train/fold, trong đó 21–27 nhãn dương. Common evaluation có 777–795 mẫu, loại 23–41 mẫu/fold. Việc bỏ BMI thiếu làm mất ca dương; không chỉ là thay bộ điền khuyết.

All evaluation: chỉ các phương pháp điền khuyết; drop-row không có mặt. Giữ bảng riêng để tránh so khác quần thể.

| config_id | pr_auc_trapezoid | average_precision | f1 |
| --- | --- | --- | --- |
| bmi_median_full | 0.195822 ± 0.047896 | 0.205850 ± 0.048952 | 0.231684 ± 0.016311 |
| bmi_median_pca90 | 0.187324 ± 0.042541 | 0.197019 ± 0.043688 | 0.224573 ± 0.015860 |
| bmi_age_group_full | 0.196331 ± 0.048136 | 0.206276 ± 0.049514 | 0.231196 ± 0.016949 |
| bmi_age_group_pca90 | 0.187259 ± 0.044061 | 0.196889 ± 0.045056 | 0.225480 ± 0.015739 |
| bmi_median_indicator_full | 0.203683 ± 0.045273 | 0.214503 ± 0.045635 | 0.236361 ± 0.018085 |
| bmi_median_indicator_pca90 | 0.187685 ± 0.042412 | 0.197561 ± 0.043655 | 0.224992 ± 0.015689 |

Các cột khoảng số mẫu, số nhãn dương và số chiều đầy đủ được giữ trong hai CSV BMI. Hiện vật BMI được kiểm tra hash qua báo cáo 021; không chạy lại mô hình hoặc tuyên bố kiểm định BMI mới ở bước 028.

## 4. Hiệu chuẩn PAVA — cải thiện và đánh đổi

Thiết kế 026 fit preprocessor/PCA/LDA/Logistic chỉ trên model-fit 1962 mẫu; calibration 654 mẫu với 32 ca dương; threshold-validation 654–655 mẫu. PAVA dùng trọng số đơn vị trên calibration riêng. Không dùng nhãn evaluation để fit PAVA hoặc chọn ngưỡng.

| config_id | calibration | brier | pr_auc_trapezoid | average_precision | precision | recall | f1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| full | none | 0.175456 ± 0.007590 | 0.201601 ± 0.047394 | 0.211181 ± 0.048114 | 0.132934 ± 0.011393 | 0.832256 ± 0.069349 | 0.229113 ± 0.018778 |
| full | pava | 0.043643 ± 0.002303 | 0.214642 ± 0.065412 | 0.178987 ± 0.036266 | 0.191925 ± 0.291840 | 0.028308 ± 0.046122 | 0.045662 ± 0.070813 |

![Brier và PR-AUC theo k](../../results/results_report/brier_pr_auc_by_k.png)

Hiệu số ghép full, sau−trước PAVA: Brier -0.131813 ± 0.008314; PR-AUC hình thang 0.013040 ± 0.031795; AP -0.032194 ± 0.021412; recall ở .5 -0.803949 ± 0.085576. Đây là mean/std của hiệu số cùng fold, không suy ra bằng cách trừ các std và không có kiểm định mới.

Full Brier giảm nhưng AP giảm, dù PR-AUC hình thang tăng; recall ở .5 giảm từ khoảng .832256 xuống .028308. Vì vậy không kết luận PAVA luôn cải thiện phân loại. Thang score thay đổi làm ngưỡng .5 tạo quyết định khác; cần đánh giá riêng hiệu chuẩn, xếp hạng và ngưỡng. Trong lớp hiếm, Brier thấp cũng cần đọc cùng tỷ lệ nhãn và các độ đo khác.

![Reliability ở k=2,12,21](../../results/results_report/reliability.png)

Đường chéo là hiệu chuẩn lý tưởng. Điểm bin có ít mẫu có thể dao động mạnh; xem số mẫu bin từng fold trong `results/calibration_study/reliability.csv`. Hình gộp evaluation lặp, một hồ sơ xuất hiện nhiều lần; không phải kiểm định trên các bệnh nhân độc lập hoặc bằng chứng hiệu chuẩn đã hoàn hảo.

## 5. Ngưỡng theo chi phí giả định

Chi phí=(FP+r×FN)/n, TP/TN=0. Mỗi fold chọn ngưỡng trên threshold-validation rồi chấm outer evaluation. Ba tỷ số dưới đây được cố định để minh họa; CSV giữ đủ 96 tỷ số và 22 cấu hình, không chọn tỷ số sau xem evaluation để tuyên bố tối ưu.

| config_id | calibration | cost_ratio_fn_fp | selected_threshold | evaluation_cost | recall | precision |
| --- | --- | --- | --- | --- | --- | --- |
| full | none | 5 | 0.709810 ± 0.069758 | 0.231847 ± 0.021024 | 0.313795 ± 0.170203 | 0.210726 ± 0.088512 |
| full | none | 20 | 0.509888 ± 0.041628 | 0.445783 ± 0.063514 | 0.804103 ± 0.099317 | 0.135910 ± 0.017965 |
| full | none | 100 | 0.343641 ± 0.080294 | 0.770835 ± 0.257587 | 0.941641 ± 0.066649 | 0.089057 ± 0.016151 |
| full | pava | 5 | 0.272992 ± 0.200389 | 0.237474 ± 0.018193 | 0.286564 ± 0.200478 | 0.169790 ± 0.091034 |
| full | pava | 20 | 0.066318 ± 0.032323 | 0.465001 ± 0.074206 | 0.811128 ± 0.125990 | 0.129022 ± 0.026843 |
| full | pava | 100 | 0.020117 ± 0.016102 | 0.774533 ± 0.212704 | 0.952744 ± 0.053335 | 0.083316 ± 0.017900 |

![Chi phí và recall theo tỷ số FN/FP](../../results/results_report/cost_full.png)

Tại r=20, full chưa hiệu chuẩn có cost mean khoảng .445783, sau PAVA khoảng .465001: Brier tốt hơn không bảo đảm chi phí thấp hơn. Tăng r ưu tiên tránh FN và thường tăng recall, đồng thời có thể tăng FP. Không so cost giữa r khác nhau như cùng một mục tiêu, vì hàm chi phí đã đổi.

Mean ngưỡng chỉ mô tả 25 chính sách, không phải một ngưỡng chung để đưa vào ứng dụng. Phương án không cảnh báo có thể dùng sentinel >1; CSV gốc thresholds.csv giữ cờ no_alert_policy, còn cost_summary.csv ghi tỷ lệ fold chọn chính sách này tại no_alert_policy_mean. Không làm tròn sentinel thành 1 để dự đoán. Tỷ số này là giả định khảo sát, chưa được xác nhận bằng chi phí thực tế.

## Dự thảo kết luận

Trên development hiện có, giảm chiều vừa phải có thể cho độ đo gần full trong các lượt chia đã khảo sát; giảm xuống rất ít chiều mất tín hiệu phân biệt. Giữ phương sai cao không tự chứng minh giữ nhãn hiếm tốt nhất. LDA một chiều là phương án gọn đáng mô tả, nhưng không có đủ bằng chứng độc lập để chọn một cấu hình thắng.

Cân bằng lớp hỗ trợ recall nhưng precision vẫn thấp. PAVA cải thiện Brier trong thí nghiệm này, đồng thời bộc lộ giảm AP và recall ở ngưỡng cố định. Chọn ngưỡng phải gắn mục tiêu FP/FN và được đánh giá tách khỏi dữ liệu chọn ngưỡng. BMI thiếu ảnh hưởng cả số lượng và thành phần nhãn nếu bỏ dòng.

## Giới hạn, thất bại và hướng mở rộng

- Chưa chấm test cuối; chưa có kiểm định trên dữ liệu ngoài, dữ liệu theo thời gian hoặc đánh giá triển khai thực tế.
- CV lặp phụ thuộc; mean±std không phải CI. Chọn k/siêu tham số và đọc nhiều độ đo gây thiên lệch lựa chọn; không khẳng định thắng.
- Precision thấp, baseline không cân bằng bỏ hết nhãn dương ở .5, PCA ít chiều suy giảm, PAVA giảm recall .5/AP và có trường hợp tăng cost là các kết quả bất lợi cần giữ trong báo cáo.
- Chỉ 32 ca dương để fit PAVA/fold; bin thưa, score đồng hạng và nội suy có thể làm AP/PR-AUC khác nhau. Chưa khảo sát độ nhạy đủ với cỡ calibration hoặc phương pháp hiệu chuẩn khác.
- Chưa chọn cấu hình triển khai. Bước sau cần khóa quy tắc chọn cấu hình/ngưỡng trên development, đánh giá lồng phù hợp nếu tiếp tục chọn, rồi chỉ chấm final holdout sau khi khóa quy trình.
- Có thể khảo sát calibration khác, kiểm tra độ ổn định lợi ích của chỉ báo BMI thiếu trên dữ liệu mới, độ ổn định theo nhóm và độ nhạy tỷ số chi phí; đây là hướng tiếp, chưa phải kết quả đã làm.

## Nguồn và tái tạo

[Manifest đầu ra và SHA256](../../results/results_report/manifest.json) ghi hash mọi nguồn đã đọc, mã tổng hợp và hiện vật. Nguồn chính: 022/020; mở rộng BMI: 021; hiệu chuẩn/ngưỡng: 026. Giữ nguyên byte các kết quả lịch sử. 028 kiểm tra lại toàn bộ checkpoint 026 chỉ đọc; kiểm tra manifest và nguồn dự đoán đã audit của 022; BMI kiểm tra báo cáo/hash hiện vật và nguồn tổng hợp, không tuyên bố audit lại dự đoán từng dòng BMI.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m analysis.tong_hop_ket_qua
```

Bản đầy đủ xuất tại `results/results_report/report.md`; bản đọc trong docs tại `docs/analysis/results_findings.md`. Hai bản có cùng nội dung phân tích, đường dẫn tương đối điều chỉnh theo vị trí. Chưa cập nhật giao diện, chưa thay model/score/ngưỡng ứng dụng.
