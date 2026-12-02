# Minh chứng giao diện DA01-027 — chờ kiểm tra thực tế

Chưa có ảnh DA01-027 được lưu trong thư mục này. Không dùng ảnh mockup làm
minh chứng ứng dụng đã chạy. Các ảnh chat DA01-021/023 là phiên bản trước.

Chạy `python -m app.chuan_bi`, khởi động lại Uvicorn, mở các trang từ cùng
máy chủ. Kiểm tra cả bề rộng1920 và768. Lưu ảnh thật vào đây theo mẫu
`01-tong-quan-1920.png`, `01-tong-quan-768.png`, tương tự màn02…06.

| Màn | Thao tác cần xác nhận | Trạng thái |
|---|---|---|
| 01 Tổng quan | Kiểm kê, thiếu BMI, 5 mẫu đủ đặc trưng/nhãn, sơ đồ quy trình/câu hỏi | Đã có ảnh khung hẹp câu hỏi/quy trình và thẻ thống kê; chưa có ảnh bảng5 mẫu bản027 |
| 02 Dự đoán | Điền ví dụ, chọn cả5 mô hình, so P(0)/P(1)/nhãn/ms; đổi BMI thiếu và giá trị25, input không hợp lệ | Đã có ảnh chat đủ5 mô hình, BMI thiếu/25 và bảng khung hẹp sau bước768; còn input sai |
| 03 Huấn luyện | Start mặc định, xem bảng2 lớp/nhật ký; bấm ô FP/FN; thử Stop khi tác vụ còn chạy | Đã có ảnh hội tụ, bảng2 lớp, nhật ký, FP/FN và bảng khung hẹp theo bước768; còn Stop |
| 04 Giảm chiều | Kéo k2/9/21, vạch phương sai và điểm k trên PR-AUC đổi; PC1–PC2 không di chuyển giả; chọn hồ sơ/đổi train-validation | Đã có ảnh PCA/PR-AUC k9, phương sai k2 và chọn điểm trong khung hẹp sau bước768; còn k21 và dòng xác nhận số điểm/phạm vi |
| 05 So sánh | Chuyển 29/8/6 cấu hình; BMI có/không mẫu thiếu và số ca dương bị loại; sắp xếp theo F1; đọc Brier/reliability; tỷ số chi phí5/20/100; tải CSV đúng | Đã có ảnh biểu đồ, tỷ số5/100, sort F1, khung hẹp/cuộn ngang; Trí xác nhận2 CSV tải được; ảnh API So sánh lỗi rồi phục hồi200 |
| 06 Ngưỡng | Thử0/.5/1, FP/FN/số cảnh báo; chọn cùng hồ sơ ở2 hình; thêm/xóa hồ sơ BMI thiếu không đổi n818 của ma trận | Đã có ảnh khung hẹp ngưỡng0.5,4thẻ và2hình có điểm chọn; các thao tác0/1/thêm điểm có ảnh ở DA01-023 trước đó |

Thử lỗi bằng cách dừng máy chủ rồi bấm Tải lại tại màn đang kiểm tra: có
thông báo trong trang, không hiện số liệu nghiên cứu cũ như vừa tải thành
công. Chạy lại máy chủ và thử lại phải phục hồi. Không xóa dữ liệu/kết quả
để mô phỏng lỗi trên phiên làm việc chính.

Trí gửi ba ảnh màn Dự đoán bản027 trong chat: đã nạp5 mô hình, train3270 /
validation818 / test0; ví dụ nữ49 tuổi, BMI thiếu. P(lớp1) hiển thị baseline0,
NumPy0.409634, sklearn0.409634, PCA9=0.418399, LDA1=0.424927; cả5 nhãn0 ở
ngưỡng0.5. Bảng có đủ P(0), P(1), nhãn và thời gian. Đây là giá trị đã làm
tròn trên ảnh, không chứng minh hai thuật toán khớp tuyệt đối. Chưa biết
viewport chính xác; chưa lưu các ảnh chat thành PNG trong thư mục repo.

Ảnh tiếp theo sau hướng dẫn nhập BMI25 cho thấy P(lớp1): baseline0,
NumPy/sklearn0.413029, PCA9=0.422674, LDA1=0.430568; cả5 nhãn0. Ảnh chỉ
chụp bảng kết quả, không chụp lại ô BMI; ghi nhận theo chuỗi thao tác của Trí.

Trí gửi hai ảnh kết quả Huấn luyện: TN573/FP205/FN9/TP31. Bấm FP hiển thị
nhãn thật0/dự đoán1, báo nhầm205; bấm FN hiển thị nhãn thật1/dự đoán0,
bỏ sót9. Mép ảnh có hàng lớp1 với precision0.131356/recall0.775/F1=0.224638,
support40; chưa thấy trọn bảng hai lớp hoặc nhật ký loss trong các ảnh này.

Ảnh tiếp theo đã có toàn bộ bảng hai lớp và nhật ký loss: hội tụ, train3270 /
validation818, test0,21 đặc trưng, loss0.693147→0.545572. Lớp0 hiển thị
precision0.984536/recall0.736504/F1=0.842647/support778; lớp1 hiển thị
precision0.131356/recall0.775/F1=0.224638/support40. Nhật ký đang mở, thấy
các bước342…353 với loss làm tròn0.545572. Chưa có ảnh thao tác Stop.

