# DA01-029 — Checklist kiểm tra và minh chứng thật

Nhánh `local/da01-029-app-validation`, kế thừa 028 `b53695d`. Người kiểm
tra/nghiệm thu: Trí. AI đã chạy kiểm tra trong tiến trình; Trí đã gửi ảnh
browser theo nhật ký dưới đây, từng mục giữ rõ phần đã xem/chưa thử.
Không tick từ kết quả ASGI hoặc
coi ảnh 768 của 027 là đã kiểm tra thêm 1920. Chưa có PNG 029 trong repo.

## 1. Tái chạy kiểm tra tự động

Từ thư mục repo:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p test_xac_minh_ung_dung.py -v
.\.venv\Scripts\python.exe -X utf8 -m analysis.xac_minh_ung_dung
```

Đầu ra mới tại `results/app_validation_029/report.json` và hai CSV tải qua
API. Script kiểm tra 6 trang, JS/CSS cục bộ, palette 10 cặp màu, các API,
422/404/503 rồi phục hồi 200; chạy thật 3 demo, ghi wall time và worker time,
số mẫu, loss history và ma trận. Snapshot hash trước/sau giữ nguyên CSV,
model và kết quả nghiên cứu. Mỗi lần chạy ghi đè log đo tự động của chính
lệnh này, không tự thay trạng thái checklist thủ công.

Chặn socket connect/DNS trong tiến trình Python, có self-test. Event loop
Windows khởi tạo socketpair nội bộ trước khi bật chặn; mọi phần tạo app và
request được chạy sau khi bật. ASGI không đi qua TCP, không thực thi JS,
không chứng minh trình duyệt hoạt động khi ngắt Wi-Fi. Scanner chỉ đọc đích
tài nguyên literal; Network trình duyệt vẫn phải kiểm tra target động.

`report.json` ghi `automated_complete` riêng `acceptance_complete=false`.
Nếu source/model thiếu, lỗi phải được xử lý theo README_APP; script không
huấn luyện bù hoặc cài thêm thư viện từ mạng. `unit_tests.log` là lần AI
chạy toàn bộ unittest; không tự coi đó là log do Trí chạy.

## 2. Khởi động và chọn đúng kích thước

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Mở `http://127.0.0.1:8000/`. Chrome F12 → Ctrl+Shift+M → Responsive.
Đặt lần lượt **1920×1080** và **768×1024**, zoom trang 100%. Chụp có thanh
kích thước hoặc ghi rõ kích thước khi chụp. Cần cuộn xuống nội dung, không
chỉ kiểm tra header. Nếu DevTools dùng Fit to window, kích thước viewport
vẫn lấy số trên thanh thiết bị, không lấy kích thước ảnh thu nhỏ.

| Màn hình | Thao tác và điều kiện đạt | 1920 | 768 |
|---|---|---|---|
| Tổng quan | Thống kê 5110/12/249/201; nav, thẻ và câu hỏi đọc được | Ảnh chat xác nhận viewport và phần đầu/thẻ; phần dưới chưa xem hết | Ảnh768×1024 xác nhận nav/câu hỏi và thẻ2×2, Console trống; phần dưới chưa xem hết |
| Dự đoán | Điền ví dụ; so 5 mô hình với BMI thiếu và BMI25; bảng không đè nút, đọc đủ cột hoặc cuộn được | Ảnh BMI thiếu: đủ5môhình/cột, score khớp; BMI25 và thanh viewport chưa có ảnh029 | Ảnh bảng đủ5môhình/cột, score khớp; phần nút/form và BMI25 chưa có ảnh029 |
| Huấn luyện | Chạy mặc định; elapsed<30s, train3270/validation818, test0; loss, hai lớp, bấm FP/FN | Hai ảnh cắt xác nhận kết quả và elapsed .297s; chưa có thanh kích thước hoặc thao tác FP/FN ở lượt029 | Ảnh bảng đủ2lớp/support778/40 và ma trận573/205/9/31, không chồng chữ |
| Giảm chiều | k2/k21, nút90%; đổi validation/train; chọn điểm, đọc tọa độ; không tràn hình | Ảnh k21/100%/rank16; ảnh bổ sung Train3270/3270 và chọn dòng3158; k2/nút90% và thanh viewport chưa có ảnh029 | Ảnh Validation818/818, điểm chọn dòng2706 và tọa độ, biểu đồ trong khung |
| So sánh | Ba cohort; sort F1; cuộn ngang tới Recall/chi phí; tỷ số5/100; tải2CSV; hình đọc được | Ảnh sort F1 giảm dần và ratio100 đủ cột; các thao tác còn lại/viewport chưa đủ ảnh029 | Ảnh bảng đã cuộn tới AP/Precision/Recall/F1/Sốchiều; mép trái và các phần khác chưa có ảnh029 |
| Ngưỡng cảnh báo | Đổi .5→1→.5: alerts236→0→236; hình PCA/LDA chọn cùng hồ sơ, nhập/xóa điểm | Hai ảnh ngưỡng1→.5 khớp cảnh báo0→236 và ma trận; phần hình/điểm mới và viewport chưa đủ029 | Ảnh ngưỡng.5, thẻ2×2 và ma trận đủ cột, alerts236; phần hình/điểm chưa có029 |

