# Chạy ứng dụng DA-01

Yêu cầu: Python 3.12, chạy từ thư mục gốc repo. Bản bàn giao phải có CSV gốc,
bản chia và các kết quả DA01-020/021/023/026 trong `results/`. Trên nhánh
`local/da01-027-complete-screens`, các phần 024–027 đang giữ cục bộ, chưa có
trên GitHub `main`; không giả định clone main hiện tại có các phần này.

## Ba lệnh

```powershell
python -m pip install -r requirements.txt
python -m app.chuan_bi
python -m uvicorn app.main:app --reload
```

Nếu dùng venv hiện tại, thay `python` bằng `.\.venv\Scripts\python.exe`.
Lệnh đầu cài thư viện (cần kết nối để tải hoặc bộ wheel đã chuẩn bị). Hai lệnh
sau và thao tác ứng dụng không tải JS/CSS/thư viện từ Internet/CDN. Chạy một
worker Uvicorn. Giữ cửa sổ máy chủ; Ctrl+C để dừng.

Mở `http://127.0.0.1:8000/`; không dùng Live Server hoặc mở HTML bằng file://.
Lệnh chuẩn bị tạo 5 mô hình demo từ train development và lưu/nạp kiểm tra
trong `app/models/comparison_demo/`, tạo báo cáo đọc web từ kết quả nghiên cứu
đã có và kiểm tra tài nguyên cục bộ/tương phản. Nó không chạy lại 25-fold CV,
không dùng test cuối hoặc đổi mô hình theo một điểm nhập thử.

Khi thiếu kết quả nghiên cứu, chuẩn bị phải báo lỗi; không có số liệu dự phòng
giả. Xem ghi chú DA01-020/021/026 để tái tạo kết quả trước. Không xóa checkpoint
chỉ để mở web. Khi tạo lại bundle, khởi động lại máy chủ để nạp bản mới.

## Sáu màn hình

| Đường dẫn | Nội dung và nguồn |
|---|---|
| `/` | Kiểm kê CSV, thiếu BMI, 5 mẫu train, câu hỏi nghiên cứu/quy trình |
| `/du-doan` | Hồ sơ 10 trường, BMI thiếu; so 5 mô hình cùng hồ sơ, P(0), P(1), nhãn và ms; nguồn `results/app/model_demo.json` |
| `/huan-luyen` | Một worker thật, cấu hình có giới hạn, tiến độ/số bước/loss, dừng, ma trận đếm chọn được, độ đo hai lớp, nhật ký 100 cập nhật cuối; kết quả demo giữ trong RAM |
| `/giam-chieu` | k và phương sai train, vạch k hiện tại, hệ số PCA, đồ thị chọn điểm validation/train (818/3270), đường PR-AUC 25fold theo k, LDA1D; `results/giam_chieu` và `results/comparison` |
| `/so-sanh` | Bảng sắp xếp, mean±sample std, 3 phạm vi CV/BMI, số mẫu/ca dương bị loại; thêm Brier/reliability/chi phí đọc DA01-026; `results/comparison`, `results/calibration_study` và `results/app/research` |
| `/nguong-canh-bao` | Một demo validation818, threshold0…1, FP/FN, PCA/LDA chọn cùng hồ sơ, thêm/xóa điểm không nhãn; `results/threshold` |

Các gói so sánh: baseline luôn âm, Logistic NumPy balanced, Logistic sklearn
balanced, PCA9 + Logistic NumPy và LDA1 + Logistic NumPy. Cùng train3270,
validation818, L2=.1 cố định, chưa hiệu chuẩn, ngưỡng .5; không chọn cấu hình
thắng từ một hồ sơ. Dự đoán là điểm phân loại nhãn dữ liệu, không phải nguy cơ
đột quỵ theo thời gian. Hồ sơ nhập thử không được lưu vào kết quả nghiên cứu.

Phân biệt: thống kê toàn CSV; demo một lượt chia; CV25fold chưa hiệu chuẩn;
nghiên cứu hiệu chuẩn CV có tách calibration/threshold-validation; test cuối
chưa sử dụng. Không so trực tiếp điểm khác quần thể BMI hoặc khác thiết kế fit.
Mean ngưỡng của 25fold là mô tả, không phải ngưỡng chung đã triển khai.

## Kiểm tra và minh chứng

```powershell
python -m unittest discover -s tests -p "test_hoan_thien_man_hinh.py" -v
python -m analysis.kiem_tra_ung_dung
python -m analysis.kiem_tra_ui
```

Lệnh hai dùng HTTP trong tiến trình ASGI, không phải phép đo mạng hoặc kiểm
tra giao diện thực. Kết quả tại `results/app/api_check.json`. Lệnh ba kiểm tra
tĩnh tài nguyên/ID và 10 cặp màu chữ/nền đã khai báo; không thay thế đánh giá
toàn bộ giao diện khi render. Tỷ lệ nhỏ nhất trong các cặp là 6.032:1.

Không có công cụ tự động trình duyệt trong phiên. Trí đã gửi ảnh chat cả6màn
ở khung hẹp, ảnh768×642 xác nhận kích thước; tải2CSV thành công và So sánh
phục hồi sau lỗi. **Chưa lưu ảnhPNG vào repo và chưa nghiệm thu toàn bộ
checklist**. Danh sách thao tác và cách lưu ảnh thật tại
[`docs/evidence/DA01-027/README.md`](docs/evidence/DA01-027/README.md).
Theo 07b còn cần thử với 3 người ngoài nhóm, ghi vấn đề/cách sửa thật; chưa
có bằng chứng hoạt động đó và không tạo phản hồi thay người dùng.

DA01-029 bổ sung bộ kiểm tra runtime và checklist1920/768:

```powershell
python -m analysis.xac_minh_ung_dung
```

Đầu ra riêng `results/app_validation_029/report.json`: ba lần train thật,
API/assets/CSV, chặn socket trong tiến trình Python và hash trước/sau.
Đây là ASGI; không tự xác nhận render hoặc thử ngắt Wi-Fi trên Chrome.
Làm theo [checklist DA01-029](docs/evidence/DA01-029/README.md) để ghi
loading/error/phục hồi, ảnh1920/768 và runtime khi ngắt Internet thực tế.
Trí đã gửi ảnh khung1920/768, loading/error/phục hồi và train offline
.437giây; giới hạn từng ảnh và các mục chưa thử ghi trong checklist.
Ảnh mới ở chat, chưa lưu PNG trong repo; không coi kiểm tra tự động hoặc
một ảnh là đã nghiệm thu toàn bộ. Khi viết báo cáo chọn/chụp lại ảnh tiêu biểu.

Triển khai trong phiên Trí với AI hỗ trợ; Trí cần đọc/giải thích code, kiểm tra
trình duyệt và quyết định nghiệm thu. Chi tiết tại
[`LOCAL_DA01_027_HOAN_THIEN_MAN_HINH.md`](docs/notes/LOCAL_DA01_027_HOAN_THIEN_MAN_HINH.md).
