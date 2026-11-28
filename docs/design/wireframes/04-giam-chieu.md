# Phác thảo màn hình 4 — Giảm chiều PCA/LDA

- Người phụ trách: Huỳnh Tâm Trí

- Nhiệm vụ: DA01-003

- Ngày thực hiện: 28/11/2026

- Trạng thái: Thiết kế dự thảo, chưa lập trình.

## 1. Mục đích

Trực quan hóa dữ liệu sau giảm chiều bằng PCA hoặc LDA.

Giúp người xem hiểu phương sai được giữ lại, hướng chiếu

và ảnh hưởng của số chiều đến hiệu năng phân loại.

Chưa kết luận phương pháp nào tốt hơn trước khi có thực nghiệm.

## 2. Bố cục dự kiến

- Thanh điều hướng chung.

- Khu vực chọn cấu hình và tập dữ liệu hiển thị.

- Khu vực PCA: hình chiếu, phương sai và hệ số tải.

- Khu vực LDA: hình chiếu một chiều và hướng phân biệt.

- Khu vực hiệu năng theo số chiều.

- Thông tin nguồn kết quả và trạng thái.

## 3. Lựa chọn cấu hình

- Chọn cấu hình tiền xử lý và phương án xử lý BMI.

- Chọn mô hình giảm chiều đã được học và lưu.

- Chọn số chiều k hợp lệ của PCA.

- Hiển thị rõ tập dữ liệu và số điểm đang được quan sát.

Chỉ dùng các cấu hình thực sự tồn tại.

Backend xác định k hợp lệ theo số mẫu train và số đặc trưng

sau tiền xử lý; cấu hình không hợp lệ phải được giải thích.

## 4. Khu vực PCA

### Hình chiếu

- Biểu đồ hai chiều: trục PC1 và PC2.

- Phân biệt nhãn stroke bằng màu và ký hiệu.

- Có chú giải, tên trục và số điểm hiển thị.

- Khi chọn điểm, hiện thông tin phù hợp của hồ sơ.

### Phương sai

- Phương sai giải thích của từng thành phần.

- Phương sai tích lũy.

- Số chiều cần để đạt các mức 80%, 90% và 95%,

   nếu cấu hình đã lưu có đủ thành phần để xác định.

Các tỷ lệ phương sai được tính từ phần train dùng để học PCA.

### Hệ số tải

- Hiển thị đóng góp của các đặc trưng sau tiền xử lý

   vào các thành phần chính.

- Dùng đúng tên cột sau mã hóa và đúng quy ước hệ số.

- Giải thích hệ số gắn với cách chuẩn hóa đã sử dụng.

Hệ số tải không tự chứng minh quan hệ nhân quả.

## 5. Ý nghĩa của việc thay đổi k

k là số thành phần PCA được giữ để biểu diễn dữ liệu

và cung cấp đầu vào cho mô hình phân loại.

Với cùng một bộ PCA và cùng dữ liệu đầu vào,

giữ thêm PC3, PC4... không làm thay đổi tọa độ PC1–PC2.

Do đó, không tạo chuyển động giả trên biểu đồ PC1–PC2

khi người dùng chỉ thay đổi số chiều được giữ lại.

Khi đổi bộ tiền xử lý hoặc bộ PCA đã học,

tọa độ có thể thay đổi; phải ghi rõ cấu hình mới.

## 6. Khu vực LDA

- Hiển thị dữ liệu trên trục phân biệt LD1.

- Phân biệt hai lớp bằng ký hiệu và màu.

- Hiển thị hệ số hướng chiếu theo tên đặc trưng.

- Giải thích LDA sử dụng nhãn train để học phép chiếu.

Bài toán hai lớp có tối đa một chiều phân biệt.

Không trình bày LD2 như một chiều LDA hợp lệ của bài toán này.

Nếu tách hai hàng điểm để dễ đọc, ghi rõ vị trí hàng

chỉ phục vụ trình bày, không phải chiều LDA thứ hai.