Cuộn ngang **bên trong bảng** là hành vi dự kiến của bảng nhiều cột.
Nếu cả trang bị tràn ngang, chữ/nút bị cắt, bảng không cuộn tới cột cuối
hoặc phần focus bị che, ghi lỗi thật và ảnh; không đánh dấu đạt.

## 3. Loading, lỗi và phục hồi

- [x] Network chọn throttling chậm, bấm Tải lại ở So sánh hoặc Dự đoán.
  Quan sát thông báo đang tải, điều khiển tạm khóa phù hợp, không hiện số
  cũ như kết quả mới. Chụp `loading.png`; sau đó về No throttling.
- [x] Giữ trang So sánh đang mở. Trong PowerShell máy chủ bấm Ctrl+C,
  quay lại bấm Tải lại kết quả. Thấy thông báo lỗi và cách thử lại,
  không có số liệu giả, nút không khóa vĩnh viễn. Chụp `error.png`.
- [x] Khởi động lại bằng lệnh Uvicorn trên, bấm Tải lại kết quả.
  Thấy bảng chính 25 fold trở lại và hết lỗi. Chụp `recovery.png`.
- [ ] Huấn luyện: quan sát trạng thái/tiến độ; tác vụ thật có thể hoàn tất
  trước khi bấm Dừng. Không coi việc nút Dừng chưa kịp bấm là lỗi hoặc
  khai đã thử cancel. Kiểm thử worker có runner kiểm soát xác minh 409,
  dừng, timeout và failed; thao tác Dừng trên browser vẫn ghi đúng điều thấy.

## 4. Thử offline sau khi đã cài/chuẩn bị

- [x] Giữ máy chủ chạy, ngắt Wi-Fi/cáp Internet thực tế. Giữ Network của
  DevTools ở **No throttling**: chế độ Offline của DevTools có thể chặn cả
  localhost, không dùng chế độ đó làm phép thử mất Internet.
- [ ] Reload trang `127.0.0.1`, đi qua 6 màn; train mặc định, so 5 mô hình,
  đổi ngưỡng, tải CSV vẫn được. Trong Network xem JS/CSS/API/ảnh ứng dụng
  chỉ từ localhost; tách request do extension trình duyệt khỏi ứng dụng.
- [ ] Chụp `offline-train.png` có elapsed/số mẫu và ghi cách ngắt kết nối,
  browser/version, kết quả các thao tác. Bật lại Internet sau khi thử.

Đây là kiểm tra runtime với môi trường đã cài. Không thay thế bộ wheel cài
offline, clean clone hoặc thử máy khác ở phần đóng gói/bàn giao sau này.

## 5. Contrast và ghi kết quả

- [ ] Đối chiếu 10 cặp màu trong report.json với computed color/background
  thực tế ở normal/status/error/link/nav/plot. Tỷ lệ tĩnh nhỏ nhất khoảng
  6.032:1, nhưng có màu trong CSS không chứng minh mọi trạng thái đã render
  đúng; kiểm tra chữ không bị ảnh nền, opacity hoặc cascade làm khó đọc.
