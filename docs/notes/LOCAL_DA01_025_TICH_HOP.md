# DA01-025 — Tích hợp và kiểm thử trên nhánh cục bộ

Ngày 02/12/2026. Phụ trách/thực hiện: Huỳnh Tâm Trí; AI hỗ trợ mã, kiểm thử,
tài liệu. Chưa nghiệm thu. Nhánh `local/da01-025-integration` kế thừa commit
DA01-024 `92f1f9b` chỉ lưu máy; không push nguyên nhánh hoặc đưa phần Luân lên
GitHub ngoài yêu cầu. Chưa sửa/commit/push lại module calibration của DA01-024.

## Phân tích nhiệm vụ

Đầu vào: bộ tiền xử lý gốc (007), loader/API Dự đoán (013), worker nền và
cancel (015), hiện vật Ngưỡng (023), PAVA (024, chỉ có cục bộ). DA01-025 cần
chứng minh toàn chuỗi fit riêng -> lưu/nạp -> inference/API giữ đúng dự đoán,
dùng mã gốc thay vì sao chép preprocessing, kiểm tra input/hiện vật lỗi và
worker không ghi đè gói đang phục vụ. Không phải chạy hiệu chuẩn đầy đủ (026).

Nhánh này có cả mã phụ thuộc 024; ngay cả khi commit tiếp chỉ chọn file 025,
lịch sử nhánh vẫn chứa 024. Khi cần đưa phần độc lập của Trí lên GitHub, phải
tách bản làm việc/commit trên main phù hợp và kiểm tra phụ thuộc trước; không
push toàn bộ nhánh local. Phần cần PAVA chờ module tương thích Luân bàn giao.

## Thay đổi

1. `models/inference.py`: BoTienXuLy.transform -> PCA/LDA.transform nếu có ->
   Logistic.predict_proba -> PAVA.predict nếu có. Kiểm tra cột, classes, shape,
   hữu hạn, miền/tổng xác suất; không fit, nạp lại gói hoặc ghi hồ sơ.
2. `models/goi_tich_hop.py`: gói schema 2 riêng cho kiểm tra tổng hợp cục bộ,
   joblib đối tượng gốc. Hash/versions/source/holdout/roles kiểm tra trước
   giải tuần tự hóa. Bốn nhóm không overlap, phủ development, không lẫn test.
   Kiểm tra loại đối tượng gốc, số chiều, trạng thái model/PAVA, số mẫu fit PAVA.
   Metadata/hash là kiểm tra nhất quán, không xác nhận file không bị giả mạo;
   chỉ nạp thư mục nhóm kiểm soát, không nhận upload.
3. Loader schema 1 demo vẫn giữ hợp đồng; chỉ dispatch schema 2 sang loader
   tích hợp khi được yêu cầu. App mặc định vẫn Logistic demo chưa hiệu chuẩn.
   API và UI Dự đoán đọc đúng trạng thái none/pava; không tuyên bố kiểm tra
   tổng hợp là chất lượng hiệu chuẩn Stroke. Script UI thêm v=2 để tránh cache.
4. Màn Ngưỡng trước đây tái hiện one-hot/scaling từ JSON. Đã loại bản sao đó:
   lưu thêm `preprocessor.joblib` của BoTienXuLy đã fit, nạp/kiểm tra rồi gọi
   transform gốc. Logistic/PCA/LDA khôi phục tham số đã học và gọi lớp gốc.
   Manifest Ngưỡng schema 2 có versions và hash bộ tiền xử lý; kiểm tra trước
   nạp joblib, file không có trong whitelist export. Schema 1 báo 503 để sinh
   lại, không fit trong request hoặc âm thầm fallback về công thức sao chép.
5. `analysis.nguong` đã chạy lại train demo để lưu bộ tiền xử lý gốc. CSV score/
   tọa độ và pipeline JSON vẫn giữ nguyên byte. TN573/FP205/FN9/TP31 ở .5,
   818 validation, test cuối 0, roundtrip 0.0. Không sửa bundle Dự đoán mặc định
   hoặc kết quả CV/BMI, không đổi các mã đã khóa trong identity DA01-020/021.

Không có hiệu chuẩn Stroke mới: PAVA chỉ fit trên fixture tổng hợp của driver/
test. Bộ tiền xử lý joblib Ngưỡng là đối tượng gốc hiện có từ train demo, không
chứa hồ sơ người dùng nhập. `.gitattributes` giữ byte file joblib mới.

## Driver và kiểm thử

```powershell
.\.venv\Scripts\python.exe -X utf8 -m experiments.kiem_tra_tich_hop
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_tich_hop.py" -v
```

Driver tạo fixture 480 mẫu, giữ riêng 96 test tổng hợp; 384 development chia
192 model-fit / 64 calibration / 64 threshold-validation / 64 evaluation.
Bo/PCA/LDA/Logistic chỉ fit model-fit; PAVA chỉ dùng score/nhãn calibration.
Ngưỡng .5 cố định, nhóm threshold-validation chỉ được dành sẵn, chưa chọn ngưỡng.
Không đọc CSV Stroke trong driver; fixture/bundle thử trong thư mục tạm được dọn.

AI chạy driver: ba cấu hình none/PCA/LDA + PAVA, mỗi cấu hình save/load giữ
nguyên 64 dự đoán evaluation, API 200 khớp gọi trực tiếp, max_error 0.0.
Không dùng test giữ riêng và không thay gói mặc định.

AI chạy 9 test tích hợp: OK (5.227 giây). Gồm roundtrip ba projection, GET/POST
không fit/nạp lại, input Other/Unknown/BMI null, chặn input sai, sai hash/versions
trước joblib.load, chặn roles overlap/test lọt dù đã cập nhật hash, PAVA output
sai báo 503 và phục hồi. Cancel/conflict/error/timeout worker kiểm tra khi gói
PAVA đang phục vụ: API vẫn phản hồi, gói/bundle không đổi, không có kết quả dở.
Đổi features/nhãn của threshold-validation/evaluation/test không đổi bundle
fit trên model-fit/calibration. Spy xác nhận màn Ngưỡng gọi BoTienXuLy.transform
gốc cho validation và hồ sơ mới, không fit khi đọc.

Nhóm 4 test API Ngưỡng cũ đã chạy lại: OK. AI chạy toàn bộ **176 kiểm thử OK,
198.479 giây**. Bao gồm 158 test nền, 9 test calibration cục bộ và 9 test tích
hợp mới. Trí gửi ảnh chạy `test_tich_hop.py`: **9 kiểm thử OK, 1.979 giây**.
Ảnh có thông báo thời gian Task từ unittest asyncio, không phải lỗi. Chưa có
ảnh riêng đầu ra driver. Chưa kiểm tra UI mới sau thay đổi pipeline ở phiên
này; kiểm thử chỉ xác nhận API và tài nguyên được phục vụ.
Không coi các lượt test/fixture này là nghiên cứu hiệu chuẩn hoặc nghiệm thu.
