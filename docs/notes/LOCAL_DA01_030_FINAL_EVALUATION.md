# DA01-030 — Khóa cấu hình và đánh giá test cuối, bản cục bộ

## Cập nhật ngày 14/12/2026 — đã chấm xong test cuối

Trí đã cho phép chấm và tự chạy lệnh evaluate trên bản khóa, sau đó verify.
Kết quả: **1.022 hồ sơ, 50 nhãn dương**, primary `lda_1d`; không fit/tuning lại.
Ngày chuẩn bị bàn giao, AI chạy verify trên chính nhánh này: completed
evaluation verified from saved predictions; no refit or new model selection.
**10 tests** của `test_danh_gia_cuoi.py` đạt (5,236 giây), dùng fixture giả,
không phải chấm lại tập test thật. Các dòng “96 heldout rows” trong test
là dữ liệu giả ở thư mục tạm.

LDA: precision 0,1245, recall 0,6800, F1 0,2105, PR-AUC hình thang 0,1790,
AP 0,1854; TP=34, FP=239, TN=733, FN=16. Chi tiết tại
`results/final_holdout/LOCK_README.md`, `metrics.csv`, `evaluation.json`.
Lock SHA256 vẫn là `864aed39a658a24871666f31afb1b60d497552f905b1dd89bba5cbc5eac7403a`.

Yêu cầu mới của Trí cho phép đưa cả mã/khóa/kết quả 030 lên GitHub; thay
lựa chọn giữ cục bộ trước đó. Chưa push trong lúc chuẩn bị nhánh này.
Không tự ghi Luân đã bàn giao, không tự đóng Issue hoặc điền tiến độ giả.

## Nhật ký trước khi chấm — giữ nguyên để đối chiếu lịch sử

Những câu “chưa chấm/chưa push” phía dưới mô tả thời điểm cũ, không phải
trạng thái hiện tại. Kết quả hiện tại đã hoàn tất như phần cập nhật trên.

Ngày 2026-12-02, nhánh `local/da01-030-final-evaluation` kế thừa029
`7c45bd2`. Phân công kế hoạch thuộc Cao Minh Luân. Triển khai trong phiên
do Trí có AI hỗ trợ; chưa ghi nhận Luân bàn giao/review. Giữ local, chưa
push hoặc nghiệm thu/đóng Issue. **Hiện chỉ chuẩn bị khóa, chưa chấm test
cuối thật của bộ Stroke.**

## Phân tích nhiệm vụ

DA01-030 yêu cầu manifest cấu hình khóa và kết quả test cuối riêng. Tiêu
chí: chốt mọi quyết định trước mở test, không sửa ngưỡng theo test, phân
biệt CV mean/std với một lần chấm holdout. Vì vậy tách lệnh prepare/verify/
evaluate: prepare chỉ development; evaluate đòi đúng SHA khóa đã đọc.
Không nâng mean ngưỡng026 thành ngưỡng dùng chung hoặc thay model ứng dụng.

## Quy tắc đã ghi trước khi chấm test

1. Cùng CSV/split80–20 giữ riêng1022 test. Development4088 đã dùng cho
   nghiên cứu. Đọc CSV để kiểm tra hash/schema; trong prepare chỉ index
   development được đưa vào fit/transform/tuning/predict. Không báo nhãn,
   score hoặc độ đo holdout ở giai đoạn này.
2. Tiêu chí chính giữ PR-AUC hình thang của022; AP, F1, precision, recall
   và Brier báo riêng. Chọn primary trong họ Logistic NumPy balanced tự
   viết full/PCA/LDA (25cấu hình), theo mean25fold development; hòa trong
   1e-12 theo thứ tự cấu hình020. Đây là lựa chọn hậu nghiệm sau xem CV,
   không phải tiền đăng ký trước thí nghiệm hoặc chứng minh cấu hình thắng.
3. Baseline âm chỉ là đối chứng do endpoint PR-AUC score hằng. Khóa thêm
   full balanced và PCA fixed-k có meanPR lớn nhất (hòa ưu tiên k nhỏ).
   Các baseline sklearn/RF khác giữ trong báo cáo development, không đổi
   họ mô hình nghiên cứu chính chỉ vì một độ đo phụ đẹp hơn.
4. Từ development đã có: primary=LDA1; PCA đối chứng=k13. Định sẵn4cấu
   hình gồm always_negative/weighted_lr_full/pca_k13/lda_1d. Không chọn lại
   primary hoặc đối chứng sau khi xem test.
5. Chọn L2 riêng từng classifier bằng StratifiedKFold3, shuffle/seed20262027,
   grid.01/.1/1, meanPR hình thang, hòa1e-12 ưu tiên ứng viên đứng trước.
   Tiền xử lý/phép chiếu chỉ fit inner train; refit trên toàn development
   sau khi chọn. Tol1e-7/max_iter20000, balanced, LDA ridge1e-6 giữ như020.
6. BMI trung vị phần fit, schema one-hot/chuẩn hóa gốc21chiều; ngưỡng .5,
   không PAVA và không chọn tỷ số chi phí. Nghiên cứu026 còn thiết kế khác,
   ít ca calibration, đánh đổiAP/recall/cost; không tự đưa vào final policy.

## Hiện vật chuẩn bị thật

`experiments/danh_gia_cuoi.py` dùng đúng lớp/hàm gốc, không sửa thuật toán
lịch sử. Bằng chứng022/028 và nguồn của chúng được kiểm tra hash trước khi
chọn. Tuning/refit chỉ development4088 cho kết quả L2full=.1, PCA13=.1,
LDA1=.01. Baseline không có L2. Save/load kiểm tra score development khớp
chính xác; hash trạng thái mô hình dùng biểu diễn sau deserialize để tránh
khác cấu trúc Python khi pickle mà không khác dự đoán.

