# app

Hiện có giao diện Tổng quan và Dự đoán bằng Logistic demo đã lưu.
Giao diện gọi API thật, có thẻ thống kê, phân bố nhãn, bảng thiếu, nguồn/hash,
loading/error/thử lại. Sáu mục điều hướng đã có, Tổng quan và Dự đoán hoạt động.
Bảng 5 mẫu lấy qua `/api/mau` từ train của lượt kiểm tra tiền xử lý,
có đủ 10 đặc trưng và nhãn. Bản chia/báo cáo phải khớp hash, chỉ số không lẫn test.
Các màn còn lại chưa triển khai.

Tạo gói demo trước khi mở máy chủ:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m models.luu_mo_hinh
```

Lệnh huấn luyện chỉ dùng train trong tập phát triển, không dùng test cuối,
lưu bộ tiền xử lý/mô hình trong `app/models/logistic_demo/` và kiểm tra lưu/nạp.
Gói không nằm trên Git; phải tái tạo khi clone hoặc đổi phiên bản môi trường.

Từ thư mục gốc dự án, dùng môi trường đã cài FastAPI/Uvicorn:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m uvicorn app.main:app --reload
```

Mở `http://127.0.0.1:8000/` để xem giao diện.
Mở `http://127.0.0.1:8000/api/thong-ke` để xem JSON.
Mở `http://127.0.0.1:8000/du-doan` để nhập hồ sơ hoặc điền ví dụ.
`GET /api/mo-hinh` báo trạng thái gói; `POST /api/du-doan` trả xác suất lớp 1,
nhãn theo ngưỡng 0.5, định danh mô hình, thời gian inference trên máy chủ và giới hạn.
Đây là mô hình demo chưa hiệu chuẩn, không phải nguy cơ đột quỵ theo thời gian.
Thời gian trả về không bao gồm độ trễ mạng hoặc toàn bộ xử lý HTTP.

Gói được nạp một lần khi khởi tạo app; request không fit hoặc nạp lại. Khi tái tạo
gói trong lúc máy chủ đang chạy, phải khởi động lại máy chủ để dùng gói mới.
Thiếu/sai gói hoặc lỗi inference trả 503; hồ sơ sai trả 422. Trang Tổng quan vẫn
hoạt động khi chưa có gói mô hình. Chi tiết tại `docs/artifact-contract.md`.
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
