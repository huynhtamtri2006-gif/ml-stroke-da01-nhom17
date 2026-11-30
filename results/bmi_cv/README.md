# DA01-021 — Khảo sát xử lý BMI thiếu

```powershell
.\.venv\Scripts\python.exe -X utf8 -m experiments.khao_sat_bmi --so-fold 1
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_khao_sat_bmi.py" -v
```

Sau khi kiểm tra, chạy `--so-fold 25` để tiếp tục các fold còn lại. Không sửa mã
hoặc nguồn khi đang chạy. Runner giữ checkpoint và kiểm tra trước khi dùng lại.
Khác nguồn/cấu hình/mã/phiên bản sẽ báo lỗi, không trộn hoặc ghi đè.

## Hai phạm vi đánh giá phải tách biệt

| Cohort | Phương án có kết quả | Ý nghĩa |
|---|---|---|
| observed_bmi_common | Bỏ dòng, trung vị, nhóm tuổi, trung vị+cờ thiếu | Cùng mẫu evaluation có BMI quan sát cho cả bốn cách |
| all_evaluation | Trung vị, nhóm tuổi, trung vị+cờ thiếu | Toàn evaluation của ba cách điền, gồm mẫu BMI thiếu |

Mỗi phương án có Logistic balanced full và PCA90 + Logistic balanced. Bảng
chính có 8 nhóm, bảng bổ sung 6 nhóm, tổng 14 nhóm metrics/cohort mỗi outer fold.
**Cần 350 dòng cho đủ 25 fold.** Không gộp hai cohort khi tính mean/std hoặc
so trực tiếp điểm của drop_rows với all_evaluation của cách khác.

Trí đã chạy đủ 25 fold: **350/350 dòng, complete=true**, test cuối 0 (ảnh terminal).
AI đọc lại toàn bộ checkpoint và kiểm tra metrics từ score: hợp lệ, không fit lại.
Chưa có kết luận phương án tốt nhất. Đọc `run.json` để biết trạng thái.

## Counts thật ở r01_f01

- Outer train gốc: 3270 mẫu / 159 dương. Drop_rows dùng 3145 / 134,
  loại 125 mẫu và 25 ca dương. Ba cách điền giữ đủ 3270 / 159.
- Evaluation gốc: 818 / 40 dương. Cohort chung có BMI quan sát dùng 789 / 35,
  loại 29 mẫu và 5 ca dương khỏi bảng chính ở cả bốn cách.
- Bảng bổ sung của ba cách điền dùng đủ 818 / 40, không âm thầm loại BMI thiếu.

Chênh lệch số mẫu train là một phần tác động của bỏ dòng. Cohort chung giúp
so cùng evaluation, nhưng chỉ đại diện nhóm có BMI quan sát trong lượt chia này;
không chứng minh hiệu năng trên nhóm thiếu BMI hoặc toàn quần thể.

## Học thống kê và chọn tham số

Nhóm tuổi cố định [0,18), [18,40), [40,60), [60,+inf). Trung vị nhóm chỉ tính từ
BMI quan sát trong train; nhóm trống dùng trung vị toàn train. Cờ bmi_missing
lấy trước điền, không chuẩn hóa; làm số đặc trưng từ 21 lên 22.

Inner 3-fold chỉ trong outer train, cùng chỉ số gốc cho mọi cách. Drop_rows lọc
inner train; các phương án khác fit thống kê riêng inner train. L2=0.01/0.1/1
chọn bằng mean inner PR-AUC hình thang trên cùng inner validation có BMI quan sát.
Hòa trong 1e-12 ưu tiên ứng viên đầu. Bảng bổ sung dùng cùng L2 đã khóa;
không chọn lại bằng outer evaluation. Như vậy tuning hướng vào cohort chính,
không phải tối ưu riêng cho nhóm BMI thiếu.

PCA fit riêng train tương ứng, giữ >=90% phương sai; k có thể đổi giữa phương án
và fold. Metadata còn có k80/90/95, rank, phương sai và thống kê BMI train.
Không dùng test cuối, không calibration, ngưỡng 0.5 cố định.

## Hiện vật

- `identity.json`: hash ba nguồn, mã liên quan, phiên bản, nhóm tuổi, lưới tuning.
- `run.json`: số dòng/cohort/fold hoàn tất, cờ complete, giới hạn.
- `fold_metrics.csv`: metrics, số mẫu/ca dương dùng/bị loại, k PCA và L2 được chọn.
- `folds/rXX_fYY.json`: thống kê BMI/PCA, chỉ số train sau lọc, inner tuning và metrics.
- `folds/rXX_fYY.csv`: nhãn/score/mẫu evaluation theo config/cohort. Mẫu có BMI
  quan sát có thể xuất hiện ở cả hai cohort; đây là hai phạm vi đánh giá, không
  phải các mẫu độc lập để cộng chung.

Checkpoint kiểm tra hash, chỉ số cohort, nhãn, counts, ngưỡng và metrics từ score.
Thay nguồn/mã khi chạy làm dừng, không ghi fold thành công. Một fold chưa đủ lớp
để tính PR-AUC phải báo lỗi, không bỏ fold hoặc thay bằng số 0.

Mean/std tổng hợp, PNG có thanh sai số và CSV từng cohort nằm riêng ở
`results/comparison/`; màn `/so-sanh` chỉ đọc những hiện vật đó. Qua 25 fold,
drop_rows loại 113–131 mẫu train, gồm 21–27 ca dương. Bảng chính loại 23–41
mẫu evaluation, gồm 3–9 ca dương, giống nhau giữa bốn phương án trong mỗi fold.
k90 train đều bằng 9 trên bộ kết quả này; đây là quan sát sau chạy, không quy
tắc cố định cho dữ liệu mới. Chi tiết `docs/notes/DA01_021_BMI_SO_SANH.md`.
