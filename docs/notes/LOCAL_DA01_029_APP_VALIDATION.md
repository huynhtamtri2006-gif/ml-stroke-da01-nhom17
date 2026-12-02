# DA01-029 — Kiểm tra ứng dụng, bản cục bộ

Ngày 2026-12-02. Trí phụ trách, triển khai trong phiên có AI hỗ trợ. Nhánh
`local/da01-029-app-validation` kế thừa 028 `b53695d`; giữ local vì các phần
kế thừa chưa push. Chưa commit/push 029 hoặc nghiệm thu trình duyệt.

## Phân tích nhiệm vụ

Yêu cầu: checklist 1920/768, JS cục bộ, log train thật <30s và ≤5000 dòng,
loading/error và contrast≥4.5:1, lỗi phải ghi nhận. 027 có ảnh chat 768 nhưng
chưa có PNG lưu trong repo; 028 tổng hợp kết quả. Không được đổi bằng chứng
ASGI/thống kê CSS thành kết quả render trình duyệt hoặc thử ngắt Wi-Fi.

## Thực hiện

- `analysis/xac_minh_ung_dung.py`: kiểm tra trang/navigation/viewport/ID,
  tài nguyên cục bộ tồn tại, literal fetch/import/CSS resource, 10 cặp màu
  của bộ kiểm tra đã có; chặn socket connect/DNS trong phần chạy app/API.
- Guard có self-test. Asyncio Windows tạo socketpair điều khiển loop trước
  guard; phần app, API, worker train được chạy trong guard. Không có socket
  attempt của ứng dụng trong lượt đo. Không tác động Wi-Fi máy hoặc server
  khác và không thực thi JS của trình duyệt.
- ASGI GET 6 trang và assets, API thật; PCA 3270/818 điểm, tỷ số 5/100
  có 44 dòng; hai CSV 44/4224 dòng và attachment header; ngưỡng .5/1 cảnh báo 236/0;
  so 5 mô hình; invalid 422, missing job 404, simulated unready 503 rồi phục hồi 200.
  Mô phỏng unready chỉ đổi state RAM rồi trả lại, không xóa model thật.
- Chạy 3 worker train thật mặc định với threadpool limit 1, ghi wall time và
  elapsed worker, cấu hình/progress/loss history/result. Xác minh hội tụ,
  train 3270 + validation 818 ≤5000, test 0, đủ ma trận và log ≤100 cập nhật. Đây là
  đo trong môi trường hiện tại, không cam kết thời gian mọi máy.
- Snapshot toàn bộ static/models/nguồnCSV/splits và các hiện vật ứng dụng,
  bao gồm báo cáo028, trước/sau để phát hiện sửa ngoài ý muốn. Không ghi đè
  api_check/ui_checks lịch sử của027. Đầu ra mới tại results/app_validation_029.
- 5 test mới kiểm tra parser/scanner, từ chối remote, network guard chặn trước
  DNS và hoàn nguyên, ngưỡng train không chấp nhận sai thời gian/sốmẫu/test.
- `docs/evidence/DA01-029/README.md`: checklist và cách chụp 1920/768, tải 2 CSV,
  loading/lỗi/phục hồi, ngắt Wi-Fi thật, computed contrast và keyboard focus.
  Mục thủ công giữ chưa thử, không tự tick từ script. README_APP dẫn tới đây.

## Lỗi phát hiện và sửa

Trang So sánh còn câu “Chưa có kiểm định Wilcoxon” từ trước022. Sau022 câu
này không còn chính xác đối với bộ kết quả cục bộ. Sửa thành “Bảng này mô
tả CV, không dùng riêng để kết luận cấu hình thắng”, giữ cảnh báo test cuối.
Không thay bảng số, phép tính thống kê hoặc mô hình. Đã kiểm tra HTML qua
ASGI; xem câu đã sửa trên trình duyệt vẫn chờ Trí.

Trong quá trình viết bộ kiểm tra, đã sửa hai lỗi của chính công cụ: nhận
CSSwhite/#fff như #ffffff; khởi tạo eventloop trước guard để không chặn
socketpair nội bộWindows. Không coi đây là lỗi ứng dụng hoặc né kiểm tra
outbound; app vẫn được tạo/chạy sau khi guard bật.

## Kết quả và giới hạn

Browser error test của Trí ở768×1024: request `/api/so-sanh` bị từ chối
kết nối khi server dừng; main ẩn bảng, thông báo lỗi và nút thử lại hiện.
Request này thuộc Tải lại kết quả, không phải Tải lại nghiên cứu. Panel
nghiên cứu vẫn là dữ liệu đã tải trước đó. Đã sửa TypeError hiển thị
“Failed to fetch” thành “Không kết nối được máy chủ”, giữ hướng dẫn thử
lại, tăng version JS lên4. Kiểm tra JS trong V8 với DOM stub xác minh
loading/ẩn dữ liệu, lỗi/giải phóng nút và retry success; không phải phép
thử render. Browser recovery và loading thật còn chờ Trí; ảnh chỉ ở chat.