Thư mục `results/final_holdout/` hiện có:

- `lock.json`: policy, inner splits/tuning, tham số thực, indices,
  source/code/model/version hashes; n_test_used_at_lock=0.
- `LOCK.sha256`: digest khóa; `LOCK_README.md`: bản đọc và bảng cấu hình.
- `model.joblib`: bộ tiền xử lý/projection/classifier đã fit development,
  kiểm tra byte hash trước deserialize. Không phải gói app đang phục vụ.
- `unit_tests.log`: log kiểm tra trong phiên AI; không phải log Trí tự chạy.

SHA khóa hiện tại:

```text
864aed39a658a24871666f31afb1b60d497552f905b1dd89bba5cbc5eac7403a
```

Mã nguồn được hash sau chuẩn hóa CRLF→LF, mọi byte khác phải giữ nguyên.
Input/hiện vật/model giữ byte hash gốc. Thay mã/dữ liệu/version thì verify
từ chối; không xóa khóa để che thay đổi. Chuẩn bị lại khóa mới chỉ được
cân nhắc trước khi chấm test và phải ghi lý do/lịch sử thay đổi.

## Cơ chế đánh giá cuối đã chuẩn bị

evaluate cần --lock-sha256 đúng, kiểm tra nguồn/version/code/model trước
deserialize. Ghi `evaluation_started.json` độc quyền trước khi lấy/transform
test; stage này không gọi fit. Đã hoàn tất thì chỉ verify/reuse dự đoán cũ.
Nếu có marker mà chưa hoàn tất, dừng để kiểm tra nguyên nhân, không tự
retry/refit/đổi cấu hình. Chưa có marker của bộ Stroke ở phiên chuẩn bị.

Khi thực sự đánh giá sẽ xuất metrics.csv, predictions.csv và evaluation.json
riêng, gắn SHA khóa. Kiểm tra lại chỉ số/nhãn/ngưỡng và tính lại metrics từ
predictions đã lưu; JSON phải khớp CSV. Một kết quả holdout không gắn ±std
CV và không dùng để chọn primary mới. Sau khi xem test, các đổi thuật toán,
ngưỡng hoặc tích hợp khác phải được ghi là hậu kiểm, không gọi lại holdout
này là chưa từng xem. Không tự thay gói inference của ứng dụng.

## Kiểm thử bằng dữ liệu giả

10 kiểm thử đạt: chọn theo key, không để baseline endpoint thắng; từ chối
summary thiếu/trùng/NaN/sai số fold; prepare không fit/transform test;
đổi đặc trưng và nhãn holdout không đổi fitted state hoặc tuning; evaluate
cần hash đúng; không gọi fit ở chấm cuối; kết quả hoàn tất chỉ verify;
model/lock/code/version/input hoặc kết quả bị sửa bị từ chối; lần chấm lỗi
có marker không tự retry. Các lần “96 heldout rows” trong test là fixture
480mẫu, **không phải1022test Stroke**; tệp fixture trong thư mục tạm.

Toàn bộ unittest trong phiên AI: **219 tests OK, 60.518s**; log tại
`results/final_holdout/unit_tests.log`. Lệnh verify trên khóa thật đạt;
hash lock/model khớp, không có evaluation_started.json hoặc evaluation.json
cho bộ Stroke. Chưa có kết quả kiểm tra do Trí gửi cho030.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p test_danh_gia_cuoi.py -v
.\.venv\Scripts\python.exe -X utf8 -m experiments.danh_gia_cuoi prepare
.\.venv\Scripts\python.exe -X utf8 -m experiments.danh_gia_cuoi verify
```

prepare khi đã có khóa hợp lệ chỉ verify, không refit. verify ở đây chưa
đánh giá holdout vì evaluation.json chưa tồn tại. Chưa có xác nhận Trí
đọc quy tắc khóa hoặc chạy kiểm tra030; chưa chạy evaluate thật.

## Quyết định thời điểm chấm test

Trí đã yêu cầu hướng dẫn **lưu commit bản khóa hiện tại, chưa chấm test
cuối**, sau khi được giải thích mục đích holdout. Tiếp tục giữ1022mẫu
chưa chấm; chưa thực hiện evaluate hoặc đánh dấu030 hoàn tất. Trí sẽ tự
stage/commit phần chuẩn bị khóa; bản này giữ local, không push. Lựa chọn
thời điểm chấm sẽ xét lại sau khi so sánh/tích hợp phần Luân nếu có.

Trí đã nói sẽ nhận code Luân để so sánh/tích hợp sau. Vì test chỉ có ý
nghĩa cho quy trình đã khóa, cần quyết định **chấm bản local hiện tại** hay
**giữ test chưa chấm đến khi tích hợp Luân**. Chuẩn bị mã/khóa có thể làm
trước; không lấy sự im lặng làm lựa chọn chấm test. Đây là điểm quyết định
về phạm vi bản đánh giá theo Acceptance Criteria030, không phải yêu cầu
push hoặc chuyển quyền nghiệm thu.

Đường dẫn tiêu chí: [DA01-030](../issues/DA01-030.md), “Chốt mọi quyết định
trước mở test; không dùng test để sửa ngưỡng”. Trí cần xem khóa cụ thể rồi
mới chọn thời điểm chấm. Chưa đưa lệnh evaluate thật vào hướng dẫn thao
tác hiện tại để tránh bấm nhầm; CLI đã có cơ chế hash cho bước sau.
