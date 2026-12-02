# app

Hiện có Tổng quan, Dự đoán bằng Logistic demo đã lưu, Huấn luyện chạy nền,
Giảm chiều, So sánh kết quả CV và Ngưỡng cảnh báo.
Giao diện gọi API thật, có thẻ thống kê, phân bố nhãn, bảng thiếu, nguồn/hash,
loading/error/thử lại. Bản DA01-027 bổ sung chức năng cho sáu màn; đang chờ
kiểm tra trình duyệt/ảnh phiên bản mới. Xem `README_APP.md` ở root để chạy3lệnh.
Bảng 5 mẫu lấy qua `/api/mau` từ train của lượt kiểm tra tiền xử lý,
có đủ 10 đặc trưng và nhãn. Bản chia/báo cáo phải khớp hash, chỉ số không lẫn test.

Màn Huấn luyện: mở `/huan-luyen`, giữ cấu hình mặc định và bấm Bắt đầu huấn luyện.
Trang tự theo dõi tác vụ, hiển thị số bước/loss và kết quả validation. Dừng tác
vụ gửi yêu cầu hợp tác; không có tác dụng nếu tác vụ đã hoàn tất. Tải lại trạng
thái phục hồi theo dõi sau lỗi mạng; mở lại trang đọc tác vụ gần nhất của máy chủ.
Thanh bước chỉ thể hiện ngân sách bước đã dùng, không phải % hội tụ.

API huấn luyện nền:

- `POST /api/huan-luyen`: JSON `{}` dùng cấu hình mặc định, trả 202 và `job_id`.
- `GET /api/huan-luyen`: tác vụ gần nhất hoặc `job: null` nếu chưa có.
- `GET /api/huan-luyen/{job_id}`: xem bước/loss và trạng thái.
- `POST /api/huan-luyen/{job_id}/dung`: yêu cầu dừng; chờ trạng thái `cancelled`.

Trạng thái: queued/running/cancelling/completed/cancelled/timed_out/failed.
Tác vụ nhỏ có thể completed trước lần đọc tiến độ đầu tiên. Mỗi máy chủ chỉ cho
một tác vụ, không xếp hàng; chạy trùng trả 409. Kết quả chỉ lưu RAM, tối đa 10
tác vụ, mất khi restart. Cấu hình cho phép l2 0.001–10, max_iter 50–5000,
class_weight balanced hoặc null, time_limit_seconds 1–25; train tối đa 5000 mẫu.
Request không nhận đường dẫn dữ liệu từ người dùng. Worker tạo mô hình riêng,
không thay gói đang phục vụ dự đoán hoặc lưu bundle. Dừng/timeout hợp tác giữa
các phép toán; chạy Uvicorn một worker, không dùng nhiều `--workers` ở bản này.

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

## Giảm chiều

Sinh hiện vật từ train demo trước khi mở màn hình:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m analysis.ve_hinh
```

Mở `http://127.0.0.1:8000/giam-chieu` trên máy chủ FastAPI. Trang đọc kết quả đã
lưu, không fit lại khi truy cập. Chọn k=2..21 để xem phương sai giữ lại và hệ số
các hướng được giữ. PC1–PC2 cố định khi đổi k; không có chuyển động điểm giả.
Các nút 80/90/95% chọn k tối thiểu theo phương sai train. Hệ số hiển thị là phần
tử vector riêng đơn vị trên đặc trưng sau tiền xử lý, không phải feature importance.

API `/api/giam-chieu` kiểm tra schema/hash/partition/hệ số trước khi trả dữ liệu.
API `/api/giam-chieu/tep/{ten_tep}` chỉ cho các PNG/CSV/JSON đã định trước;
PNG/CSV được đối chiếu SHA-256. Không cho đường dẫn tùy ý. Thiếu/sai hiện vật
trả 503 và giao diện cho tải lại. Có thể tải CSV tọa độ và JSON để xem sau khi tắt app.

Đây là một lượt chia demo development, không phải kết quả 25-fold CV, hiệu năng
phân loại hoặc test cuối. Tọa độ LDA không phải xác suất. Kết quả gốc, hình và
giới hạn tại `results/giam_chieu/README.md`.

## So sánh

Sau khi DA01-020 có đủ 725 dòng và khảo sát BMI có đủ 350 dòng:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m analysis.so_sanh
```

Lệnh kiểm tra lại checkpoint/score và tổng hợp offline, không fit. Sinh JSON,
CSV tổng hợp/từng fold và 15 PNG tại `results/comparison/`. Mở
`http://127.0.0.1:8000/so-sanh` trên cùng máy chủ FastAPI.