Trí gửi ảnh Tổng quan1920×1080 (Fit to window): nav, câu hỏi, bốn thẻ cùng
hàng và số5110/12/249/201 hiển thị; chưa xem hết nội dung bên dưới. Ảnh
Console xác định lỗi duy nhất đang hiện là `/favicon.ico`404. Sửa bằng
`app/static/favicon.svg`, khai báo icon tại6HTML và route fallback trả SVG
cho `/favicon.ico`. Bộ kiểm tra029 kiểm tra cả7đường icon/trang và asset
cục bộ. Ảnh tiếp theo của Trí xác nhận icon DA trên tab và Console trống,
không còn lỗi đỏ sau reload ở viewport1920×1080; ảnh ở hội thoại, chưa
lưu PNG. Lỗi icon không làm thay đổi dữ liệu, mô hình hoặc score.

CLI đã chạy đạt. Ba worker elapsed quan sát ở lượt đầu: .109/.125/.109 giây;
wall time và lượt đo hiện hành nằm trong report.json và demo_log.md. 10 cặp màu khai báo
đạt≥4.5, min~6.032. API lỗi và phục hồi đạt trong tiến trình. Không socket
attempt sau guard self-test; input/model/research hash trước/sau không đổi.

Toàn bộ unittest đã chạy trong phiên AI: **209 tests OK trong 57.772s**,
log tại `results/app_validation_029/unit_tests.log`. Bao gồm 5 test mới,
6 test API worker (dừng/409/timeout/failed/giới hạn) và 8 test sáu màn hình.
Đây là log của AI chạy, chưa phải kết quả do Trí gửi.

Trí đã gửi ảnh PowerShell: `Ran 5 tests in 0.003s`, `OK`; CLI ba lượt
demo .125/.109/.109 giây, train3270/validation818/test0, dòng cuối
`029 automated checks passed` và `browser acceptance pending`, trở về
prompt không lỗi. Ảnh được quan sát trong hội thoại, chưa có tệp PNG lưu
vào repo. Đây là xác nhận Trí chạy bộ kiểm tra tự động, không phải xác
nhận toàn bộ 209 test hoặc nghiệm thu trình duyệt.

Đã có ảnh browser1920/768 theo checklist chi tiết, loading/error/recovery
và xác nhận ngắt Internet của Trí. Ảnh offline768×1024/No throttling có
HTML/CSS/JS/favicon200, POSTjob202/poll200, hoàn tất441/2000bước,
loss.545572, elapsed**.437giây**. Xác nhận luồng train offline trong môi
trường đã cài; không coi là độc lập đo adapter hoặc offline mọi chức năng.

Chưa lưu ảnhPNG trong repo, chưa đối chiếu hết computed contrast/focus,
mọi mục checklist hoặc có quyết định nghiệm thu của Trí. `automated_complete`
và `acceptance_complete=false` là hai trường riêng trong log tự động;
checklist giữ bằng chứng thủ công bổ sung. Scanner literal không phủ đích
JS tạo động; bảng màu không phủ mọi trạng thái render. Chưa thử máy khác,
chưa chuẩn bị bộ wheel offline hoặc có phản hồi 3 người ngoài nhóm.

## Lệnh kiểm tra và bước tiếp

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p test_xac_minh_ung_dung.py -v
.\.venv\Scripts\python.exe -X utf8 -m analysis.xac_minh_ung_dung
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Trí đã chạy hai lệnh đầu và gửi ảnh các luồng browser nêu trong checklist,
bao gồm loading/error/recovery và train khi ngắt Internet. Lưu commit cục
bộ cho phần đã kiểm tra; các mục chưa thử vẫn giữ rõ trạng thái, không
đóng Issue hoặc tự ghi đã nghiệm thu toàn bộ. Giữ stage/commit và quyết
định nghiệm thu do Trí thực hiện; không push nhánh kế thừa này.

Trí chụp bằng Win+Shift+S và gửi chat, chưa gom PNG; đã thống nhất tiếp tục
commit cục bộ mà không yêu cầu tìm/chụp lại toàn bộ ảnh. Ảnh chat là nguồn
đã quan sát, không ghi rằng PNG tồn tại trong repo. Khi viết báo cáo sẽ
chọn/chụp lại2–3ảnh giao diện tiêu biểu nếu cần; hình nghiên cứu dùng PNG
thật ở results/results_report. Không đưa toàn bộ ảnh DevTools vào báo cáo.
`.gitignore` cho phép đúng unit_tests.log của029 để log kiểm thử được lưu
cùng commit, vẫn giữ quy tắc bỏ qua log khác.
