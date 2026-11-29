# DA01-017 — Màn Giảm chiều và sinh hình

Phụ trách: Huỳnh Tâm Trí. AI hỗ trợ mã, kiểm thử và tài liệu.
Chưa nghiệm thu task; đã nối giao diện, chờ Trí kiểm tra trình duyệt.

## Bước 1 — Sinh dữ liệu và hình

`analysis/ve_hinh.py` tái tạo chuỗi train demo bằng các hàm PCA/LDA đã kiểm chứng.
Hai báo cáo phải cùng nguồn, holdout, train/validation và thứ tự đặc trưng.
Kiểm tra nguồn không bị đổi trong lúc sinh. Tọa độ PCA được tính bằng transform
thật; kiểm thử đối chiếu với phép nhân ma trận dữ liệu centered và hệ số hướng.
PCA không nhìn nhãn khi fit, nhãn dùng tô màu; LDA chỉ học từ nhãn train.

Hiện vật `results/giam_chieu/`: bốn PNG, hai CSV tọa độ, JSON schema v1 và README
hiển thị hình trực tiếp trên GitHub. Có đủ hệ số các hướng PCA để màn hình chọn k
và xem bảng hệ số. PC1–PC2 không chuyển động giả khi đổi k >= 2.

AI chạy CLI: train/validation 3270/818, tọa độ PCA/LDA 4088/4088, test cuối 0.
AI chạy bốn kiểm thử `test_ve_hinh.py`: OK, gồm tọa độ khớp phép nhân ma trận,
không thay nguồn, không chứa test cuối, đổi đặc trưng test không đổi tọa độ/hệ số,
lưu đủ PNG/CSV/JSON và từ chối hash sai. AI đã mở xem PC1–PC2 và hệ số PCA.
Trí đã chạy CLI và bốn kiểm thử: OK (ảnh terminal), đã xem hình trên màn Giảm chiều.

## Bước 2 — Màn Giảm chiều

`/giam-chieu` đọc `/api/giam-chieu` và hiện các PNG qua API hiện vật có whitelist.
Không fit khi request. Kiểm tra schema v1, hash CSV/holdout, phân hoạch development,
phương sai, ma trận hệ số, ngưỡng giữ phương sai. PNG/CSV phải khớp hash trong báo cáo.
Thiếu hoặc sai dữ liệu trả 503; trang vẫn mở và cho tải lại. Tệp ngoài whitelist trả 404.

Giao diện có thanh chọn k=2..21, nút 80/90/95%, số chiều và phương sai giữ lại,
bảng phương sai, chọn PC để xem hệ số, PC1–PC2, histogram LDA và tải CSV/JSON.
Đổi k không thay ảnh PC1–PC2. Các bảng dùng textContent, không nội suy HTML từ dữ liệu.
Tải lỗi sẽ ẩn kết quả cũ; ảnh lỗi có thông báo riêng. CSS ảnh co theo chiều rộng,
bảng cuộn trong vùng riêng. Không tải CDN.

AI chạy năm kiểm thử `test_api_giam_chieu.py`: OK, bao gồm đối chiếu dữ liệu/tệp,
không fit/ghi nguồn/thay gói dự đoán, schema/hash/hệ số sai, test lọt vào train,
PNG bị đổi/thiếu, 503 khi thiếu báo cáo và truy cập nav/tài nguyên/whitelist.
AI chạy toàn bộ 118 kiểm thử: OK. Trí cũng đã trực tiếp chạy toàn bộ 118 kiểm thử,
bao gồm năm kiểm thử API mới: OK, 8.673 giây (ảnh terminal).
Chưa kiểm chứng JavaScript/bố cục bằng trình duyệt tự động.

## Kiểm tra trình duyệt của Trí

Ảnh desktop xác nhận k=6 giữ 80,6%, k=11 giữ 96,93%, bảng phương sai đánh dấu
đúng PC giữ lại, chọn PC2 hiển thị bảng hệ số; hình PC1–PC2 và LDA tải đầy đủ.
Ảnh thu hẹp cho thấy phần chọn k xuống dòng gọn và bảng hệ số cuộn trong vùng riêng.
Ảnh DevTools xác nhận Responsive 768 × 642, bố cục đầu trang và phạm vi dữ liệu
không bị che. Sau phép thử kết nối, Network còn yêu cầu fetch thất bại trước đó;
lần tải lại kế tiếp API và cả bốn PNG trả 200, giao diện báo đã tải kết quả.
Chưa có ảnh trạng thái thông báo lỗi/ẩn kết quả tại thời điểm offline.

## Phần còn lại

- Bổ sung kiểm tra nút 90%, tải CSV/JSON và chiều rộng chính xác 1920 nếu cần nghiệm thu đủ kích thước.
- Bổ sung ảnh offline nếu cần minh chứng thông báo lỗi; chuẩn bị commit/PR và tự nghiệm thu.
- Chưa có notebook tổng hợp hoặc so sánh hiệu năng phân loại sau PCA/LDA.
