# DA01-016 — Metrics và bộ chia fold

Phụ trách theo kế hoạch: Cao Minh Luân. Trí hỗ trợ triển khai và kiểm tra để
tiếp tục DA01-017; AI hỗ trợ mã, kiểm thử và tài liệu. Chưa nghiệm thu task.

## Bước đầu: metrics

`models/metrics.py` tự tính confusion counts, precision/recall/F1, đường PR,
PR-AUC hình thang và AP. Nhãn dương là 1, score >= threshold được đoán dương.
Gom toàn bộ ties trước tính TP/FP; endpoint PR là precision=1, recall=0.
Mẫu số 0 của metrics nhãn trả 0. Không có nhãn dương thì PR báo lỗi rõ ràng.

Ví dụ tổng hợp bốn mẫu y=[0,0,1,1], score=[0.1,0.4,0.35,0.8], threshold=0.5:
TP=1, FP=0, TN=2, FN=1; precision=1, recall=0.5, F1=2/3,
PR-AUC hình thang=19/24≈0.791667; AP=5/6≈0.833333.
Hai AUC/AP không được đặt cùng tên hoặc thay thế cho nhau.

AI chạy ví dụ và năm kiểm thử: OK. Kiểm thử gồm nghiệm tay, điểm hằng,
hoán vị mẫu trong ties, trường hợp đúng ngưỡng, đầu vào sai, dữ liệu tổng hợp
và đối chiếu đường PR/AUC/AP/metrics với sklearn.
Trí đã trực tiếp chạy ví dụ và năm kiểm thử metrics: OK (ảnh terminal).

## Bộ chia CV 5 x 5

`experiments/cau_hinh.py` giữ seeds 20262027–20262031 và 5 fold/lần lặp.
`experiments/chia_fold.py` dùng StratifiedKFold chỉ trong development của holdout
đã kiểm tra hash. Lưu evaluation indices toàn cục trong `data/splits/cv_5x5.json`;
train được khôi phục bằng phần bù theo thứ tự development. Không ghi lặp train
25 lần. Dùng cùng fold_id/chỉ số cho tất cả cấu hình khi so sánh ghép cặp.

Kiểm tra mỗi lần lặp phủ development đúng một lần ở evaluation; không trùng
train/evaluation, không chứa test cuối, đủ hai lớp và giữ phân tầng. JSON khác
nguồn/cấu hình/phiên bản không được ghi đè; CSV gốc và holdout không bị sửa.

AI chạy CLI và bốn kiểm thử bộ chia: OK. Kết quả thực: development 4.088,
25 fold, train 3.270/3.271, evaluation 817/818 (dương 39/40), số mẫu test cuối
được dùng bằng 0. Báo cáo `results/validation/cv_5x5_summary.csv` có 25 dòng fold.
Kiểm thử gồm phân hoạch/phân tầng/tái lập, không ghi đè, từ chối hash/chỉ số sai
và đặc trưng test cuối không ảnh hưởng bộ chia.
Trí đã trực tiếp chạy bộ chia và bốn kiểm thử: OK (ảnh terminal).

## Runner cấu hình cố định — kiểm tra một fold

`experiments/chay.py` tạo mới tiền xử lý và Logistic cho từng fold; cấu hình
L2=0.1, balanced, ngưỡng 0.5 được đặt trước trong `cau_hinh.py`. Không tuning,
không hiệu chuẩn, không projection. Kiểm tra hash trước fit và so nội dung nguồn
sau chạy; không dùng mẫu test cuối. Chưa hội tụ thì báo lỗi, không ghi lượt thành công.

AI đã chạy một fold thật r01_f01: train 3270, evaluation 818, hội tụ sau 435 bước;
precision 0.131274, recall 0.850000, F1 0.227425, PR-AUC hình thang 0.205139,
AP 0.220273. Đây chỉ là kiểm tra luồng, không phải kết quả tổng hợp 25 fold.
Hiện vật: `results/cv/logistic_fixed_01_folds/` chứa report JSON, metrics CSV
và dự đoán từng mẫu evaluation. Không lưu bundle hay đổi mô hình dự đoán của app.

AI chạy bốn kiểm thử runner: OK. Bao gồm 25 fold trên fixture tổng hợp, fit mới
đúng train từng fold, mean/std ddof=1, metrics khớp dự đoán, nguồn không bị sửa,
thay đặc trưng evaluation/test không đổi hệ số train, từ chối hash sai hoặc chưa
hội tụ. Trí đã trực tiếp chạy runner một fold và bốn kiểm thử: OK (ảnh terminal).

Thiết kế inner tuning được mô tả tại `experiments/README.md`: chia bên trong
outer train, fit toàn chuỗi riêng trên inner train, chọn bằng inner validation,
refit outer train rồi chấm outer evaluation. Runner hiện tại dùng cấu hình cố định,
chưa triển khai tuning. Chưa chạy baseline, PCA/LDA hoặc Wilcoxon.

## Lượt chạy đủ 25 fold

Trí đã chạy `python -X utf8 -m experiments.chay --so-fold 25`, hoàn tất cả 25
fold (ảnh terminal). Báo cáo trên đĩa xác nhận tất cả hội tụ, n_test_used=0.
Kết quả tại `results/cv/logistic_fixed_25_folds/`: 25 dòng metrics và 20.440
dự đoán evaluation (4.088 mẫu development xuất hiện một lần ở mỗi lần lặp).

Mean ± sample std trên 25 fold:

| Metric | Mean | Std (ddof=1) |
|---|---:|---:|
| Precision | 0.133958 | 0.010032 |
| Recall | 0.837231 | 0.059029 |
| F1 | 0.230876 | 0.016569 |
| PR-AUC hình thang | 0.200469 | 0.048054 |
| AP | 0.210583 | 0.049083 |

AI kiểm tra lại hash ba nguồn CSV/holdout/CV, chỉ số/nhãn của 20.440 dự đoán,
tính lại metrics từ score và đối chiếu cả JSON/CSV, mean/std: đều khớp.
AI chạy toàn bộ 109 kiểm thử dự án: OK. Trí cũng trực tiếp chạy toàn bộ
109 kiểm thử: OK, 6.313 giây (ảnh terminal). Không diễn giải các fold phụ thuộc
như 25 mẫu thực nghiệm độc lập.

Đây là kết quả development CV của một cấu hình Logistic cố định, chưa phải
so sánh đầy đủ hoặc kết quả test cuối. Notebook tổng hợp để trình bày sẽ bổ sung
sau các thí nghiệm; dữ liệu kết quả gốc đã được lưu độc lập với terminal.

Tham khảo:

- [precision_recall_curve](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_curve.html)
- [average_precision_score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html)
