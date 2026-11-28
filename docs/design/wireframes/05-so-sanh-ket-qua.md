# Phác thảo màn hình 5 — So sánh kết quả thực nghiệm

- Người phụ trách: Huỳnh Tâm Trí

- Nhiệm vụ: DA01-003

- Ngày thực hiện: 28/11/2026

- Trạng thái: Thiết kế dự thảo, chưa lập trình.

## 1. Mục đích

So sánh hiệu năng các mô hình và phương án giảm chiều

dựa trên kết quả thực nghiệm đã lưu.

Giúp người xem đánh giá hiệu quả, mức biến động,

thời gian xử lý và giới hạn của từng phương pháp.

## 2. Bố cục dự kiến

- Thanh điều hướng chung.

- Bộ lọc kết quả.

- Thông tin giao thức đánh giá.

- Bảng so sánh mô hình.

- Biểu đồ hiệu năng có thanh sai số.

- Kết quả kiểm định thống kê.

- Nút tải CSV.

- Thông tin nguồn kết quả và giới hạn.

## 3. Bộ lọc

- Chọn lần chạy hoặc nhóm thực nghiệm tương thích.

- Chọn mô hình phân loại.

- Chọn không giảm chiều, PCA hoặc LDA.

- Chọn k của PCA nếu áp dụng.

- Chọn phương án xử lý BMI.

- Chọn có/không trọng số lớp nếu được hỗ trợ.

- Chọn loại kết quả: pilot, demo, đánh giá chéo hoặc test cuối.

Mỗi thay đổi bộ lọc chỉ đọc kết quả đã có.

Không tự chạy lại thí nghiệm khi đổi lựa chọn.

## 4. Thông tin giao thức

Hiển thị:

- Phiên bản và hash dữ liệu.

- Phương pháp chia dữ liệu.

- Số fold, số lần lặp và seed.

- Số lượt đánh giá dự kiến và thực tế.

- Quy tắc chọn ngưỡng và tinh chỉnh tham số.

- Định nghĩa các độ đo.

Với đánh giá chéo chính của DA-01:

5-fold phân tầng × 5 lần lặp = 25 lượt cho mỗi cấu hình.

Kết quả test cuối được hiển thị riêng,

không trộn vào 25 lượt đánh giá chéo.

## 5. Bảng so sánh

Các cột dự kiến:

- Mã cấu hình.

- Mô hình phân loại.

- Phương pháp giảm chiều và k.

- Phương án xử lý BMI.

- Trọng số lớp.

- Số lượt đánh giá hợp lệ.

- PR-AUC trung bình ± độ lệch chuẩn.

- Precision trung bình ± độ lệch chuẩn.

- Recall trung bình ± độ lệch chuẩn.

- F1 trung bình ± độ lệch chuẩn.

- Thời gian huấn luyện và suy luận.

Ghi rõ đơn vị và cách đo thời gian.

Phân biệt thời gian fit mô hình với thời gian toàn pipeline.

Độ lệch chuẩn mô tả biến động giữa các lượt đánh giá,

không được gọi là khoảng tin cậy.

Các độ đo phụ thuộc ngưỡng phải ghi cách chọn ngưỡng.

PR-AUC được tính từ score, không từ nhãn dự đoán cứng.

## 6. Các phương pháp cần đối chiếu

- Baseline luôn dự đoán lớp 0.

- Logistic Regression không trọng số.

- Logistic Regression có trọng số tự viết.

- Logistic Regression balanced bằng thư viện.

- Random Forest có tinh chỉnh.

- Các cấu hình PCA/LDA theo phạm vi thực nghiệm.

Đối chiếu bản tự viết với thư viện là kiểm chứng triển khai.

So sánh hiệu năng trên dữ liệu là đánh giá thực nghiệm.

Hai việc này cần được trình bày rõ ràng.

## 7. Biểu đồ

- Biểu đồ PR-AUC trung bình có thanh sai số.

- Biểu đồ F1 hoặc recall có thanh sai số.

- Biểu đồ hiệu năng theo k cho các cấu hình PCA.

- Có tiêu đề, chú giải, tên trục và đơn vị.

Chỉ nối các điểm có cấu hình và giao thức tương thích.

LDA một chiều và không giảm chiều được trình bày

như các phương án đối chiếu riêng.

Không tự tạo đường PR trung bình từ các đường cong

chưa được xử lý theo một quy trình đã xác định.

## 8. So sánh công bằng

Các cấu hình phải dùng cùng các lượt chia khi so sánh.

Mỗi pipeline chỉ học từ phần train tương ứng.

