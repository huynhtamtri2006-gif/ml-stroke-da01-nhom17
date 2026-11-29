# analysis

EDA hiện thực hiện từng bước trong `kham_pha.py`, chỉ lấy tập phát triển
theo bản chia đã lưu và kiểm tra hash CSV. Chưa phân tích test cuối.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m analysis.kham_pha
```

Hiện tạo 6 loại biểu đồ, kèm bảng CSV và metadata tại `results/eda/`:

1. Cột phân bố nhãn và tỷ lệ BMI thiếu.
2. Histogram tuổi.
3. Boxplot BMI theo nhãn, chỉ dùng giá trị quan sát.
4. Scatter tuổi/đường huyết.
5. Heatmap tương quan Pearson, kèm số mẫu từng cặp.
6. ECDF đường huyết theo nhãn, chuẩn hóa riêng trong từng lớp.

Đây là thống kê dữ liệu thật, không phải hiệu năng mô hình.
Đã bổ sung hình số mẫu và tỷ lệ nhãn 1 trong từng nhóm cho 5 cột phân loại,
lưu theo tên `07_*.png`, bảng tổng hợp `07_phan_loai.csv` và metadata.
Nhóm không có mẫu được ghi rõ, tỷ lệ để thiếu thay vì gán 0%.
Vẫn cần đọc nhận xét và rà soát nhiệm vụ; chưa tự xác nhận DA01-009 hoàn thành.

AI hỗ trợ tạo mã; mỗi thành viên ghi nhận riêng kết quả trực tiếp chạy và nhận xét.

## Phân cụm PCA — DA01-019

```powershell
.\.venv\Scripts\python.exe -X utf8 -m analysis.phan_cum
```

`phan_cum.py` chỉ fit tiền xử lý/PCA/K-means trên train demo. PCA giữ >=90%
phương sai; chọn số cụm 2..6 bằng silhouette mẫu train cố định, không dùng stroke
hoặc validation chọn cụm. Validation chỉ predict cluster. Nhãn stroke chỉ thống kê
sau khi khóa mô hình. Chi tiết, bảng cụm và các hình đã lưu tại `results/phan_cum/`.
Đây là mô tả dữ liệu, không phải mô hình dự đoán hoặc kết quả test cuối.
