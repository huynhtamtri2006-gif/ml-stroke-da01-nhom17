# DA01-021 — Khảo sát BMI và màn So sánh

Phụ trách: Huỳnh Tâm Trí. AI hỗ trợ mã, kiểm thử và tài liệu. Chưa nghiệm thu.

## Phân tích nhiệm vụ

Đầu vào đã có 29 cấu hình x 25 fold từ DA01-020 và kết quả phân cụm DA01-019.
DA01-021 cần khảo sát cách xử lý BMI thiếu, báo rõ số mẫu/ca dương bị loại,
tổng hợp mean/std và xây màn So sánh đọc hiện vật có sẵn, không huấn luyện trong
request, có CSV export. Bảng/biểu đồ phải thể hiện biến thiên giữa các fold.

Đã đối chiếu PDF `07_Danh_sach_de_tai.pdf` (trang 13 và 16): đoạn đầu nêu
bỏ dòng / điền trung vị / điền theo nhóm tuổi, đoạn sau yêu cầu bảng bốn phương án.
Theo kế hoạch đã ghi trong `docs/REQUIREMENT_COVERAGE.md`, phương án thứ tư
là trung vị kèm cờ thiếu. Không thêm KNN hoặc thay cách điền nhóm tuổi.

## Bước 1 — Bộ tiền xử lý bốn phương án

`data/bmi.py` bổ sung các lớp riêng, không sửa tiền xử lý hoặc kết quả đã khóa
của DA01-020:

| ID | Phương án | Số đặc trưng sau mã hóa |
|---|---|---:|
| drop_rows | Lọc mẫu BMI thiếu, giữ X/y/chỉ số đồng bộ | 21 |
| median | Điền trung vị BMI từ train | 21 |
| age_group | Trung vị BMI theo nhóm tuổi từ train, fallback trung vị train | 21 |
| median_indicator | Trung vị train + cờ bmi_missing trước điền, không chuẩn hóa cờ | 22 |

Nhóm tuổi đặt trước: [0,18), [18,40), [40,60), [60,+inf). Không chọn mốc bằng
evaluation hoặc nhãn stroke. Nhóm không có BMI quan sát dùng trung vị toàn train,
kèm số lượng quan sát từng nhóm để ghi metadata. Không nhận y để điền BMI.
Nhóm tuổi là lựa chọn triển khai định trước, không khẳng định đây là nhóm lâm sàng.

`drop_rows` không âm thầm bỏ dòng trong transform. Runner phải lấy mask qua
`mat_na_giu_mau`, lọc X/y/indices rồi fit/transform. Nếu còn BMI thiếu, báo lỗi.
Các phương án khác không đổi số dòng hoặc index; đầu vào được copy và thống kê
train giữ nguyên khi transform. Fit thất bại xóa trạng thái đã học.

AI chạy ví dụ tổng hợp: median train=35; điền theo nhóm tuổi cho các tuổi
12/30/45/75 được BMI 20/30/40/50. Đây không phải kết quả CSV Stroke.
AI chạy sáu kiểm thử `test_bmi.py`: OK; nghiệm tay/biên tuổi/fallback, median
khớp hoàn toàn chuỗi cũ, indicator 22 cột, mask/drop rõ ràng, bảo toàn input và
trạng thái train, dữ liệu sai/refit lỗi. Trí đã trực tiếp chạy ví dụ và sáu kiểm
thử BMI: OK, 0.128 giây (ảnh terminal). Chưa phải kết quả khảo sát CSV Stroke.

## Thiết kế phép so tiếp theo

- Dùng cùng 25 outer fold, chỉ fit thống kê BMI/PCA/model trong train tương ứng.
- Bảng chính đánh giá tất cả phương án trên cùng các mẫu outer evaluation có BMI
  quan sát được. Báo đủ kích thước trước/sau lọc và số ca dương bị loại, không
  diễn giải hiệu năng trên subset này là hiệu năng toàn quần thể.
- Với ba phương án điền, báo thêm toàn evaluation trong bảng riêng, cùng phạm vi
  mẫu để so giữa ba phương án. Không gộp với cách bỏ dòng trên một quần thể khác.
- Inner tuning chỉ trong outer train, phải áp dụng phép lọc/điền đúng trong từng
  inner split. Không dùng evaluation chọn cách xử lý hoặc ngưỡng.
- Khảo sát Logistic balanced đầy đủ và sau PCA giữ >=90% phương sai để đo ảnh
  hưởng đến phương sai/số chiều và kết quả phân lớp.

## Bước 2 — Runner khảo sát BMI

