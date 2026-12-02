# Quy định bàn giao mô hình cho API dự đoán

Ngày soạn: 29/11/2026. Trí phụ trách tích hợp; AI hỗ trợ bản đầu.
Quy ước ban đầu đã được triển khai cho gói Logistic demo tại `models/luu_mo_hinh.py`.
Phép chiếu và hiệu chuẩn vẫn là phần sắp triển khai; HTTP 200 đã nối gói demo.
Chưa có xác nhận Luân đã đọc hoặc thực hiện theo tài liệu này.

## Bổ sung DA01-025 cục bộ (02/12/2026)

Schema 1 và gói Logistic demo bên dưới vẫn giữ nguyên hợp đồng, chưa hiệu
chuẩn. Bản trên nhánh local bổ sung schema 2 riêng để kiểm tra tích hợp bằng
dữ liệu tổng hợp; phụ thuộc PAVA của DA01-024 đang giữ cục bộ, chưa bàn giao.

`models/goi_tich_hop.py` lưu/nạp original BoTienXuLy, LogisticNumpy, tùy chọn
PCANumpy/LDANumpy và PAVACalibrator trong joblib cục bộ tin cậy. Manifest kiểm
tra versions, source/holdout/bundle hash, input/transformed feature order, số
chiều, class labels, trạng thái fit, cấu hình projection/calibration và bốn
vai trò chỉ số trong `roles.json`. Model-fit/calibration/threshold-validation/
evaluation không chồng nhau, phủ đúng development, không có test cuối. Kiểm
tra nguồn/hash/roles trước giải tuần tự hóa; không nhận file upload từ request.

Scope schema 2 hiện chỉ nhận `synthetic_integration_check_not_stroke_performance`,
model_id `local_synthetic_integration`, ngưỡng .5 cố định để kiểm thử. Không
coi gói này là classifier đã đánh giá trên Stroke hoặc thay app mặc định.
Các test chặn các phương thức fit/nạp lại trong request, đối chiếu roundtrip,
kiểm tra worker cancel/error/timeout không sửa gói đang phục vụ.

API dùng chung `models.inference.du_doan_goi` gọi transform/predict của các
thành phần đã fit. Metadata `calibration=pava` chỉ khi có PAVA đúng trạng thái;
không ghi “chưa hiệu chuẩn” cho output PAVA. Màn Dự đoán phân biệt hai trạng
thái này. Driver kiểm tra API tạm trong bộ nhớ, không nối gói giả vào app chính.

Hiện vật màn Ngưỡng là hợp đồng riêng: metadata schema 2, JSON tham số mô hình/
hai phép chiếu, CSV score/tọa độ và joblib BoTienXuLy gốc. Không copy công thức
preprocessing trong app. Bộ tiền xử lý chỉ nạp từ thư mục nhóm kiểm soát sau
kiểm tra versions/hash/phân hoạch; không xuất joblib qua API tải file.

## Trạng thái hiện tại

- Đã có schema `app/dau_vao.py`, form `/du-doan` và `POST /api/du-doan`.
- Hồ sơ sai trả 422; hồ sơ hợp lệ trả 200 khi nạp được gói, nếu không thì 503.
- Đã bổ sung Logistic NumPy, đối chiếu tổng hợp và huấn luyện demo trên train CSV Stroke.
- Có bộ lưu/nạp gói demo; AI kiểm tra xác suất trên 818 mẫu validation giống hệt
  trước/sau lưu. API nạp một lần khi khởi tạo app, không fit/nạp lại trong request.
- Chưa nghiệm thu đủ DA01-013. Không dùng kết quả minh họa làm dự đoán thật.

## Đầu vào và chuỗi dự đoán

API nhận đúng 10 trường theo thứ tự `data.nap.DAC_TRUNG`:

```text
gender, age, hypertension, heart_disease, ever_married,
work_type, Residence_type, avg_glucose_level, bmi, smoking_status
```

