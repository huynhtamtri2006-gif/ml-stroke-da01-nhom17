# Bàn giao phần hỗ trợ 022, 024, 026, 028

Ngày 14/12/2026. Theo kế hoạch bốn nhiệm vụ thuộc Cao Minh Luân. Bản hỗ trợ
do Huỳnh Tâm Trí thực hiện trong phiên có AI hỗ trợ; không ghi nhận Luân tự
viết, review hoặc bàn giao khi chưa có bằng chứng. Việc chuẩn bị nhánh để
push được Trí cho phép ở phiên này, thay lựa chọn giữ cục bộ trong nhật ký cũ.

Nhánh `tri/support-luan-022-024-026-028` xuất phát từ main `6fcb080`.

- 024: Brier, reliability và PAVA tự viết, cùng kiểm thử.
- 026: runner hiệu chuẩn/chi phí và kết quả đủ 25 fold đã lưu.
- 022: phân tích ghép cặp, bảng Wilcoxon/Holm và giới hạn diễn giải.
- 028: bảng/hình tổng hợp từ các nguồn nghiên cứu đã lưu.

## Điều chỉnh để bàn giao trước phần ứng dụng

Test 026 trước đây import hàm tạo dữ liệu tổng hợp từ driver 025, kéo theo
mã ứng dụng. Hàm `tao_fixture` được trích nguyên vẹn vào
`experiments/du_lieu_thu_hieu_chuan.py`; test 026 dùng helper này. Không đổi
thuật toán PAVA, mô hình, thiết kế, nhãn hay kết quả nghiên cứu đã lưu.

Thêm quy tắc `-text` cho hai mã phân tích được ghi hash trong plan 022 để
Git không tự đổi LF thành CRLF khi checkout trên Windows. Các hash lịch sử
vẫn giữ nguyên; không nới điều kiện kiểm tra để chấp nhận nội dung khác.

## Kiểm tra thực sự trên nhánh này

- Bốn nhóm `test_calibration.py`, `test_hieu_chuan_chi_phi.py`,
  `test_phan_tich_ghep_cap.py`, `test_tong_hop_ket_qua.py`:
  **29 tests OK**, thời gian bộ test 5,374 giây trên máy hiện tại.
- `analysis.tong_hop_ket_qua --output <thư mục kiểm tra riêng>`:
  xác minh đủ 25 checkpoint 026, score/PAVA/ngưỡng/bin, nguồn phân tích 022
  và bảng tổng hợp. Kết thúc `028 report complete`, `no training`,
  `final test used=0`. Không ghi đè bộ kết quả gốc.
- Lần kiểm tra ban đầu bị chặn do hash mã phân tích lệch kiểu xuống dòng;
  đã giữ đúng byte và chạy lại thành công. Không chỉnh số liệu để vượt kiểm tra.
- CSV nguồn được cung cấp cục bộ theo hướng dẫn dữ liệu, vẫn bị bỏ qua Git.

Các số thời gian là phép đo trong lượt kiểm tra này, không là cam kết mọi máy.
Chưa xác nhận Luân đã review hoặc toàn bộ tiêu chí nhiệm vụ đã được nghiệm thu.

## Phạm vi không đưa lên

Nhánh không có các commit ứng dụng 025/027/029, không có mã, mô hình hay
kết quả chấm test cuối 030. Không chạy lại huấn luyện thực nghiệm hoặc chấm
holdout để chuẩn bị nhánh này. Nhật ký có câu “chưa test cuối” mô tả thời
điểm nghiên cứu cũ; các nghiên cứu này vẫn không dùng test cuối.

Sau khi review và merge nhánh này, tích hợp riêng phần 025/027/029 của Trí.