`experiments/khao_sat_bmi.py` có tám cấu hình: bốn phương án BMI x hai chuỗi
full/PCA90. Bảng chính `observed_bmi_common` chấm cùng chỉ số evaluation có BMI
quan sát; bảng bổ sung `all_evaluation` chỉ có ba cách điền. Có 8+6=14 nhóm
metrics/cohort mỗi fold, cần 350 dòng cho 25 fold mới complete=true.

L2 chọn từ 0.01/0.1/1 bằng mean inner PR-AUC hình thang trên cùng inner
validation có BMI quan sát cho cả bốn phương án. Ba inner split phân tầng từ
outer train gốc; `drop_rows` lọc inner train trong split, các cách điền fit riêng
trên inner train tương ứng. Lựa chọn chung cohort giúp so cùng quần thể, nhưng
không phải tối ưu trực tiếp cho nhóm BMI thiếu. Kết quả bổ sung toàn evaluation
dùng cùng L2 đã chọn, không chọn lại bằng evaluation.

PCA chỉ fit train tương ứng, k90 có thể khác theo phương án/inner/outer fold;
indicator tăng số chiều đầu vào từ 21 lên 22. Metadata có trung vị BMI/nhóm tuổi,
số quan sát từng nhóm, rank PCA, k80/90/95 và tỷ lệ phương sai train. Không có
PCA hoặc mô hình nào fit trên evaluation. Chưa hiệu chuẩn, ngưỡng 0.5 cố định.

Counts riêng gồm số train/evaluation gốc, số được dùng/bị loại và ca dương tương
ứng. Không diễn giải đánh giá observed-only là hiệu năng toàn quần thể; không
gộp hai cohort vào cùng mean/std. Chênh lệch cỡ mẫu train là một phần tác động
của phương án bỏ dòng, không phải phép so chỉ riêng công thức điền BMI.

