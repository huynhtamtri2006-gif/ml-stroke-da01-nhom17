# DA01-035 — Nhật ký kiểm tra môi trường và offline

Ngày ghi nhận: 05/12/2026. Người thao tác: Huỳnh Tâm Trí, hướng dẫn và script
được chuẩn bị với AI hỗ trợ. Đây là kiểm tra kỹ thuật, không phải biên bản UX.

## Kết quả người dùng cung cấp

- Tạo `.venv-check` bằng Python 3.12 trên máy Trí, cài requirements thành công;
  `pip check` trả `No broken requirements found.`
- Sao chép dự án sang `D:\ML - CUOI KY\DA01_Check_035`, bỏ môi trường và `.git`;
  ảnh robocopy ghi 634 file, khoảng 265,82 MiB, FAILED=0.
- Chuẩn bị ứng dụng trong bản sao: 5 model train3270/validation818/test used0;
  báo cáo 25 fold; 6 trang; 10 cặp màu khai báo có min6,032:1.
- Chạy bằng `.venv-check` cổng8001; Trí xác nhận đã kiểm tra sáu màn hình.
  Ảnh huấn luyện ghi 441/2000 bước, loss0,545572, thời gian0,422 giây.
- Tải wheel bằng pip download; tạo `.venv-offline` mới trong bản sao.
  Trí xác nhận ngắt Internet khi cài và chạy. Ảnh terminal cho thấy cài từ
  `offline_packages`, Successfully installed, pip check không lỗi, chuẩn bị
  thành công và Uvicorn cổng8001; ảnh trình duyệt mở Dự đoán.

Ảnh người dùng đã lưu tại thư mục bên cạnh:
[`DA01-035-Ảnh 6 màn hình ở bản sao`](<../DA01-035-Ảnh 6 màn hình ở bản sao/>).
Ảnh bổ sung có thể nằm trong các thư mục con; không tạo ảnh thay cho người dùng.

## Bộ bàn giao được chuẩn bị

- `install_offline.cmd`: kiểm tra Python3.12 x64/launcher, tạo môi trường
  `.venv-offline`, pip install chỉ từ wheel cục bộ rồi pip check.
- `prepare_app.cmd`: chuẩn bị hiện vật demo, không chấm test cuối.
- `run_app.cmd`: phục vụ localhost8001 bằng môi trường riêng, một worker.
- `offline_packages`: bản sao các wheel đã tải; không commit wheel vào Git.
  `wheel_manifest.json` ghi tên, kích thước và SHA256 để kiểm tra bộ gói.

Sau lần thử thủ công, Trí xác nhận chạy thành công ba script trên bản sao khi
được hướng dẫn ngắt mạng. Ảnh terminal có `Requirement already satisfied`
trong `.venv-offline`, pip check không lỗi, gọi `prepare_app.cmd` thành công,
gọi `run_app.cmd` và Uvicorn8001 khởi động, API thống kê/mẫu trả200. Ảnh trình
duyệt hiển thị Tổng quan tại8001. Đây là dùng lại môi trường đã cài từ wheel,
không phải lần cài mới bằng script. Chưa có ảnh chứng minh mọi thao tác trên
sáu màn hình của riêng lần chạy script; lần thủ công trước đã được Trí xác nhận.
Hai ảnh mới được gửi trong chat; chưa khẳng định đã lưu vào thư mục bằng chứng.

Kiểm tra bổ sung của AI: pip install `--dry-run --ignore-installed --no-index`
giải quyết đủ35gói từ wheel cục bộ, không cài hoặc sửa thư viện. Kết quả tại
`offline_resolution.json`. Đây là kiểm tra bộ phụ thuộc, không phải một lần
cài mới hay kiểm tra trình duyệt. Hash bộ wheel ghi tại `wheel_manifest.json`.

## Còn thiếu trước khi nghiệm thu

- Ba script đã chạy thành công trên bản sao với môi trường đã có. Còn kiểm tra
  bước script tạo/cài môi trường trống và gói bàn giao sau giải nén; lưu ảnh mới.
- Chạy trên máy khác/môi trường hệ điều hành sạch có Python3.12 x64.
- Nếu yêu cầu máy chưa cài Python: bổ sung bộ cài Python hợp lệ và hướng dẫn,
  hoặc bộ runtime riêng đã kiểm chứng; bộ wheel hiện tại không chứa Python.
- Đóng gói kèm CSV/bản chia/results/wheel, kiểm tra sau giải nén; source GitHub
  một mình không đủ vì wheel không được theo dõi bởi Git.
- Thử ba người ngoài nhóm10phút/người thuộc DA01-031 vẫn chưa thực hiện.

Trạng thái: hoàn thành kiểm tra môi trường Python mới và cài/chạy offline trên
cùng máy theo xác nhận Trí; DA01-035 chưa hoàn thành toàn bộ.
