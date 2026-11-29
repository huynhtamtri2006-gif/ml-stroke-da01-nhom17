# models

Metrics: `metrics.py` tự tính TP/FP/TN/FN, precision/recall/F1 cho lớp 1, đường
precision-recall, PR-AUC hình thang và AP bằng NumPy. Chạy ví dụ:
`python -m models.metrics`. Dự đoán dương khi score >= threshold; mẫu số 0 của
precision/recall/F1 trả 0. PR yêu cầu ít nhất một nhãn dương; nếu thiếu thì báo
lỗi để kiểm tra fold, không âm thầm ghi AUC. Điểm phải hữu hạn, có thể là score
âm/dương chứ không bắt buộc nằm trong [0,1].

Gom điểm bằng nhau trước khi tính PR, threshold tăng dần, recall giảm dần, thêm
endpoint precision=1/recall=0 không có threshold tương ứng. Tích phân hình thang
đảo sang recall tăng. AP là tổng bước recall nhân precision, lưu riêng với
PR-AUC hình thang. Với score hằng, AP bằng tỷ lệ dương, còn AUC hình thang theo
endpoint này bằng (1+tỷ lệ dương)/2. Không thay score bằng nhãn trước tính AUC.
Kiểm thử đối chiếu sklearn precision_recall_curve/auc/average_precision_score
và metrics nhị phân với zero_division=0.

`logistic.py` hiện có sigmoid ổn định, trọng số cân bằng từ train và weighted
Logistic loss/gradient và gradient descent bằng NumPy. `LogisticNumpy.fit` học hệ
số, `predict_proba` trả hai cột theo `classes_ = [0, 1]`; `predict` dùng ngưỡng
mặc định 0.5. `huan_luyen_thu.py` huấn luyện demo trên CSV Stroke, chỉ dùng train
trong tập phát triển. `luu_mo_hinh.py` lưu/nạp gói demo; chưa nối vào API.
Chạy ví dụ: `python -m models.logistic`.

Hàm mục tiêu: `sum(s * BCE) / sum(s) + l2 / 2 * ||w||²`, không phạt bias.
Gradient: `X.T @ (s / sum(s) * (p-y)) + l2*w`; bias là tổng sai số có trọng số.
Kiểm thử đạo hàm dùng sai phân hữu hạn, có L2 và trọng số không đồng đều.
Khi đối chiếu sklearn phải khớp cách chuẩn hóa L2/trọng số và bias trước khi so
xác suất. `doi_chieu.py` hiện so sáu cấu hình (không trọng số/cân bằng × L2
0.01/0.1/0.5) trên dữ liệu tổng hợp với 240 mẫu train và 80 mẫu so xác suất.
Chạy `python -m models.doi_chieu` tạo báo cáo thật tại
`results/validation/doi_chieu_logistic.json`.

Với solver lbfgs, dùng `C = 1 / (l2 * sum(sample_weight))` để khớp quy ước L2;
trường hợp không trọng số thì tổng trọng số bằng số mẫu train. Tham khảo
[hàm mục tiêu trong tài liệu sklearn](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression).
MAE xác suất là độ khác biệt giữa hai cách triển khai, không phải sai số dự đoán
so với nhãn thật hoặc hiệu năng trên CSV Stroke.

Optimizer dùng toàn bộ train mỗi bước, thử giảm learning rate theo điều kiện
Armijo. Chỉ ghi `converged_ = True` khi chuẩn gradient <= `tol`; hết `max_iter`
mà chưa đạt sẽ cảnh báo. `loss_history_` gồm loss ban đầu và sau từng cập nhật.
Nếu fit lại bị lỗi, trạng thái mô hình cũ được xóa để tránh dùng nhầm.

Chuẩn bị huấn luyện nền: `fit` nhận `on_progress(info)` để báo bước/loss thật,
`should_stop()` để yêu cầu dừng và `max_seconds` để giới hạn thời gian hợp tác.
Dừng/timeout không giữ mô hình đang học. Chạy minh họa bằng
`python -m models.thu_dung_huan_luyen`; chưa có worker hoặc giao diện nền ở bước này.

Phân công theo kế hoạch: Cao Minh Luân. Triển khai trong phiên của Trí có AI hỗ
trợ; không ghi nhận Luân đã thực hiện.

LDA: `LDANumpy` trong `giam_chieu.py` tính trung bình từng lớp, scatter trong
lớp S_W, scatter giữa lớp S_B, và hướng Fisher một chiều cho nhãn 0/1.
Quy ước covariance `C=S_W/n`, prior thực nghiệm `n_lớp/n`. Hướng giải
`(C + ridge*I)w = mean_1-mean_0`, chuẩn hóa dài 1, chiều dương hướng lớp 0→1;
transform dùng trung bình toàn train. Đây là phép giảm chiều, chưa có classifier.

