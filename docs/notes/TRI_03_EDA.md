# Nhật ký khám phá dữ liệu — DA01-009

- Người thực hiện: Huỳnh Tâm Trí
- Ngày thực hiện: 29/11/2026
- Trạng thái: Đang thực hiện.

## 1. Phân bố nhãn stroke

Phạm vi: 4.088 hồ sơ thuộc tập phát triển.
Không dùng test cuối cho phân tích này.

Kết quả:

- Nhãn 0: 3.889 hồ sơ, khoảng 95,13%.
- Nhãn 1: 199 hồ sơ, khoảng 4,87%.

Nhận xét:
Dữ liệu mất cân bằng rõ rệt, lớp 1 ít hơn nhiều so với lớp 0.
Nếu luôn đoán lớp 0, accuracy vẫn khoảng 95,13%
nhưng recall của lớp 1 bằng 0.
Do đó cần xem PR-AUC, recall, precision và F1 khi đánh giá.

Đây là thống kê mô tả, chưa phải kết quả huấn luyện mô hình.

## 2. Minh chứng

- Đã chạy analysis.kham_pha và mở kiểm tra ảnh.
- Ảnh: results/eda/01_phan_bo_nhan.png
- Bảng số liệu: results/eda/01_phan_bo_nhan.csv
- Nguồn và phạm vi: results/eda/01_metadata.json
- Đã chạy test_kham_pha.py: 1 test, OK.

## 3. Phần tiếp theo

Vẽ histogram tuổi trên tập phát triển và phân tích phân bố.

## 4. Phân bố tuổi

Phạm vi: 4.088 hồ sơ thuộc tập phát triển.
Biểu đồ histogram dùng các khoảng rộng 5 năm.

Kết quả:

- Tuổi từ 0,08 đến 82 năm.
- Tuổi trung bình khoảng 43,30 năm.
- Trung vị tuổi là 45 năm.
- Khoảng giữa hai phân vị 25% và 75% là 26–61 năm.

Nhận xét:
Dữ liệu có dải tuổi rộng, gồm cả trẻ nhỏ và người cao tuổi.
Trong cách chia khoảng 5 năm hiện tại, khoảng 50–55 tuổi
có số hồ sơ cao nhất.

Biểu đồ mô tả phân bố tuổi của tất cả hồ sơ phát triển,
chưa cho biết tỷ lệ đột quỵ theo tuổi và không chứng minh
quan hệ nhân quả giữa tuổi và đột quỵ.

Minh chứng:

- results/eda/02_phan_bo_tuoi.png
- results/eda/02_phan_bo_tuoi.csv
- results/eda/02_metadata.json

## 5. BMI theo nhãn và dữ liệu thiếu

Phạm vi: 4.088 hồ sơ phát triển.
Dùng BMI gốc, chưa điền khuyết.

Kết quả:

- Lớp 0: 3.889 hồ sơ, thiếu BMI 124 mẫu, khoảng 3,19%.
- Lớp 1: 199 hồ sơ, thiếu BMI 30 mẫu, khoảng 15,08%.
- Trung vị BMI quan sát của lớp 0 là 28,1;
   của lớp 1 là 29,6.

Nhận xét:
Tỷ lệ thiếu BMI ở lớp 1 cao hơn lớp 0.
Nếu xóa mọi dòng thiếu BMI trong tập phát triển,
sẽ mất 30 trong 199 hồ sơ lớp 1.

Trung vị BMI quan sát của lớp 1 cao hơn,
nhưng hai phân bố chồng lấn đáng kể.
Chưa thể kết luận BMI đơn lẻ phân biệt tốt hai lớp
hoặc có quan hệ nhân quả với đột quỵ.

Các điểm ngoài râu boxplot không tự động là lỗi.
Không xóa hoặc cắt giá trị chỉ dựa vào biểu đồ.

Boxplot chỉ mô tả nhóm có BMI; tỷ lệ thiếu khác nhau
giữa hai lớp là giới hạn cần lưu ý khi diễn giải.

Minh chứng:

- results/eda/03_bmi_theo_nhan.png
- results/eda/03_bmi_thieu.png
- results/eda/03_bmi_theo_nhan.csv
- results/eda/03_metadata.json

## 6. Tuổi và đường huyết theo nhãn

Phạm vi: toàn bộ 4.088 hồ sơ phát triển.
Không lấy mẫu và không dịch chuyển tọa độ điểm.

Kết quả:

- Nhãn 0: trung vị tuổi 43; trung vị đường huyết 91,32.
- Nhãn 1: trung vị tuổi 70; trung vị đường huyết 107,26.

Nhận xét:
Trong tập phát triển, hồ sơ nhãn 1 có trung vị tuổi
và đường huyết cao hơn nhãn 0.

Tuy nhiên, hai lớp vẫn chồng lấn trên biểu đồ.
Chưa thể khẳng định chỉ hai đặc trưng này đủ phân loại tốt.
Biểu đồ không chứng minh quan hệ nhân quả.

Các điểm có thể che nhau do chồng lấn.
Không suy ra tỷ lệ đột quỵ chỉ bằng mật độ điểm nhìn thấy.

Đơn vị avg_glucose_level chưa được xác nhận từ nguồn,
nên chưa gán đơn vị hoặc ngưỡng lâm sàng.

