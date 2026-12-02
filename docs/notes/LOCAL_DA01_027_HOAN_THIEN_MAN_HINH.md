# DA01-027 — Hoàn thiện chức năng sáu màn hình, bản cục bộ

Ngày 2026-12-02. Phụ trách Trí, triển khai trong phiên có AI hỗ trợ. Nhánh
`local/da01-027-complete-screens` kế thừa 024–026 chưa push. Chưa commit/push
phần027, chưa nghiệm thu trình duyệt/đóng Issue.

## Phân tích nhiệm vụ

Đối chiếu DA01-027, các wireframe đã có và Phần III07b: cần hộp chọn ít nhất
baseline/tự viết/sklearn/giảm chiều, so cùng hồ sơ; worker có tiến độ/dừng,
ma trận/bảng độ đo/nhật ký; PCA tương tác và hiệu năng theo k; bảng sắp xếp,
sai số, CSV; màn riêng DA01 có hai hình chiếu và ngưỡng; mọi số nghiên cứu
truy về results, dưới5000 điểm web, không giấu thay đổi cohort BMI.

Phát hiện: trước027 có đủ6 trang nhưng chỉ một mô hình ở Dự đoán, chưa có
độ đo theo lớp/nhật ký ở Huấn luyện, Giảm chiều dùng ảnh tĩnh, So sánh chưa
đọc nghiên cứu026 và chưa sắp xếp bảng.

## Thay đổi

1. `models/ung_dung.py`: chuẩn bị offline5 gói dùng cùng model-fit demo3270,
   validation818; BoTienXuLy gốc, Logistic balanced L2=.1, PCA9/LDA1 gốc;
   baseline/sklearn qua các hàm baseline đã đối chiếu. Tất cả chưa hiệu chuẩn,
   ngưỡng .5 cố định. Gói joblib chỉ ở thư mục ignored `app/models`.
   Kiểm tra hash/versions/train-validation không overlap/test trước unpickle.
   Metadata/counts/metrics validation lưu `results/app/model_demo.json`.
2. API`/api/doi-chieu-mo-hinh`: chọn1…5 mô hình, xác suất cả2 lớp, nhãn/ms,
   đầu vào chung. Chỉ inference trên đối tượng nạp1lần khi tạo app; không
   fit/reload trong request hoặc thay bundle Logistic cũ. Input sai422,
   thiếu/sai model/output503, không trả số giả. Nguồn JSON tải qua `/nguon`.
3. Tổng quan thêm câu hỏi nghiên cứu/quy trình. Huấn luyện giữ worker cũ và
   giới hạn1job/5000train/25giây hợp tác; thêm history tối đa100 cập nhật loss,
   bảng precision/recall/F1/support2lớp từ ma trận và các ô đếm giải thích được.
4. PCA: SVG cục bộ, chọn hồ sơ bằng click/Enter, ký hiệu tròn/tam giác phân
   biệt nhãn, viền đen chọn. API tọa độ kiểm tra hash/chỉ số/finite và giới
   hạn4999 điểm bằng lấy mẫu seed khi cần. Dữ liệu thật3270train/818val không
   cần lấy mẫu. Phương sai và đường PR-AUC CV có vạch k/giá trị tương ứng;
   PC1–PC2 giữ nguyên đúng toán khi k≥2; hệ số PCA vẫn đọc tham số thật.
5. So sánh giữ ba cohort29/8/6, đồ thị BMI và đếm mẫu/dương loại. Bảng sắp xếp
   theo tên hoặc độ đo đang chọn, không đổi thứ tự đồ thị thành xếp hạng thắng.
   Thêm Brier/PR-AUC/reliability3k và cost của026, tỷ số nguyên5…100.
   Mỗi yêu cầu chỉ gửi44 dòng cost cho tỷ số đang xem, không gửi1,6triệu dự đoán.
   Giao thức026 được ghi riêng với DA01-020; không dùng mean ngưỡng25fold làm
   ngưỡng chung trên màn Ngưỡng demo.
6. `analysis/tong_hop_ung_dung.py` xuất report/CSV/hình từ results; manifest
   hash report, provenance hash nguồn; API chỉ đọc, kiểm tra cùng CSV/bản chia
   với app, whitelist tải file. Thay/thiếu hiện vật trả503, cho thử lại.