`ridge=0` dùng giả nghịch đảo trên không gian phương sai dương. Nếu chênh lệch
trung bình có thành phần trong null space, báo cần ridge dương thay vì âm thầm
bỏ tín hiệu đó. Ridge là hệ số cộng vào covariance, không phải hệ số shrinkage
của sklearn. Khi đối chiếu phải khớp quy ước này. Demo yêu cầu ít nhất hai mẫu
train mỗi lớp. Chạy ví dụ sáu hồ sơ bằng `python -m models.thu_lda_minh_hoa`.
Đối chiếu: `python -m models.doi_chieu_lda`, báo cáo tại
`results/validation/doi_chieu_lda.json`. Tham chiếu sklearn solver lsqr, cùng prior
thực nghiệm và covariance. Với ridge dương, dùng estimator covariance sklearn
cộng ridge*I cho mỗi lớp; không đánh đồng ridge với shrinkage. So cosine tuyệt
đối của hướng đơn vị, yêu cầu >=0.999. lsqr không có transform; phép chiếu tham
chiếu được tính rõ từ coef_ sau chuẩn hóa và cùng trung bình train.
Khảo sát LDA trên CSV: `python -m models.thu_lda`, kết quả tại `results/lda/`.
Fit tiền xử lý và LDA chỉ trên train của lượt demo, validation chỉ transform.
Ridge cố định 1e-6 để xử lý covariance của one-hot thiếu hạng; chưa tuning.
Xuất tọa độ, hướng chiếu, tóm tắt và biểu đồ phân bố 1D có chuẩn hóa riêng theo
lớp. Đây chưa phải đánh giá phân loại, chưa nối LDA vào API hoặc dùng test cuối.
Tham khảo [LDA sklearn](https://scikit-learn.org/stable/modules/lda_qda.html).

PCA: `giam_chieu.py` có `PCANumpy` dùng NumPy SVD sau khi trừ trung bình train.
`transform` giảm chiều; `inverse_transform` khôi phục gần đúng. Phương sai là
`singular_values²/(n_train-1)`; tỷ lệ chia cho tổng phương sai của mọi chiều.
PCA không tự chuẩn hóa, không dùng nhãn. Khi dùng CSV, cần tiền xử lý train-only
trước PCA. Chạy ví dụ bằng `python -m models.giam_chieu`.

Cột hằng/hạng thiếu có thể tạo chiều phương sai 0; không tự giảm k. Nếu toàn bộ
train không có phương sai thì báo lỗi rõ ràng. Hướng PCA có thể đổi dấu mà vẫn
đúng. Với nhóm trị riêng bằng nhau, so không gian chiếu của cả nhóm; nếu k cắt
ngang nhóm bằng nhau, không được yêu cầu hai triển khai chọn cùng cơ sở con.
Đối chiếu bằng `python -m models.doi_chieu_pca`, báo cáo tại
`results/validation/doi_chieu_pca.json`. Sklearn dùng `svd_solver="full"`,
`whiten=False`, cùng dữ liệu train và k. Ngưỡng sai lệch tuyệt đối là 1e-8.
So ma trận chiếu `components.T @ components` và khôi phục ở trường hợp không
cắt nhóm trị riêng bằng nhau. Nếu k cắt nhóm đó, so phương sai tối ưu của từng
cơ sở trực chuẩn, không khẳng định hai phép chiếu/khôi phục phải giống nhau.
Kiểm tra bao gồm phương sai khác nhau, hạng thiếu, giữ cả nhóm bằng nhau và
cắt ngang nhóm bằng nhau. Chưa có kết quả PCA trên CSV Stroke.
Tham khảo [PCA sklearn](https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.PCA.html).

Khảo sát CSV: `python -m models.thu_pca` fit tiền xử lý/PCA trên 3270 mẫu train,
transform 818 mẫu validation, giữ riêng test cuối. Xuất bảng phương sai, hệ số
hướng chiếu và biểu đồ tích lũy tại `results/pca/`. Các mốc 80/90/95% chọn từ
phương sai train; chưa chọn k theo hiệu năng phân loại hoặc nối PCA vào API.

Demo dữ liệu thật: `python -m models.huan_luyen_thu`, báo cáo ở
`results/training/logistic_demo.json`. Chia development thành train/validation
80/20 với seed chung; fit BMI/encoder/scaler và Logistic chỉ trên train. Cấu hình
cố định balanced/L2=0.1/ngưỡng 0.5, chưa tuning, chưa hiệu chuẩn. Ma trận đếm
validation chỉ kiểm tra lần chạy demo; chưa phải kết quả 25 fold hoặc test cuối.

Lưu/nạp: `python -m models.luu_mo_hinh` huấn luyện lại demo, lưu gói cục bộ trong
`app/models/logistic_demo/` (không đưa lên Git), rồi so xác suất trên validation.
Báo cáo ở `results/validation/luu_nap_logistic.json`. Chỉ nạp gói tin cậy do nhóm
tạo. Tham khảo `docs/artifact-contract.md` để biết kiểm tra hash, phiên bản và train.