- [ ] Dùng Tab chọn nav, nút và bảng cuộn: focus thấy được, không mắc kẹt.

Lưu ảnh PNG thật vào thư mục này với tên `1920-tong-quan.png`,
`768-tong-quan.png`… theo 6 màn, cùng loading/error/recovery/offline.
Không tự tạo ảnh mẫu làm bằng chứng. Ảnh gửi chat chỉ được ghi là đã quan
sát trong hội thoại nếu chưa copy tệp vào repo.

| Ngày/người | Kích thước/browser/cách ngắt mạng | Kết quả/lỗi | Ảnh hoặc log | Quyết định |
|---|---|---|---|---|
| Chờ Trí thử | Chưa ghi | Chưa ghi | Chưa có PNG 029 | Chưa nghiệm thu |

Đã thống nhất tiếp tục commit cục bộ mà không yêu cầu Trí tìm lại toàn bộ
ảnh Win+Shift+S. Chưa có PNG trong repo; các ảnh đã quan sát là ảnh chat,
không tự tạo bản thay thế. Khi viết báo cáo chọn/chụp lại2–3ảnh giao diện
nếu cần, dùng PNG nghiên cứu ở results/results_report cho phần kết quả.
Các mục chưa thử trong checklist không tự chuyển sang đạt vì quyết định này.

Trí đã xác nhận bằng lời “đã thử khi ngắt kết nối internet” và gửi ảnh
Huấn luyện768×1024/No throttling: HTML/CSS/JS/favicon HTTP200, POSTjob202,
polljob200, hoàn tất441/2000bước, loss.545572, elapsed**.437giây**. Đây là
runtime offline train theo thao tác do Trí xác nhận, không phải độc lập đo
trạng thái adapter mạng. Ảnh chưa hiển thị số mẫu ở panel kết quả, nhưng
các ảnh cùng cấu hình trước đó có3270/818/test0; không tự gán số mẫu vào
ảnh offline. Chưa xác nhận offline cả6màn/so5môhình/tảiCSV. Ảnh mới ở chat,
chưa lưu PNG; trạng thái nghiệm thu và các mục chưa thử giữ riêng.

Đã quan sát ảnh chat Trí gửi: Tổng quan Responsive1920×1080, Fit to window,
nav/câu hỏi/thẻ 5110/12/249/201 hiển thị, bốn thẻ cùng hàng; chưa xem hết phần
dưới. Console có một lỗi `/favicon.ico`404. Đã bổ sung favicon.svg cục bộ,
khai báo ở cả6trang và route tương thích `/favicon.ico`; kiểm tra HTTP trong
script029. Ảnh chat tiếp theo xác nhận icon DA hiện trên tab, Console trống,
không còn lỗi đỏ sau reload ở viewport1920×1080. Các ảnh chỉ ở hội thoại,
chưa có PNG trong repo. Không coi ảnh này là đã kiểm tra đủ cả6trang1920.

Ảnh kết quả Huấn luyện tiếp theo: hội tụ, train3270/validation818/test0,
21 đặc trưng, loss .693147→.545572. Hai lớp support778/40, lớp1 precision
.131356, recall.775, F1.224638; TN573/FP205/FN9/TP31. Bảng và các nút đếm
hiển thị đủ trong phần chụp, không thấy chồng chữ. Ảnh cắt không có thanh
kích thước hoặc thời gian chạy; chưa xác nhận elapsed trên browser hoặc
thao tác bấm FP/FN ở lượt029. Không thay bằng phép đo ASGI. Ảnh chỉ ở chat.

Ảnh Tiến độ tác vụ bổ sung xác nhận Hoàn tất, L2.1/cân bằng lớp/tối đa20s,
441/2000 bước, loss.545572 và thời gian đã dùng **.297giây**. Đạt giới hạn
<30s ở lượt demo trên trình duyệt đã quan sát. Ảnh vẫn cắt thanh kích thước;
không khẳng định độc lập viewport1920 chỉ từ ảnh này. Chưa lưu PNG trong repo.