7. `app/chuan_bi.py`, `README_APP.md`:3 lệnh chạy; tái tạo bundle bỏ qua Git,
   không chạy lại fullCV trong lúc mở trang. CSS/JS/SVG cục bộ, xử lý loading/
   lỗi/retry, số cũ ẩn khi tải lại nghiên cứu. Tài nguyên không lấy từ CDN.

Không sửa các thuật toán hoặc source có fingerprint của các thí nghiệm
DA01-020/021/026. Không sửa score/tọa độ demo cũ hay ngưỡng đang phục vụ.
Không triển khai Wilcoxon DA01-022 trong nhiệm vụ này; giao diện vẫn nói chưa
có kiểm định. Không huấn luyện calibration Stroke mới hoặc mở test cuối.

## Kiểm tra thật trong phiên

- Chuẩn bị5 mô hình trên dữ liệu thật: train3270/val818, test0; mọi dự đoán
  validation trước/sau save-load giữ nguyên từng số.
- 8 test mới OK1.124giây: cùng hồ sơ5model/BMI thiếu, không fit/load khi HTTP,
  input/selection lỗi, outputNaN, nguồn roles/hash bị sửa, cost query đúng
  bảng, nghiên cứu thiếu/sai nguồn rồi phục hồi, tọa độ dưới5000/test0,
  worker metrics/log, cả6 trang và JS/CSS cục bộ truy cập HTTP200.
- Lượt cuối chạy toàn bộ **190 kiểm thử OK, 53.286 giây**, gồm 8 kiểm thử mới.
- `analysis.kiem_tra_ung_dung`: HTTPASGI trên dữ liệu thật,6trang200,5model,
  phạm vi29/8/6,44dòng cost/tỷ số; train mặc định hoàn tất0.125giây trên máy
  này. Kết quả `results/app/api_check.json`; không phải đo mạng/trình duyệt.
- Kiểm tra syntax 9 script bằng V8 (new Function); kiểm tra tĩnh 6 HTML không
  ID trùng và asset cục bộ. `results/app/ui_checks.json` có10cặp màu chữ/nền,
  tỷ lệ sRGB nhỏ nhất6.032:1, vượt4.5. Chưa là audit mọi trạng thái render.

## Minh chứng còn thiếu và giới hạn

Cập nhật sau loạt ảnh: Trí xác nhận tải được cả2CSV hiệu chuẩn/tổng hợp chi
phí. Ảnh có Responsive768×642, request`so-sanh` failed rồi200 và giao diện
phục hồi. Đã có ảnhchat cả6màn khung hẹp; chưa lưuPNGvào repo/chưa xem nội
dung fileCSV người dùng tải, chưa có ảnh lỗi/phục hồi riêng panel nghiên cứu.
Các ghi chú chờ phía dưới là nhật ký trước ảnh bổ sung, không phủ nhận xác
nhận tải file và phục hồi So sánh này. Chưa nghiệm thu toàn bộ checklist/UX.

Ảnh Ngưỡng sau bước768: tại0.5 có precision0.131356/recall0.775/F1=0.224638,
236cảnh báo;4thẻ xếp2×2,hai hình chiếu xếp dọc/điểm viền đen. Đã có ảnhchat
khung hẹp cả6màn; chưa lưuPNGvào repo, chưa xác nhận downloadCSV và lỗi mạng/
phục hồi trên bản027. Các ghi chú chờ ảnh ở dưới là diễn biến trước ảnh bổ sung.

Ảnh tiếp theo theo bước768 xác nhận Tổng quan: câu hỏi/quy trình trong khung,
thẻ2×2 với5110hồ sơ/12cột/249nhãn1/201BMIthiếu. Huấn luyện khung hẹp có
bảng hai lớp đầy đủ, train3270/val818/test0. Còn Stop trực tiếp, ảnh bảng5mẫu,
màn Ngưỡng bản027 và các thao tác/ảnh chưa ghi ở checklist.

Ảnh Giảm chiều theo bước768: k2 giữ45.76% phương sai train, hạng16/21;
đường tích lũy đánh dấu k2. PCA chọn dòng1033 nhãn0, PC1=-0.444/PC2=0.193.
Ảnh chưa có bộ chọn phạm vi/dòng số điểm; không khẳng định đã đổi sang Train.