Ba phạm vi riêng: full CV 29 cấu hình, BMI có quan sát 8 cấu hình, BMI toàn
evaluation 6 cấu hình. Không gộp cohort. Mỗi cấu hình 25 fold, mean ± sample std
(ddof=1), ngưỡng 0.5, chưa hiệu chuẩn, test cuối 0. Có số mẫu/ca dương bị loại,
số chiều và phương sai PCA90 train. Chưa có Wilcoxon/kết luận phương án thắng.

`GET /api/so-sanh` chỉ đọc báo cáo có kiểm tra schema/hash nguồn, kết quả nguồn,
số fold/cohort. `GET /api/so-sanh/tep/{name}` kiểm tra SHA-256 và whitelist cho
PNG/CSV/JSON, hỗ trợ download. Đổi phạm vi cập nhật bảng/biểu đồ và các liên kết
CSV tương ứng; không gọi runner. Thiếu/sai dữ liệu trả 503, lỗi tải hình có
thông báo riêng, mất mạng/timeout cho thử lại và ẩn số liệu cũ.

Kiểm tra trên trình duyệt: ba phạm vi có 29/8/6 dòng; đổi PR-AUC/AP/F1; tải CSV
tổng hợp/từng fold đúng phạm vi; bố cục 1920/768; thử mất mạng rồi tải lại.
Kiểm thử API không thay thế kiểm tra bố cục và tải file trực tiếp trên trình duyệt.

## Ngưỡng cảnh báo và hai hình chiếu

Sinh demo offline trước khi mở trang:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m analysis.nguong
```

Mở `http://127.0.0.1:8000/nguong-canh-bao`. Dùng toàn bộ 818 validation demo
cho metrics, PCA2D và LDA1D; không dùng test cuối. Một cấu hình Logistic balanced
L2=.1 cố định, BMI trung vị train, chưa hiệu chuẩn. Slider/ô số [0,1] đồng bộ,
p>=t cảnh báo; score/tọa độ/PR-AUC/AP không đổi khi đổi ngưỡng. Không ghi ngưỡng
đang thử thành ngưỡng mô hình chính. Ma trận mặc định .5: TN573/FP205/FN9/TP31.

Chọn điểm hoặc mã dòng để liên kết hai hình; LDA có một trục, không chiều giả.
Form 10 đặc trưng, BMI có thể thiếu; POST `/api/nguong/chieu` chỉ inference
bằng bộ tiền xử lý gốc và tham số đã lưu, không fit. Hồ sơ mới không lưu file và không tính
vào metrics khi chưa có nhãn. GET `/api/nguong` kiểm tra schema/hash/phân hoạch
và score/tọa độ; thiếu/sai hiện vật 503. CSV/JSON tải qua whitelist
`/api/nguong/tep/{name}`. Không thay bundle của màn Dự đoán hoặc kết quả CV.

Kiểm tra trình duyệt: thử ngưỡng 0/.5/1; số cảnh báo không tăng khi tăng ngưỡng;
chọn cùng điểm ở hai hình; điền ví dụ và thêm/xóa điểm tím không đổi tổng 818;
BMI thiếu/input sai; mất mạng/tải lại; bố cục 1920/768. Chưa tự động xác nhận
các tương tác trình duyệt; xem `docs/notes/DA01_023_NGUONG_CANH_BAO.md`.

## DA01-025 — Kiểm tra tích hợp cục bộ

Nhánh `local/da01-025-integration` kế thừa DA01-024 chưa push. Không push nguyên
nhánh này. Thử luồng gói schema 2 bằng dữ liệu tổng hợp, không đổi gói mặc định:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m experiments.kiem_tra_tich_hop
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_tich_hop.py" -v
```

Luồng `models/inference.py` dùng BoTienXuLy gốc -> phép chiếu gốc nếu có ->
Logistic -> PAVA nếu có. API nạp một lần khi khởi tạo; request không fit, không
nạp lại gói hoặc lưu hồ sơ. Gói schema 1 mặc định vẫn chưa hiệu chuẩn. Schema 2
chỉ là kiểm tra tích hợp tổng hợp; không trình bày kết quả như chất lượng Stroke.

Màn Ngưỡng đã chuyển sang hiện vật schema 2 có thêm bộ tiền xử lý gốc đã lưu,
không còn bản sao công thức one-hot/scaling trong app. `analysis.nguong` sinh
lại khi thiếu/khác phiên bản; không dùng file joblib không rõ nguồn. Metadata
và hash kiểm tra nhất quán, không thay thế việc kiểm soát nguồn file.

Driver tạo 480 mẫu tổng hợp trong thư mục tạm; bốn nhóm development riêng:
192 model-fit, 64 calibration, 64 threshold-validation (chưa chọn ngưỡng), 64
evaluation. Nhóm test tổng hợp giữ riêng không được fit/chấm. So không giảm
chiều/PCA/LDA + PAVA, roundtrip 64 dự đoán và API. Toàn bộ fixture được dọn khi
kết thúc; không sửa bundle `app/models/logistic_demo` hoặc đọc CSV Stroke.
