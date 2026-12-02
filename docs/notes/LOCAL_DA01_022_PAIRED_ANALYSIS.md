# DA01-022 — Phân tích ghép cặp, bản cục bộ

Ngày 2026-12-02. Nhánh `local/da01-022-paired-analysis` kế thừa 027 và các
phần cục bộ trước đó. Phân công kế hoạch: Cao Minh Luân. Triển khai trong
phiên: Trí có AI hỗ trợ; chưa ghi nhận Luân bàn giao hoặc review. Không push
nhánh này. Trí đã gửi ảnh chạy phân tích và 8 kiểm thử đạt; chưa nghiệm thu
nội dung báo cáo hoặc đóng Issue.

## Phân tích nhiệm vụ

DA01-028 cần phần phân tích 022, nhưng bảng mean/std có sẵn chưa kèm kiểm
định ghép cặp. Bổ sung từ kết quả DA01-020 đã lưu, không chạy lại mô hình:
bảng 29 cấu hình, khảo sát k, hiệu số cùng fold và bảng p-value có giới hạn
CV/tuning. Không trộn cohort BMI hoặc nghiên cứu hiệu chuẩn 026.

## Thực hiện

- `analysis/phan_tich_ghep_cap.py` kiểm tra nguồn CSV, manifest chia dữ liệu,
  identity/run, SHA256 và toàn bộ dự đoán của 25 checkpoint; tính lại độ đo
  qua bộ kiểm tra gốc, đối chiếu đủ 725 dòng tổng hợp trước khi phân tích.
- Mốc cố định: `weighted_lr_full`. Mỗi trong 28 cấu hình còn lại so với mốc
  theo PR-AUC hình thang và F1 ở .5. Ghép bằng fold_id, kiểm tra seed và số mẫu.
  AP được báo cáo mô tả riêng, không thay thế PR-AUC hình thang.
- Wilcoxon hai phía, Pratt, xấp xỉ chuẩn; hiệu số kiểm định làm tròn 12 số
  thập phân để tránh sai hạng do roundoff. Giá trị mô tả giữ độ chính xác gốc.
  Toàn hiệu số làm tròn bằng 0: không gọi SciPy, W trống, quy ước p=1 giữ đủ
  family; không coi là chứng minh tương đương.
- Một family Holm 56 phép so sánh, alpha=.05. Kế hoạch hậu nghiệm được ghi
  rõ: đã xem độ đo CV trước đây, không phải tiền đăng ký trước thí nghiệm.
- `analysis/ve_phan_tich_ghep_cap.py` xuất ba PNG: đường k, nhóm cấu hình cố
  định để đọc, hiệu số ghép cặp. Thanh sai số là sample std, không phải CI.
- `results/summary.csv` và `docs/analysis/k_findings.md` là các hiện vật đúng
  đường dẫn yêu cầu; thư mục `results/paired_analysis` giữ cả bản sao, plan,
  bảng hiệu số/p-value, hình và manifest SHA256.

## Kết quả đã quan sát

29 cấu hình × 25 fold; 56 so sánh, 1.400 hiệu số. Final test dùng 0.
PCA cố định có PR-AUC mean lớn nhất quan sát ở k=13: khoảng .197138;
mốc full khoảng .196092. Đây là mô tả sau quét k, không chọn k triển khai.
Sau Holm có 2 quyết định danh nghĩa ở PR-AUC và 10 ở F1. Có 8 so sánh
PR-AUC và 9 so sánh F1 toàn hiệu số làm tròn bằng 0. Xem đầy đủ từng chiều
chênh lệch trong CSV, không diễn giải số quyết định như số mô hình tốt hơn.

Baseline âm có PR-AUC hình thang .524339 do endpoint đường PR nhưng
AP .048679, recall/F1 bằng 0. Không dùng giá trị này để tuyên bố thắng.
Outer CV lặp chia sẻ dữ liệu; giả định độc lập của Wilcoxon không thỏa đầy
đủ. Holm xử lý nhiều so sánh, không sửa phụ thuộc hoặc thiên lệch chọn k.
Không kết luận thắng trên dữ liệu mới từ p-value này.

## Kiểm tra nguồn trên Windows

`experiments/chay_day_du.py` hiện có CRLF. Hash byte hiện tại khác hash LF
đã lưu trong identity cũ; chỉ thay CRLF thành LF trong bộ nhớ thì hash khớp
chính xác. Bộ phân tích ghi `crlf_to_lf_exact_digest` cùng cả hai hash tại
`plan.json` / `historical_source_validation`. Những file còn lại khớp byte.
Không sửa file nguồn lịch sử, identity, checkpoint hoặc CSV dự đoán.
Sai khác nội dung ngoài kiểu xuống dòng bị từ chối và có kiểm thử riêng.
Đây là ngoại lệ của bộ đọc phân tích này, không thay chính sách resume của
runner huấn luyện cũ.

## Kiểm tra đã chạy trong phiên AI

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p test_phan_tich_ghep_cap.py -v
.\.venv\Scripts\python.exe -X utf8 -m analysis.phan_tich_ghep_cap
```

8 tests OK: Holm đối chiếu tính tay; Wilcoxon tính tay cho hạng duy nhất,
ties và zero Pratt; toàn zero/roundoff; ghép sau đảo dòng và ddof=1; dữ liệu
thiếu/trùng/sai cohort/seed/test-used; dự đoán bị sửa; ngoại lệ CRLF chỉ cho
phép đổi xuống dòng. Test audit khóa hàm fit để tránh gọi huấn luyện.
Chạy lại CLI xác minh đủ 25 fold và xuất cùng bộ kết quả; nguồn cũ được
kiểm tra hash cả trước lẫn sau. Đã xem trực tiếp PNG đường k, chữ và thanh
sai số hiển thị đủ.

Trí đã gửi hai ảnh PowerShell ngày 2026-12-02: CLI xác minh đủ 25 fold,
29 configurations, 56 comparisons, 1400 paired differences, no training,
final test used=0; unittest báo `Ran 8 tests in 0.161s`, `OK`. Ảnh được
quan sát trong hội thoại, chưa lưu thành tệp bằng chứng trong repo. Chưa
ghi nhận Trí đọc và nghiệm thu diễn giải thống kê trong báo cáo.

## Tái tạo và bước tiếp

Chạy hai lệnh trên từ thư mục repo bằng venv. Mở
`docs/analysis/k_findings.md`, `results/paired_analysis/wilcoxon.csv` và
`results/paired_analysis/k_curves.png` để đọc. Nếu phiên bản thư viện, nguồn
hoặc mã phân tích đổi, script từ chối trộn plan; xuất sang thư mục mới bằng
`--output results/paired_analysis_new` và kiểm tra khác biệt.
Không xóa plan để che thay đổi. Các tệp results mới được đánh dấu `-text`
trong `.gitattributes` để Git giữ byte của hiện vật và hash.

Trí có thể tự stage/commit phần 022 đã kiểm tra chạy thành công. Sau đó triển khai 028 từ
kết quả 022 + 026, tiếp đến kiểm tra tổng hợp 029. Giữ local vì nhánh kế
thừa phần phân công Luân do Trí triển khai cục bộ.