## 7. Hiệu năng theo số chiều

- Hiển thị F1 và PR-AUC theo k từ kết quả thực nghiệm đã lưu.

- Ghi rõ mô hình phân loại, cách xử lý BMI và trọng số lớp.

- Có trung bình và độ lệch chuẩn khi đủ lượt đánh giá.

- Phân biệt kết quả pilot, demo và thực nghiệm đầy đủ.

- Không ghép các cấu hình khác nhau thành một đường so sánh.

Chọn k trên giao diện chỉ đọc kết quả tương ứng,

không tự huấn luyện lại mô hình.

Nếu chưa có kết quả cho k được chọn, hiển thị chưa có dữ liệu.

## 8. Luồng xử lý

Mở trang → lấy danh sách cấu hình đã lưu

→ chọn cấu hình → backend nạp thông tin giảm chiều

và kết quả tương ứng → giao diện hiển thị.

Phép biến đổi dùng bộ tiền xử lý và PCA/LDA đã học từ train.

Không fit lại trên tập đánh giá khi người dùng mở trang.

## 9. Nguồn dữ liệu hiển thị

- Hiện vật tiền xử lý và giảm chiều đã lưu.

- Dữ liệu được biến đổi bằng đúng hiện vật tương ứng.

- Kết quả thực nghiệm trong results/.

- Metadata: mã cấu hình, tập dữ liệu, seed và phiên bản.

Khi đối chiếu PCA với LDA, dùng cùng các hồ sơ

và giữ mã liên kết để nhận diện cùng một điểm.

Nếu lấy mẫu để hiển thị, ghi cách lấy mẫu và seed.

API trực quan trả dưới 5.000 điểm.

Biểu đồ không đại diện cho toàn bộ dữ liệu nếu chỉ hiện mẫu.

## 10. Trạng thái và lỗi

- Chưa có bộ giảm chiều: thông báo chưa có hiện vật.

- Chưa có kết quả hiệu năng: vẫn có thể hiển thị phép chiếu

   nếu có hiện vật hợp lệ; không điền số liệu giả.

- Đang tải: hiển thị trạng thái chờ.

- Cấu hình hoặc k không hợp lệ: thông báo rõ.

- Hiện vật không tương thích: không hiển thị kết quả lẫn cấu hình.

- Lỗi backend: thông báo và cho phép thử lại.

## 11. Tiêu chí kiểm tra khi lập trình

- Phép chiếu khớp kết quả gọi trực tiếp bộ biến đổi đã lưu.

- Thứ tự đặc trưng khớp bộ tiền xử lý.

- Không fit PCA/LDA trên tập đánh giá.

- PCA có phương sai, phương sai tích lũy và hệ số tải.

- LDA hiển thị đúng một chiều phân biệt.

- Thay đổi k không gây chuyển động giả trên PC1–PC2.

- Hiệu năng truy được về kết quả thực nghiệm thật.

- Ghi rõ tập dữ liệu, cấu hình và số điểm hiển thị.

- Biểu đồ hoạt động bằng tài nguyên lưu cục bộ.

## Sơ đồ bố cục tham khảo

Sơ đồ dùng nhãn không dấu để giữ bố cục chữ đơn giản. Đây là phác thảo, chưa phải giao diện đã chạy.

```text
+------------------------------------------------------+
| DIEU HUONG CHUNG                                     |
| Chon cau hinh | k PCA | Tap du lieu | So diem        |
+--------------------------+---------------------------+
| PCA: PC1-PC2             | LDA: LD1                  |
+--------------------------+---------------------------+
| Phuong sai / tich luy    | He so huong chieu         |
| He so tai PCA           |                           |
+--------------------------+---------------------------+
| F1 / PR-AUC theo k | Nguon ket qua | Trang thai      |
+------------------------------------------------------+
```

## AI hỗ trợ

AI hỗ trợ giải thích và soạn bản nháp. Trí đọc, đối chiếu và quyết định thiết kế.
