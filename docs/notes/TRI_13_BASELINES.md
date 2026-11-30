# DA01-018 — Baseline và inner tuning

Phụ trách theo kế hoạch: Cao Minh Luân. Trí hỗ trợ triển khai để có dữ liệu đầu
vào cho DA01-021. AI hỗ trợ mã, kiểm thử và tài liệu. Chưa nghiệm thu task.

`models/baselines.py` có bốn baseline: đoán toàn âm, Logistic NumPy không trọng số,
Logistic sklearn balanced và Random Forest balanced. Tất cả nhận cùng 21 đặc trưng
sau tiền xử lý; không projection, ngưỡng 0.5 cố định, chưa calibration.

`experiments/cau_hinh.py` giữ cấu hình: Logistic thử L2 0.01/0.1/1.0;
RF thử max_depth 8/16/None, min_samples_leaf=5, 100 cây, max_features=sqrt,
balanced, n_jobs=1. Mỗi họ có tuning dùng đúng 3 ứng viên x 3 inner fold.
Baseline toàn âm không có tuning. Số lượt fit bằng nhau không có nghĩa chi phí
tính toán hoặc không gian tìm kiếm tương đương hoàn toàn.

`experiments/baseline_pilot.py` dùng outer fold r01_f01 từ bộ chia đã đóng băng.
Inner split phân tầng chỉ trong outer train, seed=outer_seed+fold (20262028).
Fit mới bộ tiền xử lý trên mỗi inner train; tái sử dụng dữ liệu biến đổi của cùng
inner fold giữa các ứng viên để giữ cùng phép so, không dùng outer train fit
trước khi chấm inner validation. Tính trọng số balanced riêng từ nhãn của mỗi
lượt fit. Chọn mean inner PR-AUC hình thang lớn nhất, hòa trong 1e-12 chọn ứng
viên đứng trước. Refit toàn outer train rồi chấm outer evaluation một lần.

Sklearn balanced dùng C=1/(L2*sum(sample_weight)) để cùng objective với NumPy:
weighted mean BCE + L2/2*||w||², không phạt bias. Không dùng C=1/L2 khi chưa
tính normalization. ConvergenceWarning hoặc NumPy chưa hội tụ làm runner dừng.

Pilot ghi report.json, fold_metrics.csv và predictions.csv trong
`results/baselines/pilot_r01_f01/`. Metadata có hash CSV/holdout/CV, phiên bản,
chỉ số outer/inner, cấu hình ứng viên, điểm inner từng lượt và cấu hình thực fit.
Không thay bundle dự đoán hoặc app. Chưa có kết quả đủ 25 fold, PCA/LDA hoặc test cuối.

Lưu ý baseline score=0: precision/recall/F1 bằng 0; AP bằng tỷ lệ dương.
Do quy ước endpoint, PR-AUC hình thang=(1+tỷ lệ dương)/2. Không kết luận baseline
toàn âm tốt chỉ từ chỉ số hình thang này. Đây là lý do phải lưu riêng AP, counts
và metrics theo ngưỡng, không thay AUC bằng AP một cách âm thầm.

AI đã chạy pilot thật: 3270 train, 818 evaluation, test cuối 0. Logistic không
trọng số/balanced đều chọn L2=0.01; RF chọn max_depth=8, min_samples_leaf=5.
PR-AUC/AP/F1 lần lượt: toàn âm 0.524450/0.048900/0;
Logistic NumPy không trọng số 0.210436/0.225589/0;
Logistic sklearn balanced 0.223661/0.232182/0.236934;
RF balanced 0.191254/0.199117/0.242424. Bảng và giới hạn tại `results/baselines/README.md`.

AI chạy sáu kiểm thử `test_baselines.py`: OK. Bao gồm baseline score zero và
PR-AUC/AP đúng quy ước; xác suất balanced sklearn khớp NumPy với MAE<1e-3;
pilot đủ bốn model, cùng mẫu evaluation, metrics khớp từng dự đoán; inner fold
chỉ nằm trong outer train; spy xác nhận tiền xử lý fit inner train trước, outer
train sau; đổi đặc trưng evaluation/test không đổi tuning/tham số chọn; nguồn
không bị ghi, hash sai bị chặn trước fit.

Trí đã trực tiếp chạy baseline pilot: các metrics/tham số chọn khớp kết quả trên,
test cuối được dùng 0. Trí chạy sáu kiểm thử baseline: OK, 8.433 giây (ảnh terminal).
Trí chạy toàn bộ 128 kiểm thử sau bổ sung baseline: OK, 26.484 giây (ảnh terminal).

Tham khảo: [DummyClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.dummy.DummyClassifier.html),
[RandomForestClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html).
