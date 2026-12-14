# DA01-024 — Bản hỗ trợ cục bộ: Brier / reliability / PAVA

Ngày: 02/12/2026. Theo phân công: Cao Minh Luân. Thực hiện trong phiên của
Huỳnh Tâm Trí; AI hỗ trợ mã, kiểm thử, tài liệu. Chưa ghi nhận Luân thực hiện
hoặc bàn giao phần này. Chưa nghiệm thu nhiệm vụ.

## Phạm vi cục bộ theo yêu cầu Trí

Làm trên `local/da01-024-calibration`, không push phần hỗ trợ Luân lên GitHub.
Các file của bước này chỉ gồm:

- `models/calibration.py`
- `tests/test_calibration.py`
- `docs/notes/LOCAL_DA01_024_CALIBRATION.md`

Không sửa app, CSV, bộ chia, mã/hiện vật đã khóa DA01-020/021, Issue hoặc bảng
phân công chung. Không tự commit/push. Nếu cần lưu Git cục bộ, chỉ stage ba
file trên và commit trên nhánh local; không `git add .` chung với phần của Trí.
Tiền tố local là quy ước, không tự ngăn git push. Khi làm nhánh công việc
được phép đưa lên GitHub, cần tách nhánh/bản làm việc để không mang theo commit
này. Nhánh dùng để push phải xuất phát từ main phù hợp, không từ nhánh local.

Không chuyển nhánh khi ba file còn untracked rồi giả định chúng tự biến mất:
file untracked vẫn có thể đi theo thư mục. Trước bước công việc khác, lưu bản
cục bộ riêng hoặc dùng worktree riêng; kiểm tra tên file/commit trước stage.
Chờ Luân bàn giao module tương thích trước khi đưa mã ứng dụng phụ thuộc vào
module đó lên main. Không đổi tên người thực hiện cho công việc đã làm.

## Phân tích nhiệm vụ và phụ thuộc

DA01-016 đã có metrics/CV; DA01-020 có 29 cấu hình x 25 fold. DA01-024 xây
thuật toán hiệu chuẩn để chuẩn bị DA01-025 (tích hợp/kiểm thử) và DA01-026
(thực nghiệm hiệu chuẩn/ngưỡng theo chi phí). Bước này chỉ triển khai thuật
toán và nghiệm kiểm tra, chưa fit trên score thật hoặc sửa xác suất của app.

Ba phần:

1. Brier nhị phân = sum(w*(p-y)^2)/sum(w), mặc định w=1, miền [0,1]. Đây là
   sai số xác suất, không phải chỉ số chỉ đo riêng calibration; còn phụ thuộc
   khả năng phân biệt và tỷ lệ lớp. Không dùng Brier đơn lẻ kết luận mọi mặt.
2. Reliability dùng các bin đều đặt trước trên [0,1]. Hoành độ là mean score,
   tung độ là tỷ lệ dương; kèm số mẫu/dương và Brier trong bin. Bin rỗng giữ
   n=0 và giá trị None, không điền 0 giả hoặc nối đường qua điểm không có mẫu.
3. PAVA học ánh xạ không giảm từ score calibration đến nhãn calibration, tối
   thiểu hóa sai số bình phương có trọng số. Tự viết bằng NumPy, không gọi
   IsotonicRegression trong lõi; sklearn chỉ dùng làm tham chiếu trong test.

## Quy ước và lý do

- Score đầu vào là vector xác suất hữu hạn [0,1], nhãn 0/1 cùng số mẫu.
- Brier không nhân đôi theo tổng sai số cả hai cột lớp. Mặc định không dùng
  class weights của classifier balanced khi hiệu chuẩn xác suất quần thể.
- PAVA sort score, gom ties bằng tổng trọng số và tổng w*y, sau đó gộp các
  khối kề vi phạm tính không giảm. Score trùng luôn cho cùng xác suất.
- Nội suy tuyến tính giữa các score calibration duy nhất; ngoài miền đã fit
  nhưng còn trong [0,1] thì clip về giá trị hai đầu. Không tự fit lại trên
  dữ liệu cần dự đoán. Score hằng cho hằng số là tỷ lệ dương calibration.
- Hỗ trợ trọng số dương; không nhận trọng số 0/âm/NaN/inf. Chuẩn hóa trọng số
  theo max để tránh tràn tổng, không đổi nghiệm; tỷ lệ gây underflow báo lỗi.
- Nhãn calibration một lớp vẫn có nghiệm toán học; runner thật cần báo số
  mẫu/lớp và không diễn giải nghiệm này là đủ bằng chứng hiệu chuẩn tốt.
