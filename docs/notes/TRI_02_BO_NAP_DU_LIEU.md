\# Bộ nạp dữ liệu — bước đầu DA01-007



\- Người thực hiện kiểm tra: Huỳnh Tâm Trí

\- Ngày thực hiện: 28/11/2026

\- Nhánh: feat/da01-007-data-loader

\- Trạng thái: Hoàn thành bước đọc dữ liệu, chưa xong DA01-007.



\## Chức năng



File data/nap.py:

\- Đọc CSV gốc.

\- Kiểm tra đúng 12 cột và nhãn stroke hợp lệ.

\- Tách 10 đặc trưng thành X.

\- Tách stroke thành y.

\- Không đưa id hoặc stroke vào X.

\- Giữ nguyên BMI thiếu và Unknown.

\- Không ghi đè CSV gốc.



\## Kết quả trực tiếp chạy trên máy



\- X: 5.110 dòng, 10 cột.

\- y: 5.110 nhãn.

\- Lớp 0: 4.861 mẫu.

\- Lớp 1: 249 mẫu.

\- BMI thiếu: 201.

\- Unknown trong smoking\_status: 1.544.

\- Kiểm thử tests/test\_nap.py: 3 tests, OK.



\## Phần chưa thực hiện



\- Chia train/validation/test.

\- Điền BMI thiếu.

\- Mã hóa biến phân loại.

\- Chuẩn hóa.

\- Huấn luyện hoặc đánh giá mô hình.



\## AI hỗ trợ



AI tạo bản đầu data/nap.py và tests/test\_nap.py,

giải thích mã và hướng dẫn kiểm tra.



Trí trực tiếp chạy chương trình và các kiểm thử trên máy.

Các phần đã tự sửa hoặc còn chưa hiểu được ghi bên dưới.





