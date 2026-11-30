# DA01-021 — Tổng hợp CV và khảo sát BMI

Sinh bằng `.\.venv\Scripts\python.exe -X utf8 -m analysis.so_sanh` sau khi có đủ
checkpoint. Lệnh chỉ đọc nguồn, kiểm tra lại hash/nhãn/score/cohort/metrics,
không huấn luyện; chỉ ghi thư mục này. Màn `/so-sanh` và API chỉ đọc hiện vật.

| Phạm vi | Cấu hình | Dòng từng fold | Evaluation |
|---|---:|---:|---|
| full_cv | 29 | 725 | Toàn evaluation của DA01-020, BMI trung vị train |
| bmi_common | 8 | 200 | Cùng mẫu có BMI quan sát, bốn cách × full/PCA90 |
| bmi_all | 6 | 150 | Toàn evaluation, ba cách điền × full/PCA90 |

Mỗi cấu hình có đúng cùng 25 fold phân tầng (5 × 5), 3 inner fold tuning trong
outer train. Test cuối được sử dụng 0, giữ riêng 1022 mẫu. Không gộp ba bảng.
Các score xuất hiện ở hai cohort BMI không phải các mẫu độc lập để cộng chung.

## Hiện vật và định nghĩa

- `so_sanh.json`: metadata/provenance hash CSV, holdout, CV, run/identity/bảng
  metrics nguồn; các bảng và SHA-256 của CSV/PNG sinh ra.
- `{scope}_summary.csv`: mean và **sample std ddof=1**, số fold, min/max counts,
  số chiều; BMI thêm k90/phương sai train. Không lấy std/sqrt(n), không gọi CI.
- `{scope}_folds.csv`: toàn bộ dòng gốc đúng phạm vi, giữ config_id/fold_id,
  tham số, số mẫu và metrics để truy vết. Không chỉ xuất các kết quả tốt.
- `{scope}_{metric}.png`: 15 biểu đồ (3 phạm vi × 5 độ đo), mean ± std, giữ
  thứ tự cấu hình thay vì xếp hạng. Thanh sai số có thể vượt miền [0,1]; không
  cắt về biên vì đó không phải khoảng xác suất hoặc khoảng tin cậy.

Precision/Recall/F1 dùng ngưỡng cố định 0.5, chưa hiệu chuẩn. PR-AUC hình thang
và Average Precision tính riêng từ score. Score hằng của always_negative có
PR-AUC hình thang cao do endpoint; AP bằng prevalence, F1=0. Không dùng chỉ số
PR-AUC đó đơn lẻ để tuyên bố baseline tốt nhất.

Thời gian ở bảng full là tuning + fit mô hình cuối + chấm điểm; **không bao gồm**
cache tiền xử lý/PCA/LDA dùng chung. Không phải thời gian toàn pipeline hay
độ trễ API. Bảng BMI chưa đo riêng thời gian từng cấu hình, không điền 0 giả.

## Giới hạn

Cohort observed-only không đại diện toàn quần thể; drop_rows còn thay số mẫu
train và số dương. Ba cách điền được chấm thêm trên toàn evaluation, vẫn dùng
L2 chọn từ inner observed-only. Các lần lặp CV có phụ thuộc; std mô tả biến
thiên. Chọn k cao nhất trên chính bảng khảo sát rồi dùng cùng điểm số sẽ có
thiên lệch. Chưa có Wilcoxon hoặc kết luận cấu hình thắng (DA01-022).

## Minh chứng

Trí chạy đủ BMI 350/350 và năm test runner OK (52.799 giây), ảnh terminal.
AI hỗ trợ tổng hợp/mã màn hình/kiểm thử; chạy toàn bộ 151 kiểm thử OK (60.735
giây), bao gồm kiểm tra score/checkpoint thật không fit và API/export. Trí đã
gửi ảnh desktop và responsive 768: biểu đồ F1, bảng hiệu năng/counts, cuộn ngang
và mục thời gian BMI hiển thị; đã tải hai CSV. Chưa xác nhận số dòng trong file
tải, viewport desktop chính xác 1920 hoặc nghiệm thu. Ảnh Network tiếp theo có
failed rồi API/PNG 200 và dữ liệu hiện lại, xác nhận phục hồi tải lại; chưa có
ảnh UI tại thời điểm offline.