- Reliability không trọng số, mọi mẫu trong cohort có trọng số bằng nhau.
  Bin đầu [0,1/B], các bin sau (lower,upper], phù hợp tham chiếu sklearn.
- `fit(scores_calibration, y_calibration)` tách với `predict(scores)`; predict
  không nhận nhãn evaluation. Fit lỗi xóa trạng thái cũ. `to_dict/from_dict`
  lưu tham số số học, kiểm tra schema/kích thước/miền/thứ tự; chưa ghi file.

Giao thức thực nghiệm vẫn theo `docs/EXPERIMENT_PROTOCOL.md`: trong outer train
tách model-fit / calibration / threshold-validation, tất cả phân tầng. PAVA
chỉ fit calibration; ngưỡng chọn threshold-validation. Outer evaluation chỉ
chấm chuỗi đã khóa, test cuối giữ riêng. Các hàm số học không biết chỉ số
dòng, nên runner tương lai phải kiểm tra phân hoạch/chỉ số để chống rò rỉ.
Không fit PAVA lên toàn bộ score evaluation đã lưu rồi báo Brier trên chính
các nhãn đó như kết quả độc lập. PAVA có thể tạo ties làm thay đổi PR-AUC/AP;
không hứa calibration giữ nguyên độ đo xếp hạng hoặc luôn tốt hơn ở evaluation.

## Kiểm tra đã thực sự chạy

AI chạy:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m models.calibration
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_calibration.py" -v
```

Ví dụ tổng hợp, không phải CSV Stroke:

- Calibration: p=[.1,.4,.6,.9], y=[0,1,0,1]. PAVA tại các điểm này = [0,.5,.5,1].
- Evaluation khác: p=[.2,.5,.8], y=[0,1,1]. Sau PAVA = [1/6,.5,5/6].
- Brier evaluation trước .110000 / sau .101852 (11/108). Đây chỉ là nghiệm
  minh họa, không chứng minh hiệu chuẩn luôn cải thiện trên dữ liệu mới.
- Reliability sau PAVA với 4 bin có counts [1,1,0,1]; bin rỗng trả None.
- Không đọc CSV Stroke, không dùng test cuối, không tạo kết quả thực nghiệm.

AI chạy **9 kiểm thử OK, 0.196 giây**: nghiệm tay Brier/PAVA nhiều khối;
ties/trọng số/hoán vị; score hằng/một lớp; biên 0/1 và bin rỗng; đối chiếu
Brier, calibration_curve, IsotonicRegression; tính đơn điệu trên score mới;
predict không đổi input/trạng thái; JSON roundtrip giữ dự đoán; dữ liệu sai,
chưa fit, failed-refit. Chỉ bộ test dùng sklearn tham chiếu, lõi chỉ NumPy.
Chưa chạy lại toàn bộ bộ kiểm thử cũ vì bước này thêm module độc lập, chưa
được app hoặc runner cũ import. Trí đã gửi ảnh chạy ví dụ tổng hợp và bộ
`test_calibration.py`: **9 kiểm thử OK, 0.030 giây**. Ảnh có phần kết thúc
ví dụ ghi rõ chưa nối ứng dụng, chưa chạy DA01-026 và chưa push GitHub.
Mã vẫn chỉ nằm trong bản làm việc trên nhánh local; chưa commit ở thời điểm
ghi nhận ảnh. Chờ Trí lưu commit cục bộ riêng, không push.

## Nguồn đã đối chiếu

- [Probability calibration — scikit-learn](https://scikit-learn.org/stable/modules/calibration.html):
  dữ liệu fit calibrator phải tách dữ liệu fit classifier, reliability và giới
  hạn diễn giải Brier/calibration, isotonic có thể tạo ties.
- [IsotonicRegression](https://scikit-learn.org/stable/modules/generated/sklearn.isotonic.IsotonicRegression.html):
  ánh xạ không giảm, sample weights, nội suy tuyến tính và out_of_bounds clip.
- [calibration_curve](https://scikit-learn.org/stable/modules/generated/sklearn.calibration.calibration_curve.html):
  mean probability/fraction positive theo bin, bin rỗng không có điểm đường cong.
- [brier_score_loss](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.brier_score_loss.html):
  bình phương sai số xác suất, quy ước binary scale_by_half=True trong đối chiếu.

Đã đối chiếu ngày 02/12/2026; không sao chép lõi thư viện. Chưa có thực nghiệm
hiệu chuẩn Stroke hoặc reliability diagram thật; phần đó thuộc DA01-026.
