# Bản nháp bàn giao riêng DA01-025, DA01-027, DA01-029

Ngày kiểm tra: 14/12/2026. Người phụ trách ba nhiệm vụ: Huỳnh Tâm Trí;
việc tách nhánh, xử lý xung đột và kiểm tra có AI hỗ trợ.

## Phạm vi và trạng thái hiện tại

Nhánh `tri/da01-025-027-029-draft` xuất phát từ `origin/main` tại `6fcb080`.
Chỉ đưa ba commit công việc của Trí vào nhánh để lưu và review:

| Nhiệm vụ | Commit nguồn cục bộ | Commit trên nhánh nháp |
|---|---|---|
| 025: tích hợp và kiểm thử API | `a6b18a1` | `3098992` |
| 027: hoàn thiện sáu màn hình | `1b44b54` | `daaadbc` |
| 029: kiểm tra ứng dụng | `7c45bd2` | `727ab40` |

Đây là **bản nháp đang chờ phụ thuộc, chưa sẵn sàng merge hoặc chạy độc lập**.
Không đóng các nhiệm vụ từ việc push nhánh này. Giữ PR ở trạng thái Draft.

## Phụ thuộc chưa có trên nhánh

- 024: `models/calibration.py`, PAVACalibrator cho gói tích hợp và các test.
- 026: bộ nguồn `results/calibration_study/` để sinh/xác minh phần nghiên cứu.
- 022: `analysis/phan_tich_ghep_cap.py`, được bộ kiểm tra 029 import trực tiếp.
- 028: các hiện vật `results/results_report/` được kiểm tra tính toàn vẹn trong 029.
- Gói demo trong `app/models/` và CSV nguồn bị bỏ qua Git phải được chuẩn bị
  đúng quy trình trước khi thử chạy; hiện chưa chuẩn bị trong bản làm việc này.

Không đưa các commit 022/024/026/028/030 vào lịch sử mới. Không thêm mã PAVA,
runner nghiên cứu, bộ kết quả nghiên cứu đầy đủ hoặc bất kỳ file test cuối nào.
Các bảng/hình rút gọn trong `results/app/research/` và bản chụp bảng trong
`results/app_validation_029/` được giữ theo đúng đầu ra của các commit 027/029;
chúng lấy nguồn từ nghiên cứu 026, không thay thế bộ nguồn 026 và không được
ghi nhận như Trí tự thực hiện nghiên cứu đó trong ba nhiệm vụ này.

## Xử lý xung đột

Giữ favicon trên cả sáu trang, route icon và thông báo lỗi kết nối tiếng Việt
đã có trong main. Hợp nhất các thẻ script/cache version với thay đổi 025/027.
`.gitattributes` chỉ thêm quy tắc cho hiện vật 025/027/029, không nhập các quy
tắc kết quả nghiên cứu 022/026/028 từ ngữ cảnh cũ.

## Kiểm tra trên chính nhánh nháp

- Lịch sử mới chỉ có ba commit công việc trên; không kế thừa năm commit cục bộ
  022/024/026/028/030. Kiểm tra không còn file xung đột trong index.
- `python -X utf8 -m unittest discover -s tests -p test_tich_hop.py -v`:
  **không chạy được bộ test**, lỗi import `ModuleNotFoundError: No module named
  'models.calibration'`. Đây là phụ thuộc 024 chưa đưa vào, không ghi test đạt.
- App cũng báo thiếu các manifest demo vì chưa sinh gói mô hình trong bản này.
- Các log test đạt được giữ nguyên từ commit nguồn là **kết quả lịch sử trên
  bản cục bộ đầy đủ phụ thuộc**, không phải kết quả đạt trên nhánh nháp này.
- Chưa chạy lại CV, chấm test cuối, quay video hoặc kiểm thử người dùng.

## Điều kiện trước khi bỏ Draft

Sau khi các phụ thuộc được bàn giao và merge theo quyết định của nhóm, cập
nhật nhánh này với main, chuẩn bị các hiện vật demo và chạy lại các nhóm test
025/027/029 trong chính bản tích hợp. Rà sáu màn hình và các mục nghiệm thu
còn mở. Chỉ chuyển PR sang sẵn sàng review/merge khi các kiểm tra thực tế đạt.
Không dùng log lịch sử để thay lượt kiểm tra sau tích hợp.
