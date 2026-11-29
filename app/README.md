# app

Hiện có giao diện Tổng quan ban đầu và API thống kê; chưa có mô hình dự đoán.
Giao diện gọi API thật, có thẻ thống kê, phân bố nhãn, bảng thiếu, nguồn/hash,
loading/error/thử lại. Sáu mục điều hướng đã có, chỉ Tổng quan hoạt động.
Bảng 5 mẫu lấy qua `/api/mau` từ train của lượt kiểm tra tiền xử lý,
có đủ 10 đặc trưng và nhãn. Bản chia/báo cáo phải khớp hash, chỉ số không lẫn test.
Các màn khác chưa triển khai; cần kiểm tra giao diện trước nghiệm thu DA01-011.

Từ thư mục gốc dự án, dùng môi trường đã cài FastAPI/Uvicorn:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m uvicorn app.main:app --reload
```

Mở `http://127.0.0.1:8000/` để xem giao diện.
Mở `http://127.0.0.1:8000/api/thong-ke` để xem JSON.
Không mở index.html bằng file:// hoặc Live Server; dùng cùng máy chủ FastAPI.
Giữ Terminal đang chạy; Ctrl+C dừng máy chủ.
`app.main:app` nghĩa là lấy đối tượng `app` từ file `app/main.py`.

API đọc CSV thật bằng công cụ kiểm kê, trả JSON có counts, tỷ lệ nhãn 1,
dữ liệu thiếu, nguồn/hash và cảnh báo. Chỉ mô tả **toàn CSV**; không phải kết quả
EDA trên riêng tập phát triển, không fit mô hình hoặc ghi đè dữ liệu.
Thiếu/sai CSV trả 503 và thông báo lỗi, không trả số liệu giả.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_api_thong_ke.py" -v
```

Mã và kiểm thử có AI hỗ trợ. Trí trực tiếp kiểm tra rồi quyết định nghiệm thu;
Giao diện dùng HTML/CSS/JS cục bộ, không tải thư viện giao diện qua CDN.
Các kiểm thử kiểm tra API và truy cập tài nguyên; bố cục thực tế cần kiểm tra
trên trình duyệt ở các kích thước theo đề trước khi nghiệm thu.
