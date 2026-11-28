\# Rà soát dữ liệu DA01-005



\- Người thực hiện: Huỳnh Tâm Trí

\- Ngày thực hiện: 28/11/2026

\- Trạng thái: Đang rà soát.



\## 1. Nguồn dữ liệu



\- Nguồn: https://www.kaggle.com/datasets/fedesoriano/stroke-prediction-dataset

\- Tên file: `healthcare-dataset-stroke-data.csv`; 316971 bytes.

\- Thông tin bản quyền: Data files © Original Authors.

\- SHA-256: 644d473b05d2797006bd94865e4f8bb057f0c721617911613c82c8fcfc707420

\- Tham chiếu: data/PROVENANCE.md



\## 2. Kết quả đã trực tiếp kiểm tra



\- Số dòng: 5.110.

\- Số cột: 12.

\- stroke = 0: 4.861.

\- stroke = 1: 249.

\- BMI thiếu: 201.

\- Kiểm thử công cụ kiểm kê: 4 tests, OK.



\## 3. Các đặc điểm cần chú ý



\- Tỷ lệ lớp stroke = 1: khoảng 4,87%.

\- Số BMI thiếu trong lớp 0: 161.

\- Số BMI thiếu trong lớp 1: 40.

\- Số dòng trùng toàn bộ: 0.

\- Số dòng trùng khi bỏ id: 0.

\- Số id trùng: 0.

\- Số mẫu smoking\_status = Unknown: 1.544.

\- Số mẫu gender = Other: 1.



Nguồn: data/inventory/inventory.md.

Đây là thống kê mô tả toàn CSV, chưa phải kết quả mô hình.



\## 4. Câu hỏi phân tích



1\. Nếu bỏ mọi dòng thiếu BMI thì mất bao nhiêu mẫu lớp 1?



Theo báo cáo kiểm kê, có 201 hồ sơ thiếu BMI:

\- 161 hồ sơ thuộc lớp stroke = 0.

\- 40 hồ sơ thuộc lớp stroke = 1.



Nếu xóa tất cả các dòng thiếu BMI:

\- Tổng số hồ sơ giảm từ 5.110 xuống 4.909.

\- Số hồ sơ lớp 0 giảm từ 4.861 xuống 4.700.

\- Số hồ sơ lớp 1 giảm từ 249 xuống 209.



Tỷ lệ mẫu bị mất trong từng lớp:

\- Lớp 0: 161 / 4.861 × 100 ≈ 3,31%.

\- Lớp 1: 40 / 249 × 100 ≈ 16,06%.



Như vậy, xóa các dòng thiếu BMI làm mất khoảng 16,06%

số hồ sơ có nhãn đột quỵ, dù chỉ xóa khoảng 3,93%

tổng số hồ sơ.



2\. Vì sao cần thận trọng khi xóa các dòng này?



Thứ nhất, lớp đột quỵ vốn ít mẫu: chỉ có 249 hồ sơ.

Mất thêm 40 hồ sơ làm giảm dữ liệu để mô hình học

và để đánh giá khả năng phát hiện lớp này.



Thứ hai, tỷ lệ thiếu BMI khác nhau giữa hai lớp:

khoảng 16,06% ở lớp 1 và 3,31% ở lớp 0.

Việc xóa dòng tác động mạnh hơn đến lớp đột quỵ.



Sau khi xóa, tỷ lệ lớp 1 giảm từ khoảng 4,87%

xuống 209 / 4.909 × 100 ≈ 4,26%.

Do đó, thao tác này làm thay đổi thành phần dữ liệu.



Thứ ba, nhóm hồ sơ có BMI đầy đủ có thể khác nhóm

thiếu BMI ở những đặc điểm khác. Chỉ giữ hồ sơ đầy đủ

có thể gây sai lệch lựa chọn mẫu.



Các số liệu hiện có cho thấy thiếu BMI có tỷ lệ khác nhau

giữa hai lớp, nhưng chưa đủ để kết luận nguyên nhân thiếu

hoặc cơ chế thiếu dữ liệu.



