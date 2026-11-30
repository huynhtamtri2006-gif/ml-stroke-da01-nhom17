# DA01-023 — Ngưỡng cảnh báo và hai hình chiếu

Phụ trách: Huỳnh Tâm Trí. AI hỗ trợ mã, kiểm thử, tài liệu. Chưa nghiệm thu.

## Phân tích nhiệm vụ

Đầu vào: hợp đồng 10 đặc trưng/màn Dự đoán (DA01-013), Fisher LDA (014),
PCA/LDA và phân hoạch demo (017), nguyên tắc giữ riêng test cuối (020).
Màn 6 cần slider/ô nhập đồng bộ, confusion matrix đúng, hai hình liên kết cùng
hồ sơ và trạng thái cảnh báo, chiếu hồ sơ giả định bằng tham số đã lưu.
Không cần chờ Wilcoxon DA01-022 để triển khai màn của Trí này.

Chỉ một cấu hình có hiện vật tương thích: Logistic NumPy balanced đầy đủ
21 đặc trưng, L2=.1 đặt trước, BMI trung vị train, chưa hiệu chuẩn. Không chọn
cấu hình dựa trên bảng CV/BMI hoặc đổi ngưỡng mô hình chính. PCA hai chiều và
LDA một chiều là phép chiếu minh họa, không phải đầu vào của classifier này.

Dùng phân hoạch demo sẵn: train 3270, validation 818, giữ riêng 1022 test.
Hiển thị đủ 818 mẫu trên cả hai hình và dùng đúng 818 mẫu cho ma trận/metrics;
không lấy mẫu, không gộp các fold CV hoặc biến đổi test cuối. LDA ridge=1e-6.
Validation ở đây để khám phá, không gọi là đánh giá độc lập sau chọn ngưỡng.

## Luồng triển khai

`analysis/nguong.py` fit BoTienXuLy, Logistic, PCA và LDA chỉ trên train demo.
Lưu vào `results/threshold/`: JSON tham số số học (không joblib), CSV validation
với csv_row_position/y_true/score/PC1/PC2/LD1 và metadata nguồn/holdout/hash.
So biến đổi từ tham số JSON với các lớp gốc để kiểm tra roundtrip trước ghi.
Không sửa bundle Dự đoán hiện có hoặc các mã/kết quả đã khóa DA01-020/021.
Ba file hiện vật mới được đánh dấu -text trong .gitattributes để Git không đổi
LF/CRLF khi checkout làm sai SHA-256; không đổi quy tắc các kết quả cũ.

`app/du_lieu_nguong.py` kiểm tra schema, hash nguồn/holdout/hiện vật, phân hoạch
demo đúng seed, mã/nhãn validation và tái tạo score/tọa độ từ cùng tham số.
PCA phải trực chuẩn, LDA hướng đơn vị/ridge đúng, tham số hữu hạn. Chỉ inference;
không fit lúc đọc hoặc lúc chiếu điểm mới. One-hot theo categories/thứ tự đã
lưu, BMI/mean/scale lấy từ train; không học từ hồ sơ nhập.

API GET `/api/nguong?threshold=.5` trả cả 818 điểm và metrics trên đúng các điểm.
POST `/api/nguong/chieu?threshold=.5` dùng HoSoDuDoan kiểm tra 10 trường, cho
BMI null rõ ràng, không nhận stroke. Trả score/PC1/PC2/LD1 và nhãn tại ngưỡng;
included_in_metrics=false. Không ghi hồ sơ hoặc giữ danh sách hồ sơ ở máy chủ.
GET `/api/nguong/tep/{name}` whitelist CSV/JSON, kiểm tra hash khi tải.

## Giao diện

`/nguong-canh-bao`: ngưỡng trong [0,1], p>=t cảnh báo, slider và ô số cập nhật
cùng biến ngưỡng; nhập sai giữ kết quả hợp lệ trước và báo lỗi. Ngưỡng không
được lưu. TP/FP/TN/FN, Precision/Recall/F1 và số cảnh báo tính trên đủ validation;
mẫu số 0 trả 0, PR-AUC/AP dùng score cố định nên không đổi theo slider.

SVG cục bộ không CDN: PC1-PC2 và LD1 trên một đường ngang, không tạo chiều LDA
giả hoặc jitter. Màu/ký hiệu cho nhãn thật, viền cam cho cảnh báo; chọn điểm
hoặc mã dòng từ select làm nổi bật cùng dòng ở cả hai hình. Đổi ngưỡng giữ
nguyên dữ liệu score/tọa độ. Có thể chồng điểm ở LD1; select hỗ trợ chọn đúng mã.

