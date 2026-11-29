# Hiện vật màn Giảm chiều — DA01-017

Sinh lại từ thư mục gốc dự án:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m analysis.ve_hinh
```

Chuỗi tiền xử lý/PCA/LDA được fit lại xác định trên train demo 3.270 mẫu;
validation 818 mẫu chỉ transform. Không sử dụng test cuối. Đây là một lượt chia
demo trong development, không phải dữ liệu 25-fold CV hoặc hiệu năng phân loại.
Chạy lại cập nhật các hiện vật sinh ra trong thư mục này.

| File | Nội dung |
|---|---|
| giam_chieu.json | Schema v1, hash nguồn/holdout, chỉ số train/validation, phương sai và hệ số hướng PCA/LDA |
| toa_do_pca.csv | Tọa độ PC1/PC2 thật, vị trí CSV, subset và nhãn của 4.088 mẫu |
| toa_do_lda.csv | Tọa độ LD1 thật, vị trí CSV, subset và nhãn của 4.088 mẫu |
| phuong_sai_pca.png | Phương sai từng PC và tích lũy trên train |
| pca_pc1_pc2.png | Phân bố PC1–PC2 riêng train/validation |
| he_so_pca.png | Hệ số vector riêng đơn vị của PC1 và PC2 trên 21 đặc trưng sau tiền xử lý |
| phan_bo_lda.png | Histogram LD1, tỷ lệ trong từng lớp, riêng train/validation |

## Hình đã lưu

![Phương sai PCA](phuong_sai_pca.png)
![PC1–PC2](pca_pc1_pc2.png)
![Hệ số PCA](he_so_pca.png)
![Phân bố LDA](phan_bo_lda.png)

Phương sai không phải độ chính xác. Hệ số hướng PCA không phải feature importance
hay hệ số tương quan với PC. Nhãn chỉ tô màu sau khi fit PCA; LDA dùng nhãn train.
Các điểm PC1–PC2 giữ nguyên khi đổi số chiều k giữ lại (k >= 2).
LD1 không phải xác suất. Khoảng histogram dùng chung chỉ phục vụ vẽ, không dùng
để học mô hình, chọn ridge hoặc ngưỡng dự đoán.

Chưa có kết quả so sánh mô hình phân loại PCA/LDA, không suy ra kết luận tốt nhất
từ mức chồng lấp của các điểm. JSON/CSV/PNG được lưu trên đĩa, không mất khi tắt terminal.