Hướng xử lý dự kiến:

\- Không tự động xóa tất cả dòng thiếu BMI.

\- Giữ nguyên CSV gốc.

\- Thử phương án điền khuyết bằng thống kê từ train,

&#x20; chẳng hạn trung vị.

\- Có thể bổ sung biến đánh dấu BMI bị thiếu.

\- Đối chiếu các phương án bằng cùng giao thức đánh giá.



Chưa thể khẳng định điền khuyết tốt hơn xóa dòng

trước khi thực nghiệm. Nếu so sánh, cần làm rõ tập mẫu

được đánh giá để tránh so sánh trên các tập khác nhau.



3\. Vì sao không đổi Unknown thành never smoked?



Hai giá trị có ý nghĩa khác nhau:

\- Unknown: chưa biết tình trạng hút thuốc.

\- never smoked: đã ghi nhận là chưa từng hút thuốc.



Đổi Unknown thành never smoked đồng nghĩa tự gán

một thông tin mà dữ liệu không xác nhận.



Trong CSV:

\- Unknown có 1.544 hồ sơ, khoảng 30,22% tổng dữ liệu.

\- never smoked có 1.892 hồ sơ.



Nếu gộp hai nhóm, never smoked sẽ thành 3.436 hồ sơ.

Tuy nhiên, nhóm không có bằng chứng rằng 1.544 hồ sơ

Unknown thực sự là người chưa từng hút thuốc.



Việc gộp có thể làm sai ý nghĩa đặc trưng, thay đổi phân bố

và làm mất thông tin về tình trạng chưa được ghi nhận.



Phương án ban đầu là giữ Unknown thành một mức riêng

khi mã hóa biến phân loại.



Unknown là một giá trị được ghi trong cột, không phải

ô trống trong kiểm kê. Tuy nhiên, về ý nghĩa, nó vẫn thể hiện

thông tin hút thuốc chưa được xác định.



4\. Nhóm Other có đủ mẫu để kết luận hiệu năng riêng không?



Không. Trong cột gender:

\- Female: 2.994 hồ sơ.

\- Male: 2.115 hồ sơ.

\- Other: 1 hồ sơ.



Một hồ sơ không đủ để đánh giá hiệu năng ổn định

hoặc khái quát kết quả cho toàn bộ nhóm Other.



Nếu chỉ đánh giá trên một hồ sơ, một dự đoán đúng hoặc sai

cũng có thể làm accuracy của nhóm thành 100% hoặc 0%.

Những con số đó không chứng minh mô hình hoạt động tốt

hay kém trên nhóm này.



Nhóm này cũng không có đủ mẫu để ước lượng đáng tin cậy

khả năng phát hiện cả hai lớp stroke trong riêng nhóm Other.



Hướng xử lý:

\- Không tự đổi Other thành Male hoặc Female.

\- Không tự xóa hồ sơ chỉ vì nhóm này ít mẫu.

\- Ghi rõ đây là mức rất hiếm.

\- Thống nhất cách mã hóa và xử lý mức phân loại chưa xuất hiện

&#x20; trong train, bảo đảm không lỗi khi transform.

\- Không kết luận hiệu năng hoặc tính công bằng riêng cho nhóm

&#x20; Other từ một hồ sơ.



Khi chia dữ liệu, phân tầng theo nhãn stroke theo giao thức;

không yêu cầu nhóm Other phải xuất hiện trong mọi fold

vì nhóm này chỉ có một mẫu.



\## 5. Nguyên tắc xử lý dự kiến



\- Giữ nguyên CSV gốc.

\- Loại id khỏi đầu vào, tách stroke thành nhãn.

\- Không tự gộp Unknown vào never smoked.

\- Các thống kê dùng để điền khuyết và chuẩn hóa

&#x20; phải học từ phần train tương ứng.

\- Chốt giao thức với Luân trước khi triển khai tiền xử lý.



\## 6. Minh chứng



\- Bổ sung link commit/PR sau khi tạo.

\- Trí trực tiếp đối chiếu số liệu và viết nhận xét.

