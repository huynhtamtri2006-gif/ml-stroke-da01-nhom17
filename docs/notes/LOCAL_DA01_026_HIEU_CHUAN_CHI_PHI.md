# DA01-026 — Thực nghiệm hiệu chuẩn và chi phí, bản cục bộ

Ngày 2026-12-02. Phân công theo kế hoạch: Cao Minh Luân. Bản này do Trí
triển khai trong phiên có AI hỗ trợ để chuẩn bị phần DA01-027 của Trí; không
ghi nhận Luân đã thực hiện hoặc bàn giao. Chưa push, chưa nghiệm thu/đóng Issue.
Nhánh `local/da01-026-calibration-study` kế thừa DA01-024 và DA01-025 cục bộ.

## Phân tích nhiệm vụ và thiết kế khóa trước khi chạy

Theo `docs/issues/DA01-026.md`, `docs/EXPERIMENT_PROTOCOL.md` và phần DA-01
trong `docs/specifications/07_Danh_sach_de_tai.pdf`: cần reliability trước/sau
PAVA ở ít nhất ba k, Brier cạnh PR-AUC theo k, bảng ngưỡng/chi phí và độ nhạy
theo tỷ số chi phí 5–100. Không fit/chọn ngưỡng trên outer evaluation/test cuối.

- Dùng nguyên 25 fold 5×5 đã đóng băng trong `data/splits/cv_5x5.json`.
- Mỗi outer train tách phân tầng 60% model-fit, 20% calibration, 20%
  threshold-validation. Seed đầu = outer seed + 1000×fold; tách calibration
  và threshold dùng seed đầu + 1. Lưu vị trí dòng CSV toàn cục của cả bốn vai trò.
- BoTienXuLy, PCA/LDA và Logistic chỉ fit model-fit. BMI điền trung vị model-fit.
  PAVA chỉ fit score/nhãn calibration, trọng số đơn vị; không dùng class weights
  balanced của Logistic để fit PAVA. Tất cả cấu hình dùng cùng các vai trò.
- 22 cấu hình: full 21 chiều, PCA k=2…21 và LDA 1D/ridge=1e-6. Logistic balanced,
  L2 cố định .1, tol=1e-7, max_iter=20000; phải hội tụ mới lưu checkpoint.
  Đây là thiết kế riêng đã cố định tham số, không lấy tham số thắng từ DA01-020.
  Khác lượng dữ liệu model-fit với DA01-020 nên không gọi so sánh điểm trực tiếp
  giữa hai thí nghiệm là tác động riêng của PAVA.
- Quét từng tỷ số nguyên r=C_FN/C_FP=5…100, C_FP=1, TP/TN chi phí 0.
  Trên threshold-validation, tối thiểu hóa (FP+r×FN)/n; bằng chi phí thì chọn
  ngưỡng cao hơn (ít cảnh báo hơn). Ngưỡng được khóa rồi chấm outer evaluation.
  Đây là chi phí giả định theo kịch bản học thuật, không là giá tiền/y khoa.
- Xét tất cả quyết định score>=ngưỡng khác nhau, gom ties; có phương án không
  cảnh báo bằng nextafter(max_score,+inf). Nếu max_score=1, ngưỡng này có thể
  là 1.0000000000000002, một sentinel cho chính sách không cảnh báo. Không
  làm tròn nó thành 1 trước dự đoán. Cột `no_alert_policy` ghi rõ trường hợp này.
- Brier, PR-AUC hình thang, AP và metrics tại .5 được lưu riêng. PR-AUC/AP lấy
  score liên tục trước ngưỡng, không tính lại từ nhãn dự đoán 0/1.
- Giữ nguyên 1022 mẫu test cuối; số mẫu dùng fit/tune/chấm test cuối bằng 0.
  Không ghi hoặc đổi gói mô hình mặc định đang phục vụ API/web.

## Chạy và kiểm tra

