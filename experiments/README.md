# experiments

`cau_hinh.py` giữ cấu hình 5 fold, lặp 5 lần với seeds 20262027–20262031.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m experiments.chia_fold
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_chia_fold.py" -v
```

`chia_fold.py` chỉ tạo bộ chia phân tầng trong development của holdout đã lưu.
Không fit tiền xử lý, chọn tham số/ngưỡng, huấn luyện hoặc đánh giá mô hình.
Nguồn CSV và bản holdout phải khớp SHA-256. Mỗi lần lặp đánh giá mỗi mẫu
development đúng một lần; train/evaluation không trùng và không chứa test cuối.

`data/splits/cv_5x5.json` lưu chỉ số evaluation toàn cục và thứ tự development.
Train là phần bù evaluation trong development, giữ nguyên thứ tự development.
Dùng `nap_cac_fold()` để kiểm tra nguồn và khôi phục 25 cặp train/evaluation;
không tự tạo lại fold riêng cho từng mô hình. `fold_id` dùng ghép cặp so sánh sau này.
Chạy lại cùng bản chia giữ nguyên JSON; khác nguồn/cấu hình/phiên bản sẽ báo lỗi,
không ghi đè. Phiên bản lúc tạo được lưu để truy vết; đọc lại chỉ số không chạy lại splitter.

Tóm tắt: `results/validation/cv_5x5_summary.csv`. Dữ liệu hiện tại có 4.088 mẫu
development; train mỗi fold 3.270 hoặc 3.271, evaluation 817 hoặc 818,
dương evaluation 39 hoặc 40. Không sử dụng test cuối.

## Runner Logistic cấu hình cố định

```powershell
.\.venv\Scripts\python.exe -X utf8 -m experiments.chay --so-fold 1
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_chay_cv.py" -v
```

`chay.py` tạo mới BoTienXuLy và LogisticNumpy cho từng fold. Chỉ fit train,
transform evaluation rồi tính metrics từ xác suất liên tục. Cấu hình đặt trước
trong `cau_hinh.py`: L2=0.1, balanced từ nhãn train, ngưỡng 0.5, không hiệu chuẩn.
Đây là kiểm tra cấu hình cố định, không phải kết quả cấu hình tối ưu.

Mặc định chỉ chạy một fold và ghi `results/cv/logistic_fixed_01_folds/`:
report.json có hash CSV/holdout/CV, cấu hình, phiên bản, trạng thái hoàn tất;
fold_metrics.csv có counts/metrics riêng; predictions.csv có fold_id, vị trí CSV,
nhãn và xác suất để kiểm toán metrics. Không lưu bundle hoặc thay mô hình API.
Chạy lại cùng số fold sẽ cập nhật ba hiện vật trong thư mục đó.

Tùy chọn `--so-fold 25` chạy đủ cùng cấu hình, ghi thư mục `logistic_fixed_25_folds`.
Chỉ khi đủ 25 fold mới tổng hợp mean và sample std (ddof=1). Đây là mô tả độ biến
thiên của các fold có phụ thuộc, không phải sai số chuẩn. Một fold chưa hội tụ
hoặc nguồn bị đổi trong lúc chạy làm runner báo lỗi, không ghi lượt chạy thành công.
Đã chạy đủ 25 fold trên CSV thật; kết quả tại `results/cv/logistic_fixed_25_folds/`.
Xem bảng tóm tắt và giới hạn tại `results/cv/README.md`.

## Thiết kế inner tuning (chưa triển khai)

Khi thêm cấu hình được tuning: chia 3-fold phân tầng chỉ bên trong outer train,
lưu seed/chỉ số và danh sách ứng viên trước khi chạy. Với mỗi ứng viên và inner
fold, tạo mới imputer/encoder/scaler/projection/model, fit inner train rồi chấm
PR-AUC hình thang trên inner validation. Không tái sử dụng bộ tiền xử lý đã fit
outer train để chấm inner validation. Chọn mean inner PR-AUC lớn nhất; quy tắc
hòa phải khai báo trước cùng danh sách ứng viên. Fit lại chuỗi với cấu hình đã
chọn trên outer train, sau đó chỉ đánh giá outer evaluation một lần.

Nếu tối ưu ngưỡng/hiệu chuẩn, phải tách calibration/threshold-validation bên
trong outer train theo `docs/EXPERIMENT_PROTOCOL.md`; không dùng outer evaluation.
Runner hiện tại không chạy inner tuning, không chọn k, không hiệu chuẩn và không
tìm ngưỡng. Baseline có inner tuning được bổ sung ở runner pilot bên dưới;
chưa có so sánh PCA/LDA hoặc Wilcoxon.

## Baseline pilot — DA01-018

```powershell
.\.venv\Scripts\python.exe -X utf8 -m experiments.baseline_pilot
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_baselines.py" -v
```

Đây là runner riêng với inner tuning đã triển khai; `chay.py` phía trên vẫn giữ
cấu hình Logistic cố định. Pilot chỉ dùng r01_f01, không chạy đủ 25 outer fold.
Cùng ba inner fold cho mỗi họ có tuning, ba ứng viên mỗi họ, chọn mean PR-AUC
hình thang; hòa trong 1e-12 ưu tiên ứng viên đứng trước. Mọi thông số học từ dữ
liệu chỉ fit trên inner train tương ứng, sau đó refit trên outer train. Không
dùng outer evaluation để chọn tham số, ngưỡng hoặc hiệu chuẩn.

Bốn baseline: toàn âm, Logistic NumPy không trọng số, Logistic sklearn balanced,
RF balanced. Cấu hình tập trung ở `cau_hinh.py`; chi tiết trong
`docs/notes/TRI_13_BASELINES.md`. Hiện vật ghi vào `results/baselines/pilot_r01_f01/`.
Chạy lại cập nhật kết quả cùng đường dẫn. Chưa có kết quả so sánh cuối hoặc PCA/LDA.

## Runner 29 cấu hình — DA01-020

```powershell
.\.venv\Scripts\python.exe -X utf8 -m experiments.chay_day_du --so-fold 1
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_chay_day_du.py" -v
```

Bốn baseline, weighted LR full, PCA k=2..21, PCA variance80/90/95 và LDA 1D;
tổng 29 cấu hình. Inner tuning train-only, cùng outer/inner fold. Có checkpoint
theo outer fold với hash mã/nguồn và kiểm toán metrics từ score khi chạy tiếp.
Sau kiểm tra có thể chạy `--so-fold 25` để tiếp tục; không fit lại fold đã lưu hợp lệ.

`results/fold_metrics.csv` chứa các dòng thực sự hoàn tất. Đọc trạng thái
`results/experiments/full_cv/run.json`: chỉ complete=true khi mỗi cấu hình đủ 25
fold, tổng 725 dòng. Một fold có 29 dòng, chưa phải kết quả cuối. Tuning, mẫu
dự đoán và metadata từng fold nằm trong thư mục `folds/`. Chi tiết thiết kế,
phân công và giới hạn: `docs/notes/TRI_14_THI_NGHIEM.md`.

## Khảo sát BMI — DA01-021

```powershell
.\.venv\Scripts\python.exe -X utf8 -m experiments.khao_sat_bmi --so-fold 1
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_khao_sat_bmi.py" -v
```

Bốn phương án BMI x full/PCA90: tám cấu hình dùng cùng outer/inner split.
Tuning L2 trên inner validation có BMI quan sát; thống kê điền, scaler, PCA,
model học riêng trong train. Bảng chính cùng evaluation có BMI quan sát cho
cả bốn phương án; bảng bổ sung toàn evaluation chỉ cho ba phương án điền.
Không gộp hai cohort trong cùng summary hoặc kết luận so trực tiếp với drop_rows.

Đầu ra `results/bmi_cv/` có checkpoint và counts rõ ràng. Tổng 14 nhóm metrics/cohort
mỗi fold, cần 350 dòng cho 25 fold. Sau kiểm tra dùng `--so-fold 25` để chạy tiếp.
Thiết kế/giới hạn: `docs/notes/DA01_021_BMI_SO_SANH.md`. Chưa nối vào màn So sánh.