Ảnh Dự đoán029: ví dụ BMI thiếu, smoking Unknown; đủ5môhình và cột P0/P1,
nhãn.5/thời gian. ScoreP1 baseline0, NumPy/sklearn.409634, PCA9.418399,
LDA1.424927, tất cả nhãn0. Thời gian mỗi mô hình hiển thị, bảng/nút/cảnh báo
không chồng trong ảnh. Chưa có ảnh BMI25 ở lượt029; ảnh cắt không có thanh
viewport. Kết quả trước027 đã thử BMI25 nhưng không thay bằng chứng mới029.
Ảnh mới ở hội thoại, chưa lưu PNG trong repo.

Hai ảnh Giảm chiều029: k21/21, phương sai100%, train3270×21,
validation818×21, hạng sau centering16/21; đồ thị phương sai có vạch k21
và các trục/chữ hiển thị đủ. Ảnh scatter PC1–PC2 có điểm hai nhãn, nhưng
không có selector tập điểm/số điểm hoặc thông tin điểm được chọn; chưa
xác nhận Train/Validation hay thao tác chọn điểm. Hai ảnh cắt không có
thanh viewport; chưa lưu PNG trong repo.

Ảnh bổ sung Giảm chiều029 xác nhận selector **Train demo**, status
3270/3270 điểm train, test0; có vòng chọn và dòng3158 nhãn0,
PC1−.746/PC2−.282. Biểu đồ tương tác có trục/tiêu đề đầy đủ. Ảnh hình tĩnh
bên dưới hiển thị hai panel Train/Validation, train nhãn0=3111/nhãn1=159,
validation nhãn0=778/nhãn1=40. Không suy ra hiệu năng từ mức chồng lấp
các điểm. Ảnh cắt không có thanh viewport, mới ở hội thoại, chưa lưu PNG.

Hai ảnh So sánh029: F1 giảm dần .2532(RF), .2406(LDA), .2321(PCA12),
.2315(PCA13/full/các cấu hình tiếp theo); bảng giữ riêng PR-AUC và AP.
Ảnh ratio100 hiển thị đủ cấu hình/hiệu chuẩn/ngưỡng/cost/recall, full none
ngưỡng.343641, cost.770835±.257587, recall.941641±.066649; full PAVA
ngưỡng.020117, cost.774533±.212704, recall.952744±.053335. Các giá trị khớp
nguồn026; cảnh báo mean ngưỡng không dùng làm ngưỡng app được hiển thị.
Thấy link2CSV nhưng chưa xác nhận tải trên browser ở lượt029. Ảnh cắt,
chưa có thanh viewport hoặc tệp PNG trong repo.

Hai ảnh Ngưỡng029: threshold1 cho precision/recall/F1/alerts=0,
TN778/FP0/FN40/TP0; threshold.5 cho precision.131356, recall.775,
F1.224638, alerts236, TN573/FP205/FN9/TP31. Cả hai có818mẫu validation,
PR-AUC.217076 và AP.232494 không đổi. Thẻ và ma trận hiển thị đủ trong
ảnh. Chưa xem thao tác chọn cùng điểm PCA/LDA hoặc nhập/xóa điểm ở lượt029.
Ảnh cắt không có thanh viewport, mới ở hội thoại, chưa lưu PNG.

Ảnh Tổng quan768×1024 có thanh Responsive xác nhận đúng viewport. Nav,
nút tải lại, câu hỏi nghiên cứu và chữ xuống dòng trong khung; thẻ thống
kê bố cục2×2 (5110/12/249/201), không thấy chồng chữ hoặc tràn ngang ở phần
chụp. Console trống. Phần phân bố nhãn/dữ liệu thiếu và cuối trang chưa
hiện trong ảnh này; không suy ra toàn trang đã được xem. Chưa lưu PNG.

Ảnh bảng hiệu năng khung hẹp tiếp theo: đang cuộn ngang sang phải, đọc
đủ AP/Precision/Recall/F1/Số chiều tới cột cuối; các giá trị và hàng không
chồng chữ trong phần chụp. Cột config ở ngoài viewport bảng khi cuộn phải
là hành vi dự kiến, không phải mất dữ liệu. Chưa có ảnh mép trái ở lượt029;
ảnh cắt không có thanh viewport, theo sau ảnh768×1024 trước đó. Chưa lưu PNG.

