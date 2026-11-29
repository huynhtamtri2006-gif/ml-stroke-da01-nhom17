# Phương sai PCA trên train demo

Tái tạo: `python -m models.thu_pca` từ gốc dự án trong môi trường đã cài thư viện.

Fit tiền xử lý và PCA chỉ trên 3270 mẫu train trong development; 818 mẫu
validation chỉ transform. Không sử dụng 1022 mẫu test cuối. Seed/bản chia/hash
và chỉ số train/validation nằm trong `pca_demo.json`.

| Mốc phương sai | k tối thiểu | Phương sai tích lũy thực tế |
|---|---:|---:|
| 80% | 6 | 80.60% |
| 90% | 9 | 92.01% |
| 95% | 11 | 96.93% |

![Phương sai PCA trên train demo](phuong_sai_pca.png)

- `phuong_sai_pca.csv`: phương sai riêng và tích lũy của 21 thành phần.
- `huong_pca.csv`: hệ số các hướng trong không gian đặc trưng sau tiền xử lý.
- `pca_demo.json`: nguồn dữ liệu, cấu hình, chỉ số và các mốc k.

Hạng train sau centering là 16; có chiều phương sai 0 hoặc gần 0 do phụ thuộc
tuyến tính/cột hằng. Hướng có thể đổi dấu, nhóm trị riêng bằng nhau có thể đổi cơ
sở mà vẫn đúng. Phương sai phụ thuộc quy ước chuẩn hóa: ở đây chỉ age, glucose,
BMI được chuẩn hóa theo bộ tiền xử lý hiện có, cột nhị phân/one-hot giữ nguyên.

Đây là khảo sát phương sai của một lượt train, chưa phải kết quả phân loại,
không chứng minh PCA cải thiện Logistic. Chưa chạy CV 25 fold hoặc test cuối.
