# models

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

Phân công theo kế hoạch: Cao Minh Luân. Triển khai trong phiên của Trí có AI hỗ
trợ; không ghi nhận Luân đã thực hiện. PCA/LDA sẽ bổ sung sau.

Demo dữ liệu thật: `python -m models.huan_luyen_thu`, báo cáo ở
`results/training/logistic_demo.json`. Chia development thành train/validation
80/20 với seed chung; fit BMI/encoder/scaler và Logistic chỉ trên train. Cấu hình
cố định balanced/L2=0.1/ngưỡng 0.5, chưa tuning, chưa hiệu chuẩn. Ma trận đếm
validation chỉ kiểm tra lần chạy demo; chưa phải kết quả 25 fold hoặc test cuối.

Lưu/nạp: `python -m models.luu_mo_hinh` huấn luyện lại demo, lưu gói cục bộ trong
`app/models/logistic_demo/` (không đưa lên Git), rồi so xác suất trên validation.
Báo cáo ở `results/validation/luu_nap_logistic.json`. Chỉ nạp gói tin cậy do nhóm
tạo. Tham khảo `docs/artifact-contract.md` để biết kiểm tra hash, phiên bản và train.
