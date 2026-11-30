# DA01-020 — Quét PCA/LDA và baseline trên cùng 25 fold

Phụ trách theo kế hoạch: Cao Minh Luân. Trí hỗ trợ thực hiện để tạo đầu vào cho
DA01-021 của Trí; AI hỗ trợ mã, kiểm thử và tài liệu. Chưa nghiệm thu nhiệm vụ.

## Phân tích nhiệm vụ

DA01-018 đã có bốn baseline và pilot inner tuning; DA01-016 có metrics và bộ chia
25 fold. DA01-020 cần chạy cùng bộ chia cho MỖI cấu hình bắt buộc, không dùng
evaluation chọn tham số/ngưỡng. Đầu ra bảng từng fold sẽ phục vụ DA01-021
(khảo sát BMI/màn so sánh) và DA01-022 (mean/std, kiểm định ghép cặp).

`experiments/chay_day_du.py` bổ sung 29 cấu hình:

- 4 baseline: toàn âm, Logistic NumPy không trọng số, Logistic sklearn balanced, RF balanced.
- Logistic NumPy balanced đầy đủ 21 đặc trưng.
- PCA k=2..21 + Logistic NumPy balanced: 20 cấu hình.
- PCA giữ >=80/90/95% phương sai train + Logistic NumPy balanced: 3 cấu hình.
- Fisher LDA 1D, ridge cố định 1e-6 + Logistic NumPy balanced.

Cần 29 x 25 = **725 dòng metrics**, mỗi config_id đủ 25 fold_id, mới công bố
complete=true. Thử một outer fold chỉ có 29/725 dòng; không phải hoàn thành task.
Preset phương sai chọn số chiều riêng từ train từng inner/outer fold, không lấy
k của outer train áp vào inner validation. PCA k cố định vẫn giữ đủ k kể cả
chiều phương sai gần 0; không tự đổi k theo rank. PCA không whitening.

## Chống rò rỉ và ngân sách tuning

Mỗi outer fold có cùng inner 3-fold phân tầng, seed=outer_seed+fold. Mỗi họ
có tuning dùng 3 ứng viên: Logistic L2=0.01/0.1/1; RF cấu hình đã đặt ở DA01-018.
Tiền xử lý, PCA và LDA fit riêng trên train tương ứng; LDA chỉ nhìn nhãn train.
Cache ma trận đã biến đổi trong cùng inner fold để dùng chung giữa ứng viên;
không dùng outer train fit để tính điểm inner validation. Chọn mean inner
PR-AUC hình thang; hòa trong 1e-12 ưu tiên ứng viên trước. Sau đó refit outer
train và đánh giá outer evaluation. Toàn âm không tuning.

Ngưỡng 0.5 cố định, không calibration hoặc threshold search. Balanced weights
tính từ nhãn mỗi lượt train; sklearn C khớp objective NumPy. Chưa hội tụ thì
dừng, không ghi checkpoint hoàn tất. Số ứng viên/fold bằng nhau không bảo đảm
chi phí hoặc không gian tìm kiếm tương đương hoàn toàn.

## Chạy tiếp và hiện vật

```powershell
.\.venv\Scripts\python.exe -X utf8 -m experiments.chay_day_du --so-fold 1
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_chay_day_du.py" -v
```

Sau khi kiểm tra một fold có thể chạy `--so-fold 25`. Runner in tiến độ mỗi
cấu hình, lưu sau khi đủ 29 cấu hình của một outer fold. Dừng giữa fold chưa
lưu thì phải chạy lại fold đó, các fold đã hoàn tất được tái dùng sau kiểm tra.
Giới hạn thread tính toán là 1 để tránh quá tải BLAS; không phải benchmark tốc độ.
Thời gian mỗi row gồm tuning và final model, không chia chi phí tạo cache PCA/LDA
dùng chung; thời gian toàn outer fold được ghi riêng trong checkpoint.

