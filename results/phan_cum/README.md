# DA01-019 — Phân cụm mô tả trên PCA

```powershell
.\.venv\Scripts\python.exe -X utf8 -m analysis.phan_cum
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_phan_cum.py" -v
```

Dùng lại chỉ số train/validation demo đã lưu trong `results/pca/pca_demo.json`:
3.270 train, 818 validation; giữ riêng toàn bộ test cuối. Kiểm tra hash CSV,
holdout và bản chia demo trước khi chạy. Không ghi đè nguồn. Chạy lại cập nhật
các hiện vật sinh ra trong thư mục này, không phải lưu lịch sử mọi lần chạy.

## Cách chọn cụm

Tiền xử lý và PCA chỉ fit train. Giữ tối thiểu 90% phương sai train theo quy tắc
đặt trước: thực tế 9 chiều, khoảng 92,01%. Không whitening. Fit K-means trong
không gian này, thử số cụm 2..6 với seed 20262027, k-means++, n_init=20,
max_iter=500, tol=1e-4. Chọn silhouette lớn nhất trên cùng 1.000 mẫu train
lấy cố định, hòa trong 1e-12 chọn ít cụm hơn. Ứng viên thiếu cụm, chạm giới hạn
vòng lặp hoặc không tính được silhouette bị loại. Validation chỉ được gán vào
tâm cụm đã học; không dùng để chọn số cụm.

Nhãn stroke không đi vào hàm fit/chọn cụm. Bản chia demo ban đầu có phân tầng
nhãn; giữ nguyên bản chia đó. Chỉ sau khi khóa PCA/K-means mới thống kê stroke.

| Số cụm | Silhouette mẫu train |
|---:|---:|
| 2 | 0.225678 |
| 3 | 0.244640 |
| 4 | 0.213078 |
| 5 | 0.194118 |
| 6 | 0.187954 |

Chọn **3 cụm** trong tập ứng viên này. Silhouette là độ đo hình học, không phải
độ chính xác dự đoán stroke; không khẳng định đây là số nhóm bệnh nhân tối ưu.

## Bảng mô tả sau khi khóa cụm

| Subset | Cụm | Số mẫu | Stroke=1 | Tỷ lệ quan sát |
|---|---:|---:|---:|---:|
| Train | 0 | 1931 | 97 | 5,02% |
| Train | 1 | 881 | 2 | 0,23% |
| Train | 2 | 458 | 60 | 13,10% |
| Validation | 0 | 500 | 23 | 4,60% |
| Validation | 1 | 226 | 1 | 0,44% |
| Validation | 2 | 92 | 16 | 17,39% |

Trên train, trung vị tuổi lần lượt là 51/15/61 cho cụm 0/1/2;
trung vị glucose 87,15/89,03/208,305; trung vị BMI quan sát 29,6/21,8/32,2.
Trung vị mô tả được tính trên giá trị gốc quan sát, BMI thiếu được đếm riêng.
Chi tiết nhóm phân loại (gồm smoking Unknown) trong `ho_so_danh_muc.csv`.
Không suy ra đơn vị glucose chưa được xác nhận, quan hệ nhân quả hoặc xác suất
cho người mới. Cụm 2 có tỷ lệ stroke quan sát cao hơn trong lượt chia này;
không gắn tên cụm nguy cơ cao/thấp. Cụm 1 chỉ có 2 ca dương train và 1 ca
validation; tỷ lệ nhạy với từng mẫu. Mã cụm tùy ý, có thể hoán vị khi chạy khác.

## Hiện vật

- `phan_cum.json`: cấu hình, versions, hash ba nguồn, chỉ số, hệ số PCA, tâm cụm,
  mẫu chấm silhouette và kết quả ứng viên.
- `gan_cum.csv`: vị trí CSV, subset, cluster, stroke, PC1/PC2 của 4.088 mẫu.
- `ho_so_cum.csv`: số mẫu, ca dương, tỷ lệ, trung vị và số BMI thiếu theo subset/cụm.
- `ho_so_danh_muc.csv`: số lượng/tỷ lệ nhóm phân loại trong từng subset/cụm.
- `chon_so_cum.csv`: silhouette, inertia, số vòng lặp và tính hợp lệ từng ứng viên.

![Chọn số cụm](chon_so_cum.png)
![Các cụm chiếu PC1–PC2](cum_pc1_pc2.png)

K-means fit trong 9 chiều; hình chỉ hiển thị hai PC đầu, có thể thấy các cụm
chồng lấp khi chiếu xuống 2D. Kết quả phụ thuộc tiền xử lý, tỷ trọng one-hot/số
liên tục, mức phương sai PCA và tập số cụm thử. Chưa kiểm tra độ ổn định qua
bootstrap/seed hoặc so thuật toán khác; đây không phải kết quả CV/test cuối.

Tham khảo chính thức: [KMeans](https://scikit-learn.org/stable/modules/generated/sklearn.cluster.KMeans.html),
[silhouette_score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.silhouette_score.html).
