# Bàn giao bộ tiền xử lý trung vị BMI — DA01-007

Bản đầu có AI hỗ trợ tạo mã và kiểm thử. Thành viên ghi nhận riêng lệnh đã
trực tiếp chạy; tài liệu này không xác nhận Luân đã nhận hoặc sử dụng mã.

## Hợp đồng đầu vào/đầu ra

```python
from data.tien_xu_ly import BoTienXuLy

bo = BoTienXuLy().fit(X_train)
Z_train = bo.transform(X_train)
Z_validation = bo.transform(X_validation)
feature_names = bo.feature_names_
```

- `X`: DataFrame đúng 10 đặc trưng theo `data.nap.DAC_TRUNG`, không có id/stroke.
- `y`: do bộ nạp trả riêng; không truyền vào tiền xử lý.
- Đầu ra: DataFrame 21 cột float, giữ index, cùng thứ tự cột giữa các tập.
- Có thể dùng `Z_train.to_numpy()` khi thuật toán NumPy cần ma trận.
- BMI: điền bằng trung vị train; toàn bộ BMI train thiếu thì báo lỗi.
- One-hot: schema từ từ điển đã khai báo, giữ riêng Other/Unknown; ngoài schema báo lỗi.
- Chuẩn hóa age/glucose/BMI bằng mean/std train, ddof=0; cột hằng dùng mẫu số 1.
- Giữ đủ one-hot nên có cột hằng/phụ thuộc tuyến tính; PCA/LDA phải xử lý hạng thiếu.
- Mỗi fold và mỗi phần fit trong quy trình tuning/calibration cần bộ tiền xử lý riêng.
- Chưa có các phương án BMI khác; đây chưa phải toàn bộ khảo sát BMI theo đề.

## Lưu/nạp

```python
from data.luu_tien_xu_ly import luu_bo_tien_xu_ly, nap_bo_tien_xu_ly

luu_bo_tien_xu_ly(bo, duong_dan, metadata={"source_sha256": hash_csv})
bo_da_nap, metadata = nap_bo_tien_xu_ly(duong_dan, source_sha256=hash_csv)
Z_validation = bo_da_nap.transform(X_validation)
```

Lưu cả trạng thái đã fit, tên cột, metadata và phiên bản thư viện.
Không fit lại sau khi nạp. Chỉ nạp hiện vật joblib tin cậy do nhóm tự tạo.
Hiện vật giữ thông tin dữ liệu khi học; kiểm tra hash mong đợi và đúng phiên bản.

## Kiểm tra trên dữ liệu thật

```powershell
.\.venv\Scripts\python.exe -X utf8 -m data.thu_tien_xu_ly
```

Chương trình dùng holdout đã lưu, tách 4.088 mẫu phát triển thành 3.270 train và
818 validation để kiểm tra kỹ thuật. Không biến đổi 1.022 test cuối.
Đây chưa phải 25 lượt đánh giá chéo, chưa có mô hình hoặc kết quả hiệu năng.

- Hiện vật demo: `data/processed/bo_tien_xu_ly_demo.joblib` (cục bộ, bị gitignore).
- Báo cáo: `results/preprocessing/kiem_tra_tien_xu_ly.json` (có thể commit).
- Kiểm tra cả train/validation có đầu ra giống hệt trước và sau lưu/nạp.
- Chạy lại sẽ tạo lại hiện vật demo và báo cáo này; không phải hiện vật triển khai cuối.
- Người clone tạo lại bằng lệnh trên; không cần commit bản nhị phân demo.

Không dùng một bộ fit sẵn trên cả tập phát triển cho mọi fold để báo CV;
mã thuật toán của Luân phải fit bộ mới trên phần train đúng của từng lượt.