Thông báo khác biệt về dữ liệu, số mẫu hoặc giao thức.

Không khẳng định phương pháp tốt hơn chỉ từ một lượt chạy.

PR-AUC là độ đo chính theo yêu cầu đề tài.

PR-AUC hình thang và Average Precision là hai cách tính khác nhau;

nếu cùng hiển thị, phải ghi nhãn riêng.

## 9. Kiểm định thống kê

Hiển thị kết quả Wilcoxon ghép cặp theo yêu cầu đề tài.

Ghép kết quả bằng cùng mã lượt chia, không ghép tùy thứ tự dòng.

Ghi rõ:

- Hai cấu hình được so sánh.

- Độ đo sử dụng.

- Số cặp hợp lệ.

- Chênh lệch hiệu năng.

- p-value, mức ý nghĩa và cách xử lý nhiều so sánh nếu có.

Không diễn giải p-value như xác suất một mô hình đúng.

Các fold lặp có phụ thuộc; cần nêu giới hạn khi diễn giải.

Nếu dữ liệu không đủ hoặc phép kiểm định không áp dụng,

hiển thị lý do thay vì tạo kết quả.

## 10. Xử lý kết quả chưa đầy đủ

Hiển thị số lượt đã có, ví dụ 10/25.

Có thể xem kết quả tạm nhưng phải gắn nhãn chưa đầy đủ.

Không đánh dấu hoàn tất thực nghiệm hoặc kết luận cuối

khi thiếu các lượt đánh giá bắt buộc.

Không âm thầm bỏ lượt lỗi hoặc điền giá trị thiếu bằng 0.

Lượt lỗi phải được ghi nhận và điều tra.

## 11. Tải CSV

Cho phép tải:

- Kết quả từng lượt theo bộ lọc.

- Bảng tổng hợp tương ứng.

CSV cần giữ mã cấu hình, mã lượt chia và các độ đo.

Metadata đi kèm phải đủ để truy về cấu hình và lần chạy.

Không chỉ xuất các hàng có kết quả tốt.

Không đưa hồ sơ người dùng nhập vào file kết quả.

## 12. Luồng xử lý

Mở trang → gọi API đọc kết quả đã lưu

→ kiểm tra tính tương thích và độ đầy đủ

→ tổng hợp hoặc đọc bảng tổng hợp đã kiểm tra

→ hiển thị bảng, biểu đồ và thống kê.

API dự kiến:

GET /api/results

API chưa được triển khai.

## 13. Trạng thái và lỗi

- Chưa có kết quả: thông báo rõ và không hiển thị số giả.

- Đang tải: hiển thị trạng thái chờ.

- Thiếu lượt đánh giá: gắn nhãn kết quả tạm.

- Khác giao thức: cảnh báo không đủ điều kiện so sánh trực tiếp.

- Sai cấu trúc hoặc trùng bản ghi: thông báo lỗi dữ liệu.

- Lỗi backend: thông báo và cho phép thử lại.

## 14. Tiêu chí kiểm tra khi lập trình

- Số liệu trên giao diện khớp kết quả đã lưu.

- Có trung bình và độ lệch chuẩn cho kết quả đánh giá chéo.

- Theo dõi đủ 25 lượt cho mỗi cấu hình bắt buộc.

- Ghép đúng các lượt chia khi kiểm định.

- Phân biệt pilot, demo, đánh giá chéo và test cuối.

- PR-AUC hình thang không bị ghi nhầm thành AP.

- CSV xuất khớp bộ lọc và truy được nguồn.

- Không huấn luyện lại khi mở trang hoặc thay bộ lọc.

- Biểu đồ sử dụng tài nguyên lưu cục bộ.

## Sơ đồ bố cục tham khảo

Sơ đồ dùng nhãn không dấu để giữ bố cục chữ đơn giản. Đây là phác thảo, chưa phải giao diện đã chạy.

```text
+------------------------------------------------------+
| DIEU HUONG CHUNG                                     |
| Bo loc: lan chay / mo hinh / giam chieu / BMI        |
| Giao thuc | So luot da co / du kien                 |
+------------------------------------------------------+
| Bang: cau hinh | PR-AUC | Recall | F1 | Thoi gian    |
+--------------------------+---------------------------+
| Bieu do co thanh sai so | Hieu nang theo k          |
+--------------------------+---------------------------+
| Wilcoxon / so cap / gioi han dien giai               |
| [Tai CSV tung luot] [Tai bang tong hop]              |
+------------------------------------------------------+
```

## AI hỗ trợ

AI hỗ trợ giải thích và soạn bản nháp. Trí đọc, đối chiếu và quyết định thiết kế.
