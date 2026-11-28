# Phác thảo màn hình 6 — Ngưỡng cảnh báo

- Người phụ trách: Huỳnh Tâm Trí

- Nhiệm vụ: DA01-003

- Ngày thực hiện: 28/11/2026

- Trạng thái: Thiết kế dự thảo, chưa lập trình.

## 1. Mục đích

Minh họa ảnh hưởng của ngưỡng phân loại đến cảnh báo,

precision, recall, F1 và confusion matrix.

Liên kết cùng một hồ sơ giữa hình PCA 2D và LDA 1D.

Không khẳng định ngưỡng đang xem là ngưỡng tối ưu.

## 2. Bố cục dự kiến

- Thanh điều hướng chung.

- Khu vực chọn cấu hình và tập đánh giá.

- Thanh trượt và ô nhập ngưỡng.

- Các thẻ TP, FP, TN, FN và độ đo.

- Confusion matrix.

- Hai hình chiếu PCA 2D và LDA 1D đặt cạnh nhau.

- Khu vực nhập hồ sơ giả định và chiếu điểm mới.

- Thông tin cấu hình, nguồn dữ liệu và giới hạn.

## 3. Quy tắc phân loại

Gọi p là xác suất lớp stroke = 1 và t là ngưỡng.

- Nếu p >= t: dự đoán lớp 1, hiển thị cảnh báo.

- Nếu p < t: dự đoán lớp 0.

Ngưỡng nằm trong khoảng từ 0 đến 1.

Thanh trượt và ô nhập số phải đồng bộ.

Ví dụ minh họa:

Với p = 0,35:

- t = 0,50: dự đoán lớp 0.

- t = 0,30: dự đoán lớp 1.

Đây là ví dụ giải thích, không phải kết quả thực nghiệm.

## 4. Lựa chọn cấu hình

- Chọn mô hình đã được huấn luyện và lưu.

- Chọn có/không trọng số lớp nếu được hỗ trợ.

- Chọn phương án xử lý BMI.

- Hiển thị rõ trạng thái có/không hiệu chuẩn.

- Hiển thị tập dữ liệu và số hồ sơ đang đánh giá.

Chỉ cho phép lựa chọn các cấu hình có hiện vật tương thích.

Khi đổi cấu hình, phải dùng đúng bộ tiền xử lý,

mô hình và bộ hiệu chuẩn tương ứng.

## 5. Các chỉ số hiển thị

- TP: hồ sơ có nhãn 1 và được dự đoán là 1.

- FP: hồ sơ có nhãn 0 nhưng được dự đoán là 1.

- TN: hồ sơ có nhãn 0 và được dự đoán là 0.

- FN: hồ sơ có nhãn 1 nhưng được dự đoán là 0.

- Precision, recall và F1.

- Tổng số hồ sơ được cảnh báo.

Định nghĩa rõ cách xử lý khi mẫu số bằng 0.

Độ đo phải khớp confusion matrix tại ngưỡng hiện tại.

Đổi ngưỡng làm thay đổi nhãn dự đoán,

không làm thay đổi xác suất đã tính.

PR-AUC của cùng bộ score và nhãn không thay đổi

chỉ vì người dùng di chuyển một ngưỡng.

## 6. Hai hình chiếu đồng bộ

### PCA 2D

- Trục PC1 và PC2.

- Phép chiếu sử dụng bộ PCA đã học từ train.

### LDA 1D

- Trục LD1.

- Phép chiếu sử dụng bộ LDA đã học từ train.

- Không trình bày thêm một chiều LDA giả.

### Liên kết điểm

- Hai hình dùng cùng các hồ sơ và mã liên kết.

- Cùng một bộ xác suất của mô hình đang chọn quyết định

   điểm nào được cảnh báo trên cả hai hình.

- Điểm được cảnh báo sáng lên hoặc đổi ký hiệu đồng thời.

- Chọn một điểm ở hình này làm nổi bật cùng hồ sơ ở hình kia.

- Có chú giải phân biệt nhãn thật và trạng thái cảnh báo.

Thay đổi ngưỡng chỉ đổi trạng thái cảnh báo.

Không di chuyển tọa độ điểm khi bộ biến đổi không thay đổi.

## 7. Số điểm và phạm vi thống kê

API trực quan trả dưới 5.000 điểm.

Nếu cần lấy mẫu, dùng cùng mẫu cho cả hai hình

và ghi rõ cách lấy mẫu, seed và số điểm.

Confusion matrix và độ đo phải ghi rõ được tính

trên toàn tập đánh giá hay chỉ trên mẫu đang hiển thị.

Không khiến người xem hiểu nhầm số điểm trên hình