Trí gửi ảnh So sánh sau bước kiểm tra768px: đồ thị xếp một cột, bảng trong
khung, reliability tải nhưng chữ nhỏ. Bổ sung link mở hình gốc để đọc đầy đủ;
không đổi số liệu. Ảnh tiếp theo xác nhận cuộn ngang đọc được cost/recall.
Ảnh Dự đoán theo bước768 có đủ5 hàng/cột và chú thích xuống dòng. Chưa xác
nhận tải CSV bản027 hoặc kiểm tra khung hẹp các màn khác.

Trí gửi ảnh So sánh ở tỷ số chi phí5 và100: bảng cập nhật; full/PAVA có mean
ngưỡng0.272992→0.020117 và recall0.286564→0.952744, khớp bảng nghiên cứu đã
lưu. Ảnh bổ sung xác nhận Brier/PR-AUC trước/sau PAVA và reliability tại
k2/12/21 tải đầy đủ. Ảnh sau đó có tùy chọn cao→thấp và các hàng F1 đang
hiển thị giảm0.2532→0.2406→0.2321→0.2315. Còn chờ tải CSV của bản027.

Trí gửi ảnh Giảm chiều: chọn điểm PCA có viền đen và đường PR-AUC25fold có
thanh std/vạch k9. Chưa có ảnh phương sai, số điểm/phạm vi Train/Validation,
k2/21 hoặc bề rộng768; không suy ra các thao tác đó từ mật độ điểm trong ảnh.

Trí gửi ảnh màn Huấn luyện: TN573/FP205/FN9/TP31, bấm FP và FN hiện đúng
giải thích báo nhầm205/bỏ sót9. Có một phần hàng độ đo lớp1 trong ảnh; chưa
thấy toàn bộ bảng hai lớp, nhật ký loss hoặc thao tác Stop ở phiên bản này.

Ảnh bổ sung sau đó xác nhận bảng đủ hai lớp và nhật ký đang mở, hội tụ,
train3270/val818/test0,21 đặc trưng, loss0.693147→0.545572; support778/40.
Các bước342…353 trong ảnh cùng hiển thị loss0.545572 ở độ chính xác6chữ số.
Còn chưa xác nhận Stop trực tiếp và bố cục768 ở màn Huấn luyện.

Trí đã gửi ảnh màn Dự đoán bản027: đủ5 mô hình, ví dụ BMI thiếu, bảng P(0),
P(1), nhãn và ms. NumPy/sklearn cùng hiển thị0.409634; PCA9 hiển thị0.418399,
LDA1 hiển thị0.424927, baseline0; cả5 nhãn0 tại0.5. Chỉ xác nhận các số đã
làm tròn đang hiển thị. Ảnh tiếp theo sau bước nhập BMI25 hiển thị NumPy/
sklearn0.413029, PCA9=0.422674, LDA1=0.430568, baseline0; cả5 nhãn0. Ảnh
chỉ chụp bảng, không chụp lại ô BMI. Còn chờ input sai, bề rộng768, các màn khác và
lưu file ảnh vào repo; viewport chính xác của ảnh chat chưa được xác nhận.

Chưa có công cụ trình duyệt tự động trong phiên. Không khẳng định đã click,
kiểm tra1920/768 hoặc chụp ảnh6màn bản027. Danh sách thao tác tại
`docs/evidence/DA01-027/README.md`; Trí chạy/kiểm tra trực tiếp và quyết định.
Chưa có thử nghiệm3người ngoài nhóm theo07b, không tạo phản hồi thay họ.
Yêu cầu ảnh giao diện và nghiệm thu còn mở; không đánh dấu nhiệm vụ Done.

Biểu đồ CV mean±sample std có fold lặp phụ thuộc, không phải khoảng tin cậy.
Đường reliability gộp có hồ sơ lặp;32ca dương calibration/fold có thể gây
quá khớp. Không có kết luận thống kê mô hình thắng hoặc nguy cơ y khoa.
PCA9 là demo cố định; không chọn từ kết quả mẫu mới hoặc tối ưu bằng test.
Thời gian train đo một máy không bảo đảm hard deadline ở máy khác; worker
dừng/timeout hợp tác giữa phép toán. Request không ghi hồ sơ người dùng.

Lệnh kiểm tra mới:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p "test_hoan_thien_man_hinh.py" -v
.\.venv\Scripts\python.exe -X utf8 -m app.chuan_bi
.\.venv\Scripts\python.exe -X utf8 -m uvicorn app.main:app --reload
```

Chỉ giữ cục bộ theo lựa chọn hiện tại. Không push cả nhánh khi các phần của
Luân chưa được phép công khai; phần027 đang phụ thuộc các phần đó.