Không nhận `id` hoặc `stroke`. Các nhóm phân loại giữ đúng chữ hoa/thường như
schema. `bmi` luôn phải có trong JSON; dùng `null` nếu thiếu. Chuỗi rỗng không
phải BMI thiếu. `Unknown` là nhóm hút thuốc riêng.

Tuổi, đường huyết và BMI không thiếu phải hữu hạn, không âm; tuổi có thể là số
thập phân. Đây là kiểm tra cấu trúc đầu vào, chưa phải xác nhận giá trị nằm trong
phạm vi mô hình đã học. Không tự cắt giá trị về min/max của CSV.

Chuỗi inference dự kiến:

```text
JSON → HoSoDuDoan → DataFrame 1×10
     → preprocessor.transform → phép chiếu đã fit (nếu có)
     → model.predict_proba → hiệu chuẩn đã fit (nếu có)
     → xác suất lớp 1 → so với threshold đã lưu → nhãn
```

Chỉ dùng `transform` và dự đoán trong request. Không fit, tính lại trung vị,
chuẩn hóa hoặc chọn ngưỡng từ hồ sơ đang nhập. Bộ tiền xử lý hiện tại tạo 21 cột;
mỗi gói phải lưu thứ tự cột thực tế và kiểm tra khớp với mô hình.

## Gói hiện vật dự kiến

Vị trí cục bộ: `app/models/logistic_demo/`, gồm `manifest.json`, `bundle.joblib`
và `train_indices.json`. Chạy `python -m models.luu_mo_hinh` để tái tạo.
Thư mục hiện vật đã được bỏ qua bởi Git; mã nguồn và hướng dẫn tái tạo phải có
trong repo và gói nộp. Chỉ nạp joblib do nhóm tạo và kiểm soát; không nhận file
mô hình người dùng tải lên.

`bundle.joblib` là dictionary có các khóa:

| Khóa | Nội dung cần bàn giao |
|---|---|
| `preprocessor` | Đối tượng đã fit; có `transform` và `feature_names_` |
| `projection` | Đối tượng đã fit có `transform`, hoặc `None` nếu không giảm chiều |
| `model` | Đối tượng đã fit có `predict_proba` và `classes_` |
| `calibrator` | `None` cho bản chưa hiệu chuẩn; giao diện hiệu chuẩn phải bổ sung trước tích hợp |

Quy ước ban đầu cho `model.predict_proba(X)` là ma trận `(n, 2)` với
`classes_ = [0, 1]`. Cột thứ hai là xác suất lớp 1. Nếu Logistic tự viết trả vector
`(n,)`, phần tích hợp cần adapter chuyển rõ ràng sang `[1-p, p]`; không đổi ý nghĩa
đầu ra ngầm. Xác suất phải hữu hạn, trong `[0, 1]`, tổng mỗi dòng gần 1.

Manifest phải có:

| Trường | Ý nghĩa |
|---|---|
| `schema_version` | Số nguyên `1` cho quy ước đầu tiên |
| `model_id`, `created_at_utc`, `code_commit` | Định danh và nguồn mã tái tạo |
| `bundle_sha256` | Hash của bundle; tính sau khi lưu |
| `source_sha256`, `holdout_manifest_sha256` | Truy về CSV và bản chia thật |
| `training_scope`, `training_indices_sha256` | Phạm vi và hash danh sách chỉ số train có lưu kèm để kiểm tra |
| `input_features`, `transformed_features` | Tên và thứ tự cột gốc, sau tiền xử lý |
| `projection`, `n_model_features` | Không giảm chiều/PCA/LDA, cấu hình và số chiều vào mô hình |
| `class_labels`, `positive_class` | `[0, 1]` và `1` |
| `threshold`, `threshold_source` | Ngưỡng trong `[0, 1]` và cách chọn trên train/validation |
| `calibration` | Ban đầu `none`; không ghi đã hiệu chuẩn nếu chưa thực hiện |
| `versions` | Python, NumPy, pandas, scikit-learn, joblib thực sự dùng |

