# Chỉ số chia dữ liệu

Tạo bản chia từ thư mục gốc dự án:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m data.chia_du_lieu
```

`holdout_80_20.json` chứa chỉ số vị trí dòng từ 0 (không tính dòng tiêu đề),
seed, phiên bản thư viện và SHA-256 CSV gốc. Đây không phải giá trị cột `id`.
Giữ và commit bản chia này để Trí và Luân dùng cùng danh sách mẫu.

- 80% là tập **phát triển**, sẽ tiếp tục được chia fold; chưa gọi tất cả là train.
- 20% là **test cuối**, không dùng để chọn cách xử lý, mô hình, k hoặc ngưỡng.
- Phân tầng theo `stroke`, seed holdout cố định `20262027`.
- Seed cố định phục vụ tái lập, không thay nhiều seed để tìm kết quả đẹp.
- `cv_5x5.json` bổ sung 25 bộ chia trong development; xem `experiments/README.md`.
  Tạo bằng `python -m experiments.chia_fold`, đọc qua `nap_cac_fold()` để kiểm tra
  nguồn và khôi phục train từ phần bù evaluation. Chưa huấn luyện hoặc đánh giá CV.
- Chưa học bất cứ thông số điền khuyết, chuẩn hóa, PCA/LDA hoặc mô hình nào.

Khi sử dụng sau này: kiểm tra SHA-256, số dòng và tính hợp lệ chỉ số trước,
rồi lấy dữ liệu bằng `X.iloc[indices]`, `y.iloc[indices]`. Không sử dụng lại
chỉ số nếu CSV bị đổi nội dung hoặc thứ tự dòng.

Chạy lại cùng cấu hình giữ nguyên file. Nếu khác dữ liệu, seed hoặc phiên bản,
chương trình báo lỗi và không ghi đè. Không xóa bản chia chỉ để vượt qua lỗi;
cần kiểm tra nguyên nhân và quyết định phiên bản dữ liệu/giao thức rõ ràng.

AI hỗ trợ tạo mã và kiểm thử; thành viên trực tiếp chạy và ghi nhận kết quả thật.