Chạy từ thư mục repo, venv Python 3.12:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_hieu_chuan_chi_phi.py" -v
.\.venv\Scripts\python.exe -X utf8 -m experiments.hieu_chuan_chi_phi --so-fold 25
```

CLI mặc định `--so-fold 1` là pilot cho thư mục mới. Sau khi đã đủ 25 fold,
dùng `--so-fold 25` để kiểm tra/tổng hợp đủ checkpoint; không dùng lệnh pilot
để thu nhỏ kết quả. Đổi source, phiên bản, dữ liệu, CV hoặc danh sách k làm
identity không khớp: chương trình từ chối ghi đè, phải dùng `--output` mới.
Giữ nguyên byte CSV/JSON bằng `.gitattributes -text`. Không xóa checkpoint
khi chỉ muốn chạy tiếp; lệnh 25 sẽ kiểm tra và tái sử dụng fold đã hoàn tất.

Mỗi checkpoint JSON có vai trò, đếm mẫu/dương, tham số PAVA, độ đo, bảng
ngưỡng và reliability. CSV cạnh nó chứa score/nhãn của threshold-validation
và outer evaluation cho từng cấu hình/phương pháp. SHA256 gắn CSV với JSON;
identity có hash dữ liệu, bản chia, thuật toán và phiên bản. Khi resume tính
lại độ đo/ngưỡng/bin từ score, kiểm tra PAVA tái tạo score và chống sai vai trò.
Hash là kiểm tra tính nhất quán, không là chữ ký xác thực tác giả.

## Kết quả thật trong phiên

AI chạy đủ **25/25 fold**, 22 cấu hình×2 trạng thái hiệu chuẩn:

- `results/calibration.csv`: 1100 dòng độ đo (bản sao của bảng trong study).
- `results/calibration_study/calibration.csv`: 1100 dòng độ đo.
- `results/calibration_study/thresholds.csv`: 105600 dòng ngưỡng/chi phí.
- `results/calibration_study/reliability.csv`: 11000 dòng bin, giữ cả bin rỗng.
- `summary.csv`: 44 dòng, mean/sample std (ddof=1)/count cho từng cấu hình.
- `reliability.png`: PCA k=2,12,21 trước/sau PAVA; điểm gộp outer evaluation.
- `brier_pr_auc_by_k.png`: Brier và PR-AUC theo k, mean±sample std 25 fold.
- `identity.json`, `status.json` và 25 cặp JSON/CSV trong `folds/` cho audit.

Mỗi fold: model-fit 1962 mẫu/95–96 dương; calibration 654 mẫu/32 dương;
threshold-validation 654–655 mẫu/32 dương; evaluation 817–818 mẫu/39–40 dương.

Riêng full: Brier trước 0.175456±0.007590, sau 0.043643±0.002303;
PR-AUC trung bình trước 0.201601, sau 0.214642. Không suy ra PAVA luôn tốt hơn
trên dữ liệu mới hoặc mọi k. PAVA có thể tạo ties nên PR-AUC/AP cũng thay đổi.

Trong các cấu hình PCA sau PAVA, PR-AUC trung bình cao nhất **đồng hạng
k=15…21**, 0.214642; Brier thấp nhất k=13, 0.043631. Brier ở k=15 khoảng
0.043643: chênh chỉ 0.000012. Do đó nghiệm cực trị mô tả không trùng nhau,
nhưng chưa có kiểm định để kết luận khác biệt hoặc chọn k triển khai. Không
chọn riêng k=15 như một mức thắng duy nhất; không dùng test cuối để phân xử.

Ví dụ full sau PAVA, mean outer-evaluation theo tỷ số chi phí:

| C_FN/C_FP | Mean ngưỡng đã chọn theo fold | Mean cost | Mean recall |
|---|---:|---:|---:|
| 5 | 0.272992 | 0.237474 | 0.286564 |
| 20 | 0.066318 | 0.465001 | 0.811128 |
| 100 | 0.020117 | 0.774533 | 0.952744 |

Mean ngưỡng chỉ mô tả 25 chính sách đã chọn riêng; không phải ngưỡng chung
được fit. Không so trực tiếp cost giữa các tỷ số như cùng một hàm mục tiêu.
Brier cải thiện không bảo đảm cost cải thiện: ở tỷ số 20, full trước PAVA
mean cost 0.445783, sau PAVA 0.465001 trong thiết kế này.

## Kiểm thử, giới hạn và trạng thái

- AI: 6 kiểm thử mới OK (2.433 giây), kiểm tra quét chi phí khớp brute-force,
  ties/0/1/no-alert, dự đoán evaluation ở score chưa gặp, vai trò tách rời,
  fit spy/perturb dữ liệu giữ riêng, checkpoint sai metrics/ngưỡng/bin/metadata,
  resume không fit lại và hash/identity sai bị chặn.
- AI: chạy lại 9 test calibration OK (0.037 giây), 9 test tích hợp OK
  (1.869 giây). Tổng 24 kiểm thử liên quan đạt; chưa chạy lại toàn bộ suite
  176 cũ trong phiên này vì không sửa module thuật toán/app cũ.
- AI: chạy lại lệnh 25, tất cả 25 checkpoint verified, không fit lại.
- Trí gửi ảnh chạy lệnh `--so-fold 25`: cả 25 checkpoint verified và tổng hợp
  đủ 25/25 fold; gói ứng dụng đang hoạt động không đổi. Trí gửi tiếp ảnh chạy
  `test_hieu_chuan_chi_phi.py`: 6 kiểm thử OK, 2.335 giây. Chưa xác nhận
  nghiệm thu nội dung kết quả/biểu đồ.
- 25 fold lặp phụ thuộc. Thanh std là biến thiên mẫu, không là khoảng tin cậy.
  Reliability gộp các lượt evaluation lặp, không coi chúng là bệnh nhân độc lập;
  bin ít mẫu có thể rất nhiễu. Bảng bin từng fold có counts để kiểm tra.
- Chỉ 32 ca dương dùng fit PAVA mỗi fold: khả năng quá khớp cần trình bày.
  Chưa Wilcoxon/Holm hoặc test cuối, không khẳng định cấu hình thắng thống kê.
- Hiện vật đủ audit khoảng 199 MB, giữ cục bộ; chưa commit/push trong phiên.
  Không đẩy nhánh này lên remote khi còn giữ riêng phần phụ thuộc của Luân.

Bước tiếp: Trí xác nhận lệnh kiểm thử và checkpoint, review kết quả rồi lưu
commit cục bộ. DA01-027 đọc các bảng/hình này để trình bày, phải giữ riêng
khảo sát CV với demo validation đang có trên màn Ngưỡng cảnh báo.