Định dạng hash danh sách train cần được bộ đóng gói và loader dùng chung, không
tự triển khai khác nhau. Bản hiện tại dùng JSON UTF-8, separators `,` và `:`,
không chèn khoảng trắng, giữ thứ tự chỉ số, thêm một newline cuối. Hash tính trên
byte file lưu kèm. Python và thư viện phải khớp chính xác phiên bản trong manifest;
khác phiên bản thì tái tạo gói bằng mã nguồn trong môi trường đích.
`code_dirty` ghi rõ có thay đổi chưa commit; `code_commit` một mình không đại diện
cho các thay đổi đó. Khi đóng gói bản nộp cần commit mã và tái tạo gói.
Metadata và hash là kiểm tra nhất quán, không chứng minh
được mô hình đã huấn luyện đúng; cần đối chiếu mã, chỉ số train và kiểm thử.

Không dùng test cuối để fit tiền xử lý, chọn siêu tham số, hiệu chuẩn hoặc chọn
ngưỡng. Hiện vật fit từ lượt kiểm tra tiền xử lý không phải mô hình dự đoán.
Mô hình demo chỉ fit trên tập phát triển phải được ghi rõ phạm vi, không ghi là
kết quả đánh giá test cuối.

## Nạp và xử lý lỗi dự kiến

Loader dùng đường dẫn cấu hình cục bộ cố định, không nhận đường dẫn từ request.
Trước khi phục vụ: kiểm tra manifest/schema/hash bundle, phiên bản môi trường,
cột đầu vào/đầu ra và trạng thái fit. Thiếu hoặc sai hiện vật phải để dịch vụ dự
đoán ở trạng thái chưa sẵn sàng, không thay bằng mô hình hoặc xác suất giả.

| HTTP | Hành vi |
|---|---|
| 422 | Hồ sơ không hợp lệ; chỉ trường sai |
| 503 | Chưa nạp được gói mô hình hợp lệ; không trả xác suất/nhãn |
| 200 | Inference thật bằng gói demo hợp lệ, kèm phạm vi và giới hạn |

Hợp đồng 200 có `model_id`, `probability_class_1`, `threshold`, `label`,
`calibration`, `elapsed_ms`, `scope`, `warnings`.
Quy tắc nhãn: xác suất `>= threshold` là 1, còn lại 0. `elapsed_ms` đo chuỗi
biến đổi/dự đoán trên máy chủ, không bao gồm độ trễ mạng hoặc toàn bộ HTTP.
Frontend hiển thị xác suất chưa hiệu chuẩn và thông báo giới hạn, xóa kết quả
khi người dùng sửa hồ sơ. Cần khởi động lại máy chủ sau khi thay gói mô hình.

## Điều kiện nghiệm thu tích hợp

- [ ] Luân bàn giao Logistic đã kiểm tra và cách tái tạo; Trí review thực tế.
- [x] Có bộ đóng gói và loader demo, manifest chứa giá trị thật, kiểm tra hash/phiên bản.
- [x] AI kiểm tra lưu/nạp cho xác suất giống hệt trên validation; Trí cần trực tiếp chạy xác nhận.
- [x] AI kiểm thử hồ sơ BMI thiếu/có giá trị qua API khớp gọi trực tiếp cùng chuỗi inference.
- [x] AI kiểm thử request không gọi fit/nạp lại và không thay đổi trạng thái đối tượng đã fit.
- [ ] Kiểm tra xác suất, cột lớp 1, trường hợp đúng ngưỡng và lỗi hiện vật.
- [ ] Form hiển thị kết quả thật, thời gian và lỗi rõ; Trí kiểm tra/nghiệm thu.

Các mục chưa đánh dấu là việc còn lại, không phải kết quả đã đạt.