Runner khóa nguồn/bộ chia/cấu hình/phiên bản/mã bằng identity SHA-256; ghi checkpoint
JSON/CSV theo fold. Khi resume, kiểm tra hash và tính lại metrics từ score,
chỉ số cohort và số mẫu. Fold thiếu mẫu dương để tính PR-AUC sẽ báo lỗi, không
ghi 0 giả hoặc bỏ fold âm thầm. Không sửa mã/kết quả DA01-020 đã khóa.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m experiments.khao_sat_bmi --so-fold 1
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_khao_sat_bmi.py" -v
```

Kết quả tại `results/bmi_cv/`: fold_metrics.csv, run.json, identity.json và
folds/rXX_fYY.json/csv. Sau kiểm tra bước đầu, dùng `--so-fold 25` chạy tiếp.

AI chạy thử r01_f01: đủ 14 nhóm metrics/cohort (14/350 dòng), test cuối 0.
Drop_rows giữ 3145/3270 mẫu train và 134/159 ca dương (loại 125 mẫu/25 ca dương).
Cohort evaluation chung dùng 789/818 mẫu và 35/40 dương (loại 29 mẫu/5 ca dương).
Bảng bổ sung của ba cách điền giữ đủ evaluation. Cả bốn cách có k90=9 ở fold
này; không suy ra k giống nhau trên mọi fold hoặc phương án.

AI chạy năm kiểm thử `test_khao_sat_bmi.py`: OK; cohort chung khớp cùng mẫu,
counts đầy đủ, 21/22 đặc trưng, đúng 14 nhóm; spy xác nhận đủ 16 lần fit tiền xử
lý chỉ trên inner/outer train (sau lọc khi drop_rows); đổi evaluation/test không
đổi tuning/thống kê train; checkpoint resume không fit lại; hash/identity sai bị
chặn và nguồn không bị sửa. Trí đã chạy năm kiểm thử runner: OK, 52.799 giây
(ảnh terminal), và chạy đủ BMI 25 fold: 350/350 dòng, complete=true, test cuối 0.

## Bước 3 — Tổng hợp và màn So sánh

AI đọc lại đủ 25 checkpoint BMI và tính lại metrics từ score, nhãn và cohort:
hợp lệ, không huấn luyện lại. `analysis/so_sanh.py` tiếp tục kiểm tra cả 25
checkpoint DA01-020 và BMI trước khi tổng hợp; so bảng nguồn với checkpoint,
kiểm tra hash nguồn/bộ chia/signature và đủ 25 cặp config/fold, không bỏ fold.
Không sửa hoặc ghi đè kết quả hai runner, chỉ ghi `results/comparison/`.

Ba bảng riêng: full_cv (29 cấu hình, 725 dòng), bmi_common (8 cấu hình, 200
dòng), bmi_all (6 cấu hình, 150 dòng). Mỗi cấu hình có 25 fold; mean và sample
std ddof=1, không phải SE/CI. Có năm độ đo: PR-AUC hình thang, AP, Precision,
Recall, F1; 15 biểu đồ mean ± std; 6 CSV tổng hợp/từng fold; JSON provenance và
hash các hiện vật. Không xếp hạng thắng/thua, chưa Wilcoxon (DA01-022).

Quan sát counts của toàn 25 fold: drop_rows loại 113–131 mẫu train, gồm 21–27
ca dương; cohort chung loại 23–41 mẫu evaluation, gồm 3–9 ca dương. K90 outer
train đều là 9 ở bộ kết quả này, không phải giả định đặt trước. Indicator có
22 cột, các cách khác 21. Phương sai train giữ lại ở k90 được báo min/max riêng.

`/so-sanh` có bộ chọn ba phạm vi/năm độ đo, bảng mean/std, biểu đồ tĩnh đã lưu,
counts trước/sau lọc và số dương bị loại, số chiều, k90/phương sai train; CSV
tổng hợp và từng fold theo phạm vi. Thời gian full chỉ tuning + mô hình cuối +
chấm điểm, loại trừ cache tiền xử lý/phép chiếu dùng chung; BMI chưa đo riêng
thời gian từng cấu hình, không điền 0 giả. Chưa hiệu chuẩn, ngưỡng .5 cố định.

API kiểm tra schema/hash nguồn/holdout/CV/kết quả nguồn và số fold/cohort.
Request chỉ đọc JSON/CSV/PNG, không gọi runner hoặc fit. Whitelist chặn đường
dẫn tùy ý, file tải đối chiếu SHA-256; sai/thiếu báo 503. UI có loading, timeout,
thông báo tải hình lỗi, thử lại; ẩn dữ liệu cũ khi tải thất bại. Nav năm màn
hoạt động; Ngưỡng cảnh báo chưa triển khai.

AI chạy `test_so_sanh.py` (3): OK, gồm nghiệm tay mean/std, chặn thiếu/trùng fold
và trộn cohort, kiểm tra score/checkpoint thật rồi sinh hiện vật với fit bị
chặn, nguồn không đổi. `test_api_so_sanh.py` (4): OK, kiểm tra dữ liệu/export
đúng SHA, không fit/runner, sai schema/cohort/nguồn/fold/NaN bị chặn, file
sửa/thiếu/ngoài whitelist, nav và tài nguyên. AI xem PNG BMI: nhãn, trục và
thanh sai số rõ; chưa có công cụ kiểm tra bố cục trình duyệt ở phiên này.

AI chạy toàn bộ `python -X utf8 -m unittest discover -s tests -v`:
**151 kiểm thử OK, 60.735 giây**. Đây là lần chạy của AI; chưa ghi nhận Trí
chạy lại bộ 151 test.

Trí gửi ảnh trình duyệt: màn mặc định hiển thị 29 cấu hình/725 dòng; nhóm BMI
toàn evaluation hiển thị 6 cấu hình/150 dòng, đổi sang F1 có biểu đồ và bảng
mean/std đủ sáu hàng. Ảnh desktop có bảng số mẫu và thanh cuộn ngang.
Ở chế độ responsive rộng 768px, BMI chung hiển thị 8 cấu hình/200 dòng;
biểu đồ F1 nằm trong khung, bảng hiệu năng và counts đủ tám cấu hình có thanh
cuộn ngang. Counts drop_rows: loại 113–131 train (21–27 dương), evaluation
chung dùng 777–795 mẫu. Thời gian BMI ghi “Chưa ghi riêng”, không điền 0.
Trí cho biết đã tải hai CSV; chưa xác nhận số dòng trong bản tải xuống.
Ảnh Network sau thử lỗi mạng có request so-sanh failed rồi request API 200 và
bmi_common_f1.png 200, dữ liệu hiện trở lại ở 768px: xác nhận phục hồi tải lại.
Không có ảnh trạng thái UI lúc lỗi nên chưa xác nhận trực tiếp thông báo lỗi/
ẩn bảng cũ trên trình duyệt. Không coi ảnh desktop là xác nhận chính xác viewport 1920.

## Phần còn lại

Kiểm tra diff/commit/PR để Trí quyết định nghiệm thu. Minh chứng còn giới hạn:
chưa đếm bản CSV tải xuống, chưa có ảnh UI lúc offline hoặc viewport chính xác
1920; API/export đã qua kiểm thử. Chưa có kết luận phương án tốt nhất.
Không sửa tên các tài liệu lịch sử ở bước này.