Ảnh Dự đoán khung hẹp tiếp theo: bảng5môhình có đủ tên/P0/P1/nhãn.5/ms,
scoreP1 0/.409634/.409634/.418399/.424927, nhãn0. Chữ và cảnh báo xuống
dòng trong panel; không thấy mất cột hoặc chồng chữ. Phần nút/form không
có trong ảnh; chưa xác nhận BMI25 ở lượt029. Ảnh cắt không có thanhviewport,
theo sau ảnh768×1024 trước đó; ảnh mới ở chat, chưa lưu PNG.

Hai ảnh khung hẹp tiếp theo: Huấn luyện có đủ bảng2lớp/support778/40,
train3270/validation818/test0/loss.693147→.545572 và các nút ma trận
573/205/9/31; không thấy chồng chữ. Ngưỡng.5 có4thẻ2×2: precision.131356,
recall.775/F1.224638/alerts236, ma trận573/205/9/31 và818mẫu; các cột và
nút nhập ngưỡng trong khung. Ảnh cắt theo chuỗi768×1024, không có thanh
viewport riêng; chưa lưu PNG. Chưa xác nhận thao tác click FP/FN hoặc
phần hình PCA/LDA của Ngưỡng trong lượt029.

Ảnh Giảm chiều khung hẹp: selector Validation demo, status818/818điểm,
test0. Có điểm chọn viền đen và dòng2706 nhãn0 PC1.139/PC2−.199.
Tiêu đề/trục/selector/nút tải lại và tọa độ hiển thị trong panel; hai hình
tĩnh Train/Validation bên dưới cũng hiện. Không thấy tràn/chồng ở phần
chụp; ảnh theo chuỗi768×1024 nhưng cắt thanh viewport, chưa lưu PNG.

Ảnh lỗi có thanh768×1024: Console GET `/api/so-sanh` bị
ERR_CONNECTION_REFUSED khi máy chủ dừng, không phải `/api/nghien-cuu`.
Main so sánh ẩn kết quả và hiện “Failed to fetch ... Bấm Tải lại kết quả”,
nút thử lại không khóa. Panel nghiên cứu vẫn là kết quả đã tải trước đó,
không suy ra request nghiên cứu thành công sau khi dừng server. Đã ghi
lỗi chữ tiếng Anh trong thông báo và đổi TypeError sang “Không kết nối
được máy chủ”; tăng so-sanh.js?v=4. Kiểm tra bằng DOM stub xác minh loading,
network error và retry phục hồi, không thay browser. Trí cần reload sau
khởi động lại để nhận JS mới; phục hồi và thông báo tiếng Việt mới còn chờ.

Ảnh phục hồi tiếp theo có thanh768×1024: main So sánh hiện “Đã tải kết quả
đủ25fold”, nhóm29cấu hình, protocol725dòng/test0/giữriêng1022, các điều
khiển và phần đầu biểu đồ trở lại; Console trống. Xác nhận error→success
trên browser theo chuỗi ảnh. Không suy ra bảng đã cuộn hết trong chính ảnh
này hoặc thông báo lỗi tiếng Việt mới đã được thử. Ảnh chat, chưa lưu PNG.

Ảnh loading768×1024: preset trình duyệt hiện có là3G (không cóSlow3G).
Status “Đang tải kết quả…”, nút Tải lại kết quả mờ/tạm khóa, main bảngCV
ẩn, request `/api/so-sanh` pending trong Network. Panel nghiên cứu riêng
vẫn hiện dữ liệu đã tải, không bị mô tả là response mới của requestCV.
Network cũng cho thấy so-sanh.js?v=4 và favicon.svg HTTP200. Xác nhận
loading thật trên browser; chưa suy ra ngắt Internet hoặc nghiệm thu offline.
Ảnh mới trong chat, chưa lưu PNG.

Ghi lỗi vào DA01-029 hoặc Issue tương ứng: bước tái hiện, kỳ vọng, thực tế,
ảnh/log, cách sửa và kết quả thử lại. Sửa xong mới đổi mục đó thành đạt.
Trí quyết định nghiệm thu; không tự đóng Issue theo log tự động. Thử UX với
3 người ngoài nhóm theo 07b vẫn cần bằng chứng riêng, chưa hoàn tất ở đây.
