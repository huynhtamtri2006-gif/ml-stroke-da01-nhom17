# Kết quả EDA — DA01-009

Phạm vi: **4.088 hồ sơ phát triển**, gồm 3.889 nhãn 0 và 199 nhãn 1.
Không dùng 1.022 hồ sơ test cuối cho các phân tích này.
Đây là thống kê mô tả, chưa phải hiệu năng mô hình hoặc kết quả thực nghiệm CV.

## Sáu loại biểu đồ

| Loại | Kết quả | Phần giải thích |
|---|---|---|
| Cột | [Phân bố nhãn](01_phan_bo_nhan.png) | Số lượng và tỷ lệ mỗi lớp |
| Histogram | [Tuổi](02_phan_bo_tuoi.png) | Khoảng rộng 5 năm, đường trung vị |
| Boxplot | [BMI theo nhãn](03_bmi_theo_nhan.png) | BMI quan sát, không điền khuyết |
| Scatter | [Tuổi và đường huyết](04_tuoi_duong_huyet.png) | Màu và ký hiệu phân biệt nhãn |
| Heatmap | [Tương quan Pearson](05_heatmap_tuong_quan.png) | Không chứa id/nhãn; tính từng cặp đủ dữ liệu |
| ECDF | [Đường huyết theo nhãn](06_ecdf_duong_huyet.png) | Tỷ lệ tích lũy riêng trong mỗi lớp |

Biểu đồ bổ sung: [tỷ lệ BMI thiếu](03_bmi_thieu.png).

## Năm cột phân loại

- [Giới tính](07_gender.png).
- [Tình trạng kết hôn](07_ever_married.png).
- [Công việc](07_work_type.png).
- [Khu vực cư trú](07_Residence_type.png).
- [Hút thuốc](07_smoking_status.png).

Mỗi ảnh gồm số mẫu và tỷ lệ nhãn 1 trong từng nhóm.
Mẫu số là tổng mẫu của nhóm, không phải tổng tập phát triển.
Không kết luận nguy cơ hoặc hiệu năng từ một nhóm rất ít mẫu.
Không diễn giải tỷ lệ nhóm như quan hệ nhân quả đã được điều chỉnh.

## Tái tạo và kiểm tra

Từ thư mục gốc dự án, trong môi trường đã cài các thư viện cần thiết:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m analysis.kham_pha
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_kham_pha.py" -v
```

Chương trình đọc bản chia holdout đã lưu và kiểm tra hash CSV.
Chạy lại ghi lại các ảnh/bảng EDA từ dữ liệu đó.
Các CSV lưu số liệu; 7 file metadata ghi phạm vi, hash và phương pháp tính.
Ảnh lưu cục bộ, không mất khi đóng Terminal.

## Giới hạn và minh chứng

- BMI thiếu được báo riêng; boxplot chỉ mô tả nhóm có BMI.
- Điểm ngoài râu không tự là lỗi; không tự xóa dòng hoặc cắt giá trị.
- Đơn vị đường huyết chưa được xác nhận từ nguồn; không áp dụng ngưỡng lâm sàng.
- Tương quan tuyến tính thấp không đồng nghĩa đặc trưng vô ích.
- ECDF không phải xác suất stroke tại một mức đường huyết.
- [Nhật ký nhận xét của Trí](../../docs/notes/TRI_03_EDA.md).
- AI hỗ trợ mã, kiểm thử, định dạng và bản nháp nhận xét; Trí ghi nhận việc trực tiếp thực hiện.
- Chưa tự đánh dấu Done hoặc xác nhận Luân review; Trí quyết định nghiệm thu.