`results/experiments/full_cv/identity.json` khóa hash CSV/holdout/CV, phiên bản
Python/thư viện, danh sách cấu hình và SHA-256 các file mã liên quan. Khác bất kỳ
phần nào thì từ chối trộn kết quả. Không xóa identity/checkpoint để bỏ qua lỗi.
Nếu cần đổi protocol, phải dùng bộ kết quả/phiên bản riêng có ghi nhận.

Mỗi `folds/rXX_fYY.json` lưu tuning, chỉ số inner và metadata; CSV cùng tên lưu
score từng mẫu/config. File dự đoán phải khớp hash, đúng chỉ số/nhãn/ngưỡng và
metrics tính lại. Dữ liệu ghi qua file tạm rồi replace; checkpoint JSON ghi cuối.
Runner kiểm tra nguồn/mã không đổi trong quá trình chạy. Tệp đang ghi dở không
được xem là checkpoint hoàn tất.

Bảng tổng hợp `results/fold_metrics.csv` và bản cùng nội dung ở
`results/experiments/full_cv/fold_metrics.csv`. `run.json` ghi số dòng thực có,
số fold từng cấu hình và complete. Các score từng fold nằm trong thư mục folds;
không gộp nửa triệu dự đoán thành một file quá lớn. Không ghi bundle hoặc đổi app.

## Giới hạn

Quét k là khảo sát; không gọi cấu hình k có điểm outer cao nhất là hiệu năng độc
lập sau chọn k. Chưa chạy kiểm định/Wilcoxon hoặc công bố mô hình thắng ở bước này.
Các fold phụ thuộc; baseline score hằng có PR-AUC hình thang phụ thuộc endpoint,
cần đọc cùng AP và confusion counts. Chưa dùng test cuối hoặc khảo sát BMI.

## Kết quả bước kiểm tra đầu tiên

AI đã chạy đủ 29 cấu hình trên r01_f01: 29/725 dòng metrics, 23.722 score,
complete=false, test cuối 0. Chạy lại kiểm tra checkpoint thành công và không fit
lại fold đã lưu. AI chạy năm kiểm thử mới `test_chay_day_du.py`: OK; gồm đủ danh
sách 29 cấu hình, số lượng partial chưa được nhận là complete, checkpoint resume
không fit, chỉ số inner/outer train đúng, thay evaluation/test không đổi tuning,
hash sai chặn trước fit và từ chối checkpoint/identity bị sửa.
Các kiểm thử rò rỉ/resume chạy 5 cấu hình đại diện trên fixture để giảm chi phí;
CLI trên CSV thật đã kiểm tra toàn bộ 29 cấu hình một fold. Trí đã trực tiếp
chạy kiểm tra checkpoint một fold và năm kiểm thử mới: OK, 8.508 giây (ảnh terminal).
AI chạy toàn bộ 133 kiểm thử dự án: OK.

## Lượt chạy đầy đủ của Trí

Trí chạy `python -X utf8 -m experiments.chay_day_du --so-fold 25`, kết thúc
725/725 record, complete=true, test cuối 0 (ảnh terminal r05_f05).
AI chạy lại để kiểm toán toàn bộ 25 checkpoint: hash nguồn/mã/dự đoán, chỉ số,
nhãn, ngưỡng và metrics tính lại đều khớp; không fit lại mô hình.

Kiểm toán bổ sung xác nhận 29 config_id, mỗi cấu hình đúng 25 fold_id duy nhất,
725 dòng tổng hợp và 592.760 dự đoán. CSV tổng hợp khớp checkpoint; các inner
split phân hoạch đúng outer train, mean điểm inner khớp và tham số chọn tuân
quy tắc hòa đã khai báo. Báo cáo `results/validation/thi_nghiem_day_du.json`.

Trí đã chạy toàn bộ 133 kiểm thử dự án: OK, 21.116 giây (ảnh terminal).
Đã đủ record thực nghiệm DA01-020. Chờ commit/PR và review;
chưa tự đánh dấu nhiệm vụ Done. Chưa kết luận cấu hình tốt
nhất, chưa tính Wilcoxon; DA01-021/022 sẽ đọc bộ hiện vật đã kiểm tra này.