Form 10 đặc trưng có ví dụ giả định, BMI thiếu, gửi/chọn lại/xóa điểm mới.
Điểm mới là hình thoi tím, chưa có nhãn nên không thêm vào ma trận/metrics.
Đổi thông tin form bỏ điểm cũ; dữ liệu mới chỉ ở bộ nhớ trang. Lỗi/timeout
cho gửi lại. Tải lại màn ẩn dữ liệu cũ, kiểm tra generation để response cũ
không ghi đè lượt tải mới. Sáu màn điều hướng đã được nối.

## Kiểm tra đã thực sự chạy

AI chạy `python -X utf8 -m analysis.nguong`: train/validation 3270/818,
test cuối 0. Ngưỡng .5: TN=573, FP=205, FN=9, TP=31; khớp demo Logistic cũ.
Sai lệch roundtrip score/tọa độ = 0.0.

AI chạy `test_nguong.py`: 3 OK. Nghiệm tay có tie/0/1, số cảnh báo giảm khi
tăng ngưỡng, score/tọa độ/AUC giữ nguyên, đủ tổng ma trận. Spy fit chỉ train;
đọc tham số không fit, nguồn không đổi. Thay features validation/test không
đổi tham số pipeline train (chỉ score/tọa độ validation đổi).

AI chạy `test_api_nguong.py`: 4 OK. Kiểm tra GET/POST không fit, cùng điểm khi
đổi ngưỡng, input BMI null, điểm mới không sửa hiện vật hoặc thống kê; input
sai bị từ chối, hiện vật/hash/cohort sai bị chặn, nav/export/whitelist, thiếu
dữ liệu trả 503. Đầu vào hữu hạn rất lớn có thể vẫn tính hữu hạn sau chuẩn hóa;
chỉ từ chối có kiểm soát khi không biến đổi được, không đặt giới hạn lâm sàng giả.

Trí gửi ảnh desktop màn 6: dữ liệu tải thành công, phạm vi 3270/818 và test
cuối 0 hiển thị. Slider/ô số cùng ngưỡng 1, số cảnh báo 0, TN778/FN40 và
Precision/Recall/F1=0; PR-AUC .217076, AP .232494. Ảnh hai hình chọn dòng 1955,
nhãn thật 0, score .596288, TN ở ngưỡng 1; viền đen cùng điểm trên PCA/LDA.
Ảnh cho thấy nhãn PC2 sát vạch số cao nhất; AI đã xoay nhãn dọc, tăng lề trái/
phải và rút gọn chữ số vạch trục, giữ đầy đủ score/tọa độ ở phần thông tin.
Ảnh tiếp theo xác nhận ngưỡng .5 có 236 cảnh báo, TN573/FP205/FN9/TP31,
Precision .131356/Recall .775/F1 .224638. Ví dụ BMI25 trả score .413029 và điểm
tím trên cả hai hình; dòng 1955 chuyển TN ở ngưỡng 1 thành FP ở .5, đúng quy tắc.
Chọn BMI thiếu khóa ô BMI và trả score .409634, PC1 .222248/PC2 -.057734/
LD1 -.004539, không thêm vào metrics. Ảnh responsive 768 có phần đầu/PCA/form
trong khung; hai hình xếp dọc theo CSS, chưa có ảnh riêng phần LD1 ở 768.
Các ảnh vẫn dùng nhãn trục cũ dù đã hướng dẫn tải lại; AI thêm query v=2 vào
URL script để lần tải trang tiếp theo lấy bản sửa nhãn. Chưa có ảnh xác nhận
bản nhãn mới hoặc ngưỡng 0 trên trình duyệt (ngưỡng 0 đã qua kiểm thử API).
Ảnh Network tiếp theo ở 768 có request nguong failed rồi 200, nội dung
hiện trở lại: xác nhận phục hồi tải lại. Chưa có ảnh UI đúng thời điểm offline
để xác nhận trực tiếp thông báo lỗi/ẩn bảng cũ. Chờ review/nghiệm thu task.

AI chạy toàn bộ `python -X utf8 -m unittest discover -s tests -v`:
**158 kiểm thử OK, 65.572 giây**. Chưa ghi nhận Trí chạy các kiểm thử mới.