luôn bằng số mẫu dùng để tính độ đo.

## 8. Nhập hồ sơ giả định

Cho phép nhập 10 đặc trưng đầu vào.

Không yêu cầu người dùng nhập nhãn stroke.

Backend:

1. Kiểm tra đầu vào.

2. Áp dụng bộ tiền xử lý đã lưu.

3. Tính xác suất bằng mô hình đang chọn.

4. Chiếu bằng bộ PCA và LDA đã lưu.

5. Trả tọa độ và kết quả theo ngưỡng.

Điểm mới được đánh dấu riêng trên cả hai hình.

Không fit lại PCA/LDA để đưa điểm mới lên biểu đồ.

Do chưa có nhãn thật, điểm mới không được đưa

vào confusion matrix hoặc tính precision, recall, F1.

Không lưu hồ sơ người dùng nhập.

## 9. Ngưỡng minh họa và ngưỡng được chọn

Phân biệt:

- Ngưỡng hiện tại: người dùng đang thử trên giao diện.

- Ngưỡng đã chọn: được xác định từ dữ liệu validation

   theo quy trình và tiêu chí đã ghi nhận.

Không tự lưu ngưỡng đang thử thành ngưỡng mô hình chính.

Mặc định sử dụng dữ liệu validation phù hợp để khám phá ngưỡng.

Không dùng test cuối để thử nhiều ngưỡng rồi chọn ngưỡng tốt nhất.

Nếu trình bày kết quả trên test cuối, dùng ngưỡng đã chốt

và phân biệt rõ với phần tương tác khám phá.

## 10. Luồng xử lý

Chọn cấu hình → nạp nhãn, score và tọa độ tương ứng

→ hiển thị ngưỡng ban đầu

→ thay đổi ngưỡng → cập nhật nhãn dự đoán

→ cập nhật độ đo, confusion matrix và hai hình.

Không huấn luyện lại khi thay đổi ngưỡng.

Score được giữ nguyên khi dữ liệu và cấu hình không đổi.

API dự kiến:

- GET /api/threshold: đọc kết quả theo cấu hình và ngưỡng.

- POST /api/du-doan: dự đoán và lấy thông tin điểm mới

   theo hợp đồng API được thống nhất khi triển khai.

Các API chưa được triển khai.

## 11. Trạng thái và lỗi

- Chưa có mô hình hoặc score: thông báo chưa có dữ liệu.

- Thiếu PCA/LDA: giải thích phần hiển thị chưa sẵn sàng;

   chưa nghiệm thu đủ chức năng đồng bộ.

- Ngưỡng ngoài khoảng hợp lệ: yêu cầu sửa.

- Hồ sơ nhập sai: chỉ rõ trường lỗi.

- Không khớp mã hồ sơ giữa các nguồn: không ghép điểm tùy ý.

- Đang tải hoặc lỗi backend: hiển thị trạng thái phù hợp.

## 12. Tiêu chí kiểm tra khi lập trình

- Quy tắc p >= t được áp dụng nhất quán.

- TP + FP + TN + FN bằng số hồ sơ có nhãn được đánh giá.

- Độ đo khớp phép tính từ confusion matrix.

- Với cùng score, tăng ngưỡng không làm tăng số cảnh báo.

- Thay ngưỡng không làm đổi score hoặc tọa độ.

- Hai hình đánh dấu đúng cùng hồ sơ.

- Điểm mới dùng các bộ biến đổi đã lưu.

- Điểm mới chưa có nhãn không được tính vào độ đo.

- Hiển thị rõ tập dữ liệu và phạm vi thống kê.

- Không dùng test cuối để chọn ngưỡng.

- Không huấn luyện lại hoặc lưu hồ sơ nhập.

- Biểu đồ sử dụng tài nguyên lưu cục bộ.

## Sơ đồ bố cục tham khảo

Sơ đồ dùng nhãn không dấu để giữ bố cục chữ đơn giản. Đây là phác thảo, chưa phải giao diện đã chạy.

```text
+------------------------------------------------------+
| DIEU HUONG CHUNG                                     |
| Cau hinh | Tap danh gia | BMI | Trong so             |
| Nguong: [thanh truot] [o nhap so]                    |
+--------------------------+---------------------------+
| TP / FP / TN / FN        | Precision / Recall / F1   |
| Confusion matrix        | Pham vi tinh thong ke     |
+--------------------------+---------------------------+
| PCA 2D                  | LDA 1D                    |
| Cung ho so, dong bo diem duoc canh bao               |
+------------------------------------------------------+
| Nhap ho so moi | [Du doan va chieu diem]             |
| Diem moi khong tinh vao do do khi chua co nhan       |
+------------------------------------------------------+
```