Minh chứng:

- results/eda/04_tuoi_duong_huyet.png
- results/eda/04_tuoi_duong_huyet.csv
- results/eda/04_metadata.json

## 7. Heatmap tương quan

Phạm vi: tập phát triển.
Phương pháp: Pearson, tính trên từng cặp đủ dữ liệu.
Chưa điền BMI thiếu; không đưa id hoặc stroke vào ma trận.

Kết quả:

- Tuổi–BMI: r khoảng 0,324.
- Tuổi–tăng huyết áp: r khoảng 0,269.
- Tuổi–bệnh tim: r khoảng 0,263.
- Tuổi–đường huyết: r khoảng 0,235.
- Bệnh tim–BMI: r khoảng 0,031.

Nhận xét:
Trong các cặp biến đầu vào đang xét, tuổi–BMI có
tương quan tuyến tính lớn nhất về trị tuyệt đối,
nhưng chưa cho thấy quan hệ tuyến tính mạnh.

Các cặp có BMI dùng 3.934 hồ sơ quan sát được.
Số mẫu của từng cặp được lưu riêng để đối chiếu.

Tương quan không chứng minh quan hệ nhân quả.
Tương quan thấp không có nghĩa đặc trưng vô ích.
Ma trận này không đo quan hệ trực tiếp với stroke
và không thể thay thế đánh giá mô hình.

Minh chứng:

- results/eda/05_heatmap_tuong_quan.png
- results/eda/05_tuong_quan.csv
- results/eda/05_so_mau_tung_cap.csv
- results/eda/05_metadata.json

## 8. ECDF đường huyết theo nhãn

Phạm vi: tập phát triển.
Mỗi đường biểu diễn tỷ lệ tích lũy riêng trong một lớp.

Kết quả:

- Trung vị đường huyết lớp 0: 91,32.
- Trung vị đường huyết lớp 1: 107,26.
- Phân vị 75% lớp 0: 112,83.
- Phân vị 75% lớp 1: 200,605.

Nhận xét:
Trong dữ liệu phát triển, lớp 1 có trung vị đường huyết
và phân vị 75% cao hơn lớp 0.
Hai phân phối vẫn chồng lấn, không tách biệt hoàn toàn.

ECDF mô tả phân phối đường huyết trong từng lớp.
Không diễn giải trục phần trăm là xác suất đột quỵ
của một hồ sơ có mức đường huyết tương ứng.

Chưa xác nhận đơn vị đường huyết từ nguồn;
không tự áp dụng ngưỡng lâm sàng.

Minh chứng:

- results/eda/06_ecdf_duong_huyet.png
- results/eda/06_ecdf_duong_huyet.csv
- results/eda/06_tom_tat_duong_huyet.csv
- results/eda/06_metadata.json

## 9. Phân tích 5 cột phân loại

Phạm vi: 4.088 hồ sơ phát triển.
Tỷ lệ nhãn 1 được tính bằng số hồ sơ nhãn 1
chia tổng số hồ sơ trong từng nhóm.

### Giới tính — gender

- Female: 112/2.413 hồ sơ nhãn 1, khoảng 4,64%.
- Male: 87/1.674, khoảng 5,20%.
- Other: 0/1.

Other chỉ có một mẫu, không đủ để kết luận hiệu năng
hoặc nguy cơ của nhóm. Không diễn giải 0/1 là không có nguy cơ.

### Tình trạng kết hôn — ever_married

- No: 19/1.379, khoảng 1,38%.
- Yes: 180/2.709, khoảng 6,64%.

Đây là chênh lệch quan sát chưa điều chỉnh theo tuổi
và các yếu tố khác. Không kết luận kết hôn gây đột quỵ.

### Công việc — work_type

- Govt_job: 28/532, khoảng 5,26%.
- Never_worked: 0/14.
- Private: 119/2.332, khoảng 5,10%.
- Self-employed: 50/664, khoảng 7,53%.
- children: 2/546, khoảng 0,37%.

Các nhóm có quy mô và đặc điểm tuổi khác nhau.
Never_worked chỉ có 14 mẫu; tỷ lệ 0% không chứng minh
nhóm này không có nguy cơ.

### Khu vực cư trú — Residence_type

- Rural: 93/2.011, khoảng 4,62%.
- Urban: 106/2.077, khoảng 5,10%.

Hai tỷ lệ quan sát khá gần nhau.
Chưa có kiểm định hoặc phân tích điều chỉnh để kết luận
khác biệt có ý nghĩa.

### Tình trạng hút thuốc — smoking_status

- Unknown: 37/1.241, khoảng 2,98%.
- formerly smoked: 61/713, khoảng 8,56%.
- never smoked: 67/1.510, khoảng 4,44%.
- smokes: 34/624, khoảng 5,45%.

Unknown được giữ thành nhóm riêng.
Không coi Unknown là never smoked.

Không kết luận việc bỏ hút thuốc làm tăng nguy cơ từ
tỷ lệ của formerly smoked; các nhóm có thể khác nhau
về tuổi, bệnh nền và những yếu tố chưa được kiểm soát.

### Minh chứng và hỗ trợ

- 5 ảnh results/eda/07_*.png
- results/eda/07_phan_loai.csv
- results/eda/07_metadata.json
