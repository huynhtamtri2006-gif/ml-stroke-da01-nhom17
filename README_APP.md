# Chạy ứng dụng DA-01

Yêu cầu: Python 3.12, chạy từ thư mục gốc repo. Bản bàn giao phải có CSV gốc,
bản chia và các kết quả nghiên cứu trong `results/`. Các phần phụ thuộc
022/024/026/028 và ứng dụng 025/027/029 đã được merge vào main qua PR #26/#27.
Nhánh bàn giao này bổ sung kết quả test cuối 030 và ba script offline 035.
CSV nguồn hiện được theo dõi trong repo; các wheel và môi trường ảo không
được đưa vào Git. Source ZIP/clone chưa bao gồm bộ wheel để cài offline.

## Ba lệnh chạy offline — bộ bàn giao Windows x64

Điều kiện: Windows 64-bit, Python 3.12 64-bit và Python Launcher (`py -3.12`)
đã được cài. Python không nằm trong bộ wheel và không tự được tải/cài bởi các
script. Máy có Python phiên bản khác vẫn cần cài thêm 3.12. Đây không phải bộ
chạy cho mọi hệ điều hành hoặc máy chưa có Python.

Giải nén toàn bộ bộ bàn giao vào thư mục có quyền ghi, mở PowerShell tại thư
mục đó. Bộ bàn giao phải có `offline_packages/*.whl`, `requirements.txt`,
ba file CMD, mã nguồn, CSV gốc, bản chia và các kết quả nghiên cứu cần thiết.
Không lấy riêng source ZIP từ GitHub rồi giả định đã có wheel: thư mục wheel
được bỏ qua bởi Git, phải gửi kèm trong gói bàn giao riêng.

Ngắt Internet trước lệnh đầu nếu kiểm tra offline. Chạy lần lượt:

```powershell
.\install_offline.cmd
.\prepare_app.cmd
.\run_app.cmd
```

Lệnh một tạo môi trường `.venv-offline` riêng và cài thư viện bằng
`--no-index --find-links`, không dùng `.venv` hiện tại hoặc pip hệ thống.
Lệnh hai có thể tạo/cập nhật mô hình và báo cáo phục vụ web; khi thử nghiệm
nên dùng bản sao dự án. Lệnh ba chạy một worker, chỉ lắng nghe localhost.
Mở `http://127.0.0.1:8001/`; giữ terminal và nhấn Ctrl+C để dừng. Nếu cổng
8001 đang được dùng, dừng phiên thử cũ trước. Script dừng khi bước trước lỗi;
không tự đổi phiên bản thư viện hoặc tải gói thay thế.

Trí đã xác nhận cài từ wheel và chạy khi ngắt Internet trên cùng máy bằng
các lệnh Python thủ công; `pip check` không phát hiện xung đột. Sau đó Trí đã
chạy thành công ba script trên bản sao: bước cài dùng lại `.venv-offline`
đã đủ thư viện, chuẩn bị thành công, máy chủ và trang Tổng quan mở ở8001.
Lần chạy script không phải một lần cài mới. Chưa xác nhận máy khác/máy sạch,
chưa xác nhận
cài Python offline và chưa thay thế thử nghiệm ba người ngoài nhóm.

Ảnh sáu màn hình đã lưu trong
[`docs/evidence/DA01-031-Ảnh 6 màn hình ở bản chính/`](<docs/evidence/DA01-031-Ảnh 6 màn hình ở bản chính/>).
Ảnh kiểm tra bản sao nằm trong
[`docs/evidence/DA01-035-Ảnh 6 màn hình ở bản sao/`](<docs/evidence/DA01-035-Ảnh 6 màn hình ở bản sao/>).
Nhật ký và phạm vi kiểm tra: [DA01-035](docs/evidence/DA01-035/README.md).

## Ba lệnh Python trực tiếp — cách cũ cần thư viện có sẵn hoặc Internet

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
nghiên cứu hiệu chuẩn CV có tách calibration/threshold-validation. Những
nghiên cứu và mô hình demo này không dùng test cuối. Đánh giá cuối riêng
đã hoàn tất trên 1.022 hồ sơ sau khóa, xem mục bên dưới. Không so trực tiếp điểm khác quần thể BMI hoặc khác thiết kế fit.
Mean ngưỡng của 25fold là mô tả, không phải ngưỡng chung đã triển khai.

## Ảnh minh họa sáu màn hình

Ảnh do Trí chụp trên bản sao, môi trường Python mới, localhost8001.
Không dùng các ảnh này để khẳng định đã thử trên máy khác.

### 1. Tổng quan
![Tổng quan](<docs/evidence/DA01-035-Ảnh 6 màn hình ở bản sao/Tổng quan.png>)

### 2. Dự đoán
![Dự đoán](<docs/evidence/DA01-035-Ảnh 6 màn hình ở bản sao/Dự đoán.png>)

### 3. Huấn luyện
![Huấn luyện](<docs/evidence/DA01-035-Ảnh 6 màn hình ở bản sao/Huấn luyện.png>)

### 4. Giảm chiều
![Giảm chiều](<docs/evidence/DA01-035-Ảnh 6 màn hình ở bản sao/Giảm chiều.png>)

### 5. So sánh
![So sánh](<docs/evidence/DA01-035-Ảnh 6 màn hình ở bản sao/So sánh.png>)

### 6. Ngưỡng cảnh báo
![Ngưỡng cảnh báo](<docs/evidence/DA01-035-Ảnh 6 màn hình ở bản sao/Ngưỡng báo cáo.png>)

## Kiểm tra và minh chứng

Ghi chú lịch sử dưới đây mô tả thời điểm DA01-027/029. Các dòng nói chưa lưu
PNG/chưa có wheel đã được cập nhật bởi bộ ảnh và hướng dẫn DA01-035 phía trên;
không dùng các ghi chú cũ để phủ nhận minh chứng người dùng đã bổ sung.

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


## Đánh giá test cuối đã hoàn tất, tách khỏi Web Demo

Kiểm tra bộ lệnh ngày 14/12/2026: AI đã chạy cả ba script trên một môi
trường `.venv-offline` mới, cài đủ 35 wheel cục bộ và pip check đạt;
chuẩn bị ứng dụng thành công; sáu trang/API thống kê trả HTTP 200 và dự
đoán hồ sơ mẫu khớp score 0,409634, nhãn 0. Đây là kiểm tra trên cùng máy
Trí, không phải máy khác hoặc kiểm thử người dùng. Chi tiết tại
[nhật ký 035](docs/evidence/DA01-035/README.md).

Mô hình chính LDA1 + Logistic balanced đã chấm một lần trên 1.022 hồ sơ,
gồm 50 nhãn dương; ngưỡng 0,5, không PAVA. PR-AUC hình thang 0,1790,
AP 0,1854, precision 0,1245, recall 0,6800, F1 0,2105.
Xem [kết quả và khóa](results/final_holdout/LOCK_README.md).

Để kiểm tra tính toàn vẹn từ dự đoán đã lưu:

```powershell
python -m experiments.danh_gia_cuoi verify
```

Lệnh này không fit hoặc chấm test lại. Ba script offline chỉ chuẩn bị/chạy
Web Demo; không tự đổi mô hình phục vụ thành mô hình đánh giá cuối.
Thông báo “chưa đánh giá test cuối” của model demo chỉ nói về model demo.
