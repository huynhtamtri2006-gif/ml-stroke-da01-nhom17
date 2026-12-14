# Bản nháp bàn giao riêng DA01-025, DA01-027, DA01-029

Ngày kiểm tra: 14/12/2026. Người phụ trách ba nhiệm vụ: Huỳnh Tâm Trí;
việc tách nhánh, xử lý xung đột và kiểm tra có AI hỗ trợ.

## Trạng thái sau khi bổ sung phụ thuộc

Theo yêu cầu tiếp theo của Trí, nhánh đã tích hợp
`tri/support-luan-022-024-026-028` bằng commit `f0a5900`. Phụ thuộc 024/026/022/028
đã có trên bản này, chưa push và chưa merge main. Trước khi merge phần ứng
dụng, đưa PR phụ thuộc lên main trước để phần diff của ứng dụng chỉ còn
công việc 025/027/029 và các ghi chú/sửa tích hợp liên quan.

Kiểm tra mới trên nhánh sau tích hợp: **22 tests OK** cho ba nhóm 025/027/029
(4,235 giây). `python -X utf8 -m app.chuan_bi` hoàn tất: 5 mô hình demo,
train 3.270/validation 818/test dùng 0, save/load giữ dự đoán, report nghiên
cứu đủ 25 fold, 6 trang có tài nguyên cục bộ và ID duy nhất. Đã cập nhật
metadata hash bundle và bản kiểm tra UI của lần chuẩn bị này; các chỉ số
mô hình không đổi. Không phải kiểm thử trình duyệt toàn diện hoặc trên máy khác.

Gói demo và CSV nguồn vẫn bị bỏ qua Git, cần chuẩn bị khi chạy trên máy nhận.
Không đưa nhiệm vụ 030 hoặc các kết quả test cuối vào nhánh.
Chưa tự đóng nhiệm vụ hoặc xác nhận toàn bộ nghiệm thu thủ công của 029.

## Lịch sử tách riêng ban đầu, trước khi bổ sung phụ thuộc

Nhánh `tri/da01-025-027-029-draft` xuất phát từ `origin/main` tại `6fcb080`.
Chỉ đưa ba commit công việc của Trí vào nhánh để lưu và review:

| Nhiệm vụ | Commit nguồn cục bộ | Commit trên nhánh nháp |
|---|---|---|
| 025: tích hợp và kiểm thử API | `a6b18a1` | `3098992` |
| 027: hoàn thiện sáu màn hình | `1b44b54` | `daaadbc` |
| 029: kiểm tra ứng dụng | `7c45bd2` | `727ab40` |

Khi mới tách, bản nháp chờ phụ thuộc và chưa chạy độc lập. Trạng thái này
đã được thay bằng kết quả tích hợp/kiểm tra mới ở đầu tài liệu.

## Phụ thuộc từng thiếu trong bản nháp ban đầu

- 024: `models/calibration.py`, PAVACalibrator cho gói tích hợp và các test.
- 026: bộ nguồn `results/calibration_study/` để sinh/xác minh phần nghiên cứu.
- 022: `analysis/phan_tich_ghep_cap.py`, được bộ kiểm tra 029 import trực tiếp.
- 028: các hiện vật `results/results_report/` được kiểm tra tính toàn vẹn trong 029.
- Gói demo trong `app/models/` và CSV nguồn bị bỏ qua Git phải được chuẩn bị
  đúng quy trình trước khi thử chạy; hiện chưa chuẩn bị trong bản làm việc này.

Trong lần tách ban đầu, không đưa các commit 022/024/026/028/030 vào lịch sử mới. Không thêm mã PAVA,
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

## Kiểm tra lịch sử trước khi tích hợp phụ thuộc

- Lịch sử mới chỉ có ba commit công việc trên; không kế thừa năm commit cục bộ
  022/024/026/028/030. Kiểm tra không còn file xung đột trong index.
- `python -X utf8 -m unittest discover -s tests -p test_tich_hop.py -v`:
  **không chạy được bộ test**, lỗi import `ModuleNotFoundError: No module named
  'models.calibration'`. Đây là phụ thuộc 024 chưa đưa vào, không ghi test đạt.
- App cũng báo thiếu các manifest demo vì chưa sinh gói mô hình trong bản này.
- Các log test đạt được giữ nguyên từ commit nguồn là **kết quả lịch sử trên
  bản cục bộ đầy đủ phụ thuộc**, không phải kết quả đạt trên nhánh nháp này.
- Chưa chạy lại CV, chấm test cuối, quay video hoặc kiểm thử người dùng.

## Điều kiện review/merge hiện tại

Merge PR phụ thuộc trước; nhánh ứng dụng hiện đã chứa đúng các commit đó.
Giữ nguyên các commit phụ thuộc khi merge PR đầu để Git nhận đúng lịch sử.
Các nhóm test mới và bước chuẩn bị đã đạt như ghi ở đầu tài liệu; kiểm tra
tiếp các mục thủ công còn mở, theo yêu cầu review của repo. Không dùng log
lịch sử để thay kết quả chạy mới hoặc tự đóng nghiệm thu nhiệm vụ.