Trí gửi ảnh Giảm chiều: biểu đồ PCA có điểm được chọn với viền đen; lớp0
hình tròn xanh/lớp1 tam giác nâu. Đồ thị Logistic balanced sau PCA có mean±
sample std qua25fold, vạch đứng và điểm nhấn tại k9. Ảnh không chụp bộ chọn
phạm vi/số điểm hoặc phương sai, nên chưa xác nhận Train/Validation hay k2/21.

Trí gửi hai ảnh bảng chi phí tại tỷ số5 và100. Full/PAVA: mean ngưỡng
0.272992→0.020117; mean cost0.237474→0.774533; mean recall0.286564→0.952744.
Thanh trượt và con số tỷ số đều hiển thị, các dòng bảng đã đổi tương ứng.
Không so hai cost như cùng một hàm mục tiêu vì tỷ số phạt FN đã thay đổi.
Đây là trung bình25 chính sách theo fold, không phải một ngưỡng triển khai.

Ảnh tiếp theo xác nhận đồ thị Brier và PR-AUC trước/sau PAVA tải được, có
nhãn trục/chú giải; ảnh reliability có đủ PCA k2/12/21 và chú thích về gộp
outer evaluation lặp. Không suy ra PAVA tốt hơn ở mọi bin hoặc mọi cấu hình.

Trí gửi ảnh bảng với tùy chọn độ đo cao→thấp. Các hàng đang thấy có F1
RF0.2532, LDA0.2406, PCA12=0.2321, sau đó0.2315, phù hợp sắp xếp F1 giảm
dần. Ảnh không bao gồm phần cuối bảng hoặc bộ chọn độ đo phía trên.

Trí gửi bốn ảnh sau hướng dẫn đặt768px: Brier/PR-AUC xếp một cột, hình
reliability và bảng đều tải. Bảng hiệu năng/chi phí giữ trong vùng cuộn,
các cột bên phải chưa hiện trong ảnh; chưa có ảnh sau kéo ngang. Hình
reliability co nhỏ nên bổ sung liên kết mở PNG gốc ở tab mới, không đổi số liệu.
Thanh công cụ kích thước không nằm trong ảnh; ghi nhận theo chuỗi thao tác.

Ảnh tiếp theo của So sánh cho thấy đã kéo ngang sang phải, đọc được ngưỡng,
cost và recall ở tỷ số100. Ảnh sau của Dự đoán theo bước768 hiển thị trọn
5 hàng và các cột P(0)/P(1)/nhãn/ms; phần chú thích xuống dòng trong khung.
Các giá trị P(1) khớp ví dụ BMI thiếu đã ghi trước (ở độ chính xác hiển thị).

Trí gửi ảnh Giảm chiều khung hẹp: k2/21, phương sai train45.76%, train3270×2,
validation818×2, hạng16/21; vạch và điểm chọn tại k2 trên đường tích lũy.
Ảnh PCA có dòng1033 nhãn0, PC1=-0.444/PC2=0.193 và viền chọn. Ảnh không
chụp bộ chọn phạm vi hoặc dòng số điểm, nên chưa xác nhận thao tác Train.

Trí gửi ảnh Tổng quan theo bước768: điều hướng6màn, câu hỏi/quy trình xuống
dòng trong khung; thẻ2×2 hiển thị5110 hồ sơ,12cột,249 nhãn1 (4.87%), BMI
thiếu201 (3.93%). Ảnh Huấn luyện khung hẹp có bảng hai lớp đủ cột, support
778/40, train3270/validation818/test0 và loss0.693147→0.545572.

Trí gửi ảnh Ngưỡng sau bước768: ngưỡng0.5,precision0.131356,recall0.775,
F1=0.224638,236cảnh báo. Thẻ xếp2×2; PCA và LDA xếp dọc, có điểm viền đen
được chọn; PC2 đã xoay nhãn không đè tick. Ảnh lần này không chứa ma trận.
Như vậy có ảnh chat khung hẹp của cả6màn theo chuỗi thao tác768; không khẳng
định đã có đủ filePNG trong repo hoặc mọi tương tác đều được kiểm tra.

Trí xác nhận hai file CSV hiệu chuẩn và tổng hợp96tỷ số chi phí tải được.
Ảnh DevTools tiếp theo hiển thị Responsive768×642, fetch`so-sanh` failed rồi
200, hình PNG200 và trang báo đã tải đủ25fold. Đây là minh chứng phục hồi
API So sánh; chưa thấy riêng request`nghien-cuu` trong ảnh. Chưa mở kiểm tra
nội dung hai file tải trên máy người dùng, không ghi đã xác nhận số dòng.

Nếu tác vụ demo hoàn tất quá nhanh trước Stop, không ghi rằng đã kiểm tra
dừng trực tiếp. Kiểm thử worker có test dừng chủ động riêng; minh chứng trình
duyệt ghi đúng thao tác thực sự làm được.

Ghi ngày, người kiểm tra, kích thước, thao tác, kết quả thật và tên ảnh. Ba
người ngoài nhóm theo yêu cầu UX07b chưa được mời/ghi nhận trong phiên này;
chỉ điền phản hồi sau khi họ dùng thật và đồng ý ghi nhận.
