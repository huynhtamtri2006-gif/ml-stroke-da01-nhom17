# DA01-028 — Tổng hợp kết quả, bản cục bộ

Ngày 2026-12-02. Nhánh `local/da01-028-results-report` kế thừa 022 commit
`4cd48d7`, 027 và các phần cục bộ trước. Phân công kế hoạch thuộc Cao Minh
Luân; triển khai trong phiên do Trí có AI hỗ trợ. Chưa ghi nhận Luân bàn
giao/review, chưa commit/push phần 028, chưa nghiệm thu hoặc đóng Issue.

## Phân tích nhiệm vụ

Deliverables: hình/bảng baseline, k, calibration và dự thảo kết luận. Phải
có số thật kèm uncertainty, tách AP/PR-AUC, giữ cả kết quả bất lợi và hướng
mở rộng. Phụ thuộc 022 + 026; bổ sung BMI 021 để trình bày phạm vi mở rộng.
Không huấn luyện lại, không dùng final holdout, không sửa ứng dụng hoặc
các hiện vật lịch sử. Các kết quả từ thiết kế khác nhau phải đọc riêng.

## Thay đổi

- `analysis/tong_hop_ket_qua.py`: bộ đọc/tổng hợp chỉ đọc các kết quả cũ.
  Kiểm tra manifest 022, tám hiện vật và mọi hash nguồn/score trong plan;
  không tái tính p-value hoặc thay quy tắc so sánh đã lưu.
- Nghiên cứu 026: kiểm tra identity/status/design/code/input hashes; đọc
  đủ 25 JSON/CSV checkpoint. Bộ kiểm tra gốc tính lại metrics, PAVA,
  ngưỡng từ threshold-validation và reliability bins, rồi đối chiếu các
  bảng tổng hợp. Không gọi runner có thể fit khi thiếu checkpoint.
- BMI: bộ đọc báo cáo 021 kiểm tra giao thức, hash nguồn tổng hợp và
  identity/run. 028 kiểm tra thêm mọi artifact hash của báo cáo; không
  tuyên bố audit lại dự đoán từng dòng BMI.
- Hash nguồn được kiểm tra lại sau xuất. Ngoại lệ đổi CRLF sang LF chỉ
  được chấp nhận khi hash chuẩn hóa khớp chính xác lịch sử, ghi rõ trong
  manifest; không sửa byte nguồn lịch sử. Chi tiết ngoại lệ của 022 vẫn
  nằm trong plan 022 được dẫn nguồn.
- Xuất `results/results_report`: 8 CSV, 6 PNG, report.md và manifest.json.
  Năm hình kế thừa nguồn 022/026; hình mới `cost_full.png` biểu diễn đủ
  tỷ số 5–100 cho full, cả hai phương pháp. Dải là mean±sample std, không
  phải CI; có thể vượt biên [0,1] khi đó là dải std của recall.
- Các CSV gồm main29, PCA20, calibration44, hiệu số calibration22,
  cost4224, Wilcoxon56, BMI common8/all6. Hiệu số sau−trước ghép fold_id;
  std được tính trên hiệu số, không lấy hiệu hai std. Mỗi nhóm 25 fold.
  Cost giữ mean/std/count, FP/FN và tỷ lệ chọn phương án không cảnh báo.
- `docs/analysis/results_findings.md`: bản đọc trong docs, cùng nội dung
  phân tích với report.md; liên kết tương đối điều chỉnh theo vị trí.
  Manifest ghi hash bản docs riêng. `.gitattributes` giữ byte đầu ra mới.

## Kết luận dự thảo và kết quả bất lợi

Đây là mô tả development, chưa chọn mô hình/ngưỡng triển khai. Bảng chính
có đủ 29 cấu hình; nhóm hiển thị cố định để đọc. PCA13 đạt PR-AUC mean
.197138±.048437 so với full .196092±.048616 trong khảo sát đã xem kết quả;
không kết luận thắng. Baseline hằng có PR-AUC hình thang .524339 nhưng AP
.048679, recall/F1=0; cảnh báo endpoint được giữ ngay cạnh bảng.

Drop-row bỏ 113–131 mẫu train/fold, trong đó 21–27 nhãn dương. BMI common
và all giữ bảng riêng, không coi khác biệt quần thể là cải thiện mô hình.

Full PAVA giảm Brier .175456±.007590 → .043643±.002303, nhưng AP giảm
.211181±.048114 → .178987±.036266, recall .5 giảm .832256±.069349 →
.028308±.046122. Mean/std hiệu số ghép cũng có trong báo cáo. Tại tỷ số
chi phí20, cost mean trước/sau .445783/.465001: hiệu chuẩn tốt hơn theo
Brier không bảo đảm cost thấp hơn. Không dùng mean ngưỡng làm ngưỡng app.

Giới hạn: fold lặp phụ thuộc, uncertainty là sample std; điều chỉnh Holm
không sửa phụ thuộc hoặc chọn k hậu nghiệm; 32 ca dương calibration/fold,
bin thưa và score đồng hạng; chưa có đánh giá dữ liệu ngoài hoặc test cuối.
Đề xuất bước tiếp là khóa quy trình chọn cấu hình/ngưỡng, đánh giá phù hợp
và chỉ chấm holdout sau khi khóa; không ghi các hướng tiếp như đã hoàn tất.

## Kiểm tra trong phiên AI

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p test_tong_hop_ket_qua.py -v
.\.venv\Scripts\python.exe -X utf8 -m analysis.tong_hop_ket_qua
```

6 tests OK: mean/sample std tính tay; hiệu số cùng fold sau đảo dòng;
từ chối thiếu/trùng cặp/sai population hoặc method; aggregate sửa/thiếu/
trùng/schema sai; nguồn đổi trước/sau đọc; identity sai bị từ chối trước
khi đọc score hoặc gọi fit. Chạy CLI trên toàn nguồn đã hoàn tất 25 fold.
Đã xem hình cost_full.png trực tiếp, hai đường/dải và chữ hiển thị đủ.
Không chạy lại toàn bộ test ứng dụng vì không đổi ứng dụng hoặc mô hình.

Trí đã gửi ảnh PowerShell ngày 2026-12-02: CLI xác minh đủ 25 fold 026,
hiển thị `028 report complete`, `no training`, `final test used=0` và trả
về prompt không có lỗi. Đầu ảnh có dòng `OK` của lệnh trước, nhưng không
thấy tên lệnh hoặc số tests; không dùng riêng ảnh này để xác nhận số tests.
Ảnh mới ở hội thoại, chưa lưu thành tệp trong repo. Chưa xác nhận người
dùng đọc nội dung báo cáo. Không đánh dấu nghiệm thu dựa riêng vào script chạy.

## Cách đọc và bước tiếp

Mở `docs/analysis/results_findings.md` bằng Markdown preview. Bảng gốc,
hình và manifest tại `results/results_report/`. Có thể xuất bản khác qua
`--output results/results_report_new`; chỉ xuất mặc định mới cập nhật bản
docs. Nguồn thiếu/sai hash sẽ dừng; không tự huấn luyện bù.

Trí chạy hai lệnh và đọc diễn giải, sau đó tự stage/commit riêng phần 028.
Giữ local vì kế thừa phần phân công Luân được Trí triển khai cục bộ.
Tiếp theo 029 kiểm tra tổng hợp responsive/offline/demo trên bản 027+028;
chưa coi 028 là bằng chứng đã thử máy khác hoặc đã có ba người dùng UX.
