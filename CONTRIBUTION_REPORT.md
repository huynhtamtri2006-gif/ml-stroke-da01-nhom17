# Báo cáo đóng góp có minh chứng

Không đánh giá chỉ bằng số commit. Xem nhiệm vụ được giao, AC, độ khó, chất lượng, trách nhiệm, thời hạn, review và kết quả thực. Mỗi người dùng GitHub cá nhân; không tạo lịch sử hoặc nội dung thay người khác để cộng công.

| Thành viên | Task ID/Issue | Vai trò thực | Tài liệu/code/result | Commit/PR/review | Test và kết quả | Hạn/hoàn thành thật | Khó khăn/cách xử lý |
|---|---|---|---|---|---|---|---|
| Huỳnh Tâm Trí | 001, 003, 005 | Phụ trách; AI hỗ trợ tài liệu/đối chiếu | Yêu cầu, wireframe, kiểm kê dữ liệu; `docs/notes/Tri_2026-11-26.md` | PR #2, #4–#7 | Ghi chú dữ liệu và kiểm thử bộ nạp đã lưu | Đã có trên main trước 18/12/2026; không suy ra đạt mọi AC | Đối chiếu yêu cầu với hiện vật thay vì chỉ đếm commit |
| Huỳnh Tâm Trí | 007, 009 | Phụ trách; AI hỗ trợ mã/kiểm thử | `data/nap.py`, `data/tien_xu_ly.py`, `analysis/kham_pha.py` | PR #8–#10 | Kiểm tra dữ liệu; EDA development, không dùng test để chọn cấu hình | Đã merge | Giữ tiền xử lý học trên train và tách phạm vi EDA |
| Huỳnh Tâm Trí | 011, 013, 015, 017, 023 | Phụ trách ứng dụng; AI hỗ trợ triển khai | `app/`: tổng quan, dự đoán, huấn luyện nền, giảm chiều, ngưỡng | PR #11–#12, #14–#15, #18, #23 | Các nhật ký ứng dụng; không coi là kiểm thử mọi trình duyệt | Đã merge | Kết nối mô hình, dữ liệu và sáu màn hình nhất quán |
| Huỳnh Tâm Trí | 019, 021 | Phụ trách; AI hỗ trợ phân tích/mã | `analysis/phan_cum.py`; so sánh BMI và giao diện | PR #19, #22 | K=3 theo silhouette train; mô tả nhãn sau fit; kết quả BMI đã lưu | Đã merge | Không diễn giải cụm thành tầng nguy cơ lâm sàng |
| Huỳnh Tâm Trí | 025, 027 | Phụ trách tích hợp và sáu màn hình; AI hỗ trợ tách nhánh/sửa xung đột | `docs/notes/PUBLISH_TRI_025_027_029_DRAFT.md`, `app/`, `results/app/` | PR #27 | Nhật ký 14/12: 22 tests cho nhóm 025/027/029 đạt; chuẩn bị 5 mô hình, train 3.270/validation 818/test 0 | Đã merge; nhật ký nháp là lịch sử | Tách PR phụ thuộc, giữ favicon và lỗi kết nối đã có |
| Huỳnh Tâm Trí | 029, 031 | Kiểm tra kỹ thuật, ảnh minh chứng; AI hỗ trợ | `results/app_validation_029/`, `docs/evidence/` | PR #24, #25, #27 | Có ảnh tải/lỗi/khôi phục và bề rộng 1.920/768 px; chưa có ba người dùng thật xác nhận | Hoàn thành một phần tiêu chí; không tự nghiệm thu đầy đủ | Tách kiểm tra tự động, thao tác của Trí và UX thật |
| Huỳnh Tâm Trí | 035 | Chuẩn bị bộ chạy và trực tiếp chạy lệnh; AI hỗ trợ script/kiểm tra | `install_offline.cmd`, `prepare_app.cmd`, `run_app.cmd`; `docs/evidence/DA01-035/` | PR #28 | Cài wheel vào môi trường mới và kiểm tra HTTP trên cùng máy; không có bằng chứng máy khác | Đã merge; kiểm tra máy khác còn thiếu | Ghim thư viện, cài bằng nguồn wheel cục bộ, kiểm tra khởi động |
| Huỳnh Tâm Trí | 033, 037 | Tổng hợp báo cáo và kịch bản; AI hỗ trợ biên tập/đối chiếu | Bản hồ sơ và nguồn cục bộ xem `docs/evidence/DA01-045/README.md` | Đã chuẩn bị bản chép trên nhánh hồ sơ; chưa commit/push | Có Word, PowerPoint, hai kịch bản; bản báo cáo chính được khôi phục ngày 18/12 và phải đọc lại | Có sản phẩm cục bộ; chưa xác nhận video đã quay/nộp | Phân biệt có kịch bản với có video hoàn chỉnh |
| Huỳnh Tâm Trí | Hỗ trợ Luân: 008, 010, 012, 014 | Phối hợp kiểm tra/chạy lệnh; AI hỗ trợ viết mã và tests | `models/logistic.py`, `models/giam_chieu.py`, `results/validation/`, `docs/notes/TRI_06_LOGISTIC.md` | PR #12, #13, #16 | Đối chiếu Logistic/PCA/LDA; ảnh user chạy lại 9 tests đạt | Đã merge; không ghi Luân tự triển khai | PCA so dấu/không gian con; LDA cùng covariance/prior; không nhận mã AI là tự viết độc lập |
| Huỳnh Tâm Trí | Hỗ trợ Luân: 016, 018, 020 | Tổ chức thực nghiệm với AI hỗ trợ | `models/metrics.py`, `results/fold_metrics.csv`, ghi chú metrics/baselines/thực nghiệm | PR #17, #20, #21 | 29 cấu hình × 25 fold = 725 dòng chỉ số đã lưu | Đã merge | Tách training, inner selection, outer validation và test độc lập |
| Huỳnh Tâm Trí | Hỗ trợ Luân: 022, 024, 026, 028 | Chuẩn bị và bàn giao phần hỗ trợ; AI hỗ trợ mã/phân tích | `docs/notes/PUBLISH_SUPPORT_022_024_026_028.md`; kết quả paired/calibration/report | PR #26 | Nhật ký 14/12: 29 tests đạt; audit 25 checkpoint, không training, test dùng 0 | Đã merge | Tách fixture 026 khỏi ứng dụng 025; giữ byte nguồn đúng hash khi checkout |
| Huỳnh Tâm Trí | Hỗ trợ Luân: 030 | Trực tiếp chạy đánh giá cuối và verify; AI hỗ trợ mã/hướng dẫn/đối chiếu | `results/final_holdout/`, `docs/notes/LOCAL_DA01_030_FINAL_EVALUATION.md` | PR #28 | Đánh giá một lần 1.022 hồ sơ; verify từ dự đoán đã lưu; LDA1 TP34/FP239/TN733/FN16 | Đã đánh giá và merge; không chạy evaluate lại để lập hồ sơ | Khóa cấu hình trước test; không chọn lại mô hình sau khi xem test |
| Huỳnh Tâm Trí | Hỗ trợ Luân: 032, 034 | Chuẩn bị bản phương pháp/kết quả, slide với AI hỗ trợ | Word và PowerPoint đã chuẩn bị trên nhánh hồ sơ; xem docs/SUBMISSION_FILES.md | Chưa commit/push bản tài liệu; không có bằng chứng Luân review/bàn giao mới | Có ví dụ tính tay, kết quả, 24 slide và notes; còn cần đọc/diễn tập | Có sản phẩm; chưa coi là Luân hoàn thành AC | Đồng bộ lời nói và bảng số liệu; phân biệt phân công với người thực hiện |
| Huỳnh Tâm Trí | 045, 047 | Đối chiếu minh chứng; AI hỗ trợ tổng hợp dự thảo | Bảng này; `reports/contributions/Tự Thuật - Huỳnh Tâm Trí.docx` | Nhánh `tri/da01-045-047-contribution`, chưa commit/push | Kiểm tra nội dung/tệp; chờ Trí đọc và xác nhận | Dự thảo ngày 18/12/2026 | Không tạo tự thuật, chữ ký hoặc điểm đóng góp thay Luân |

## Phạm vi xác nhận ngày 18/12/2026

- Trí: MSSV 2045240315, **thành viên**, chủ repository. Luân: MSSV 2001240263, **nhóm trưởng theo phân công**. Quyền chủ repo không đổi vai trò học thuật.
- Trí xác nhận **chưa có bàn giao mới từ Luân**. Điều này không chứng minh Luân không làm việc; hồ sơ này chưa xác minh sản phẩm độc lập mới của Luân.
- Các dòng “hỗ trợ Luân” là nhiệm vụ được phân công cho Luân nhưng phiên làm việc của Trí có AI hỗ trợ tạo/kiểm tra hiện vật. Không chuyển các nhiệm vụ này thành thành tích tự thực hiện của Luân, cũng không coi toàn bộ mã là Trí tự viết.
- Nguồn lịch sử có thể ghi “chưa push”, “chưa test cuối” hoặc “CSV bị ignore”. Trạng thái hiện tại căn cứ main `65de25d`, PR #26–#28 và file đã theo dõi; CSV nguồn có trên Git. Các nhận định cũ không được dùng thay trạng thái hiện tại.
- Các kiểm thử nêu trên là **kết quả đã lưu**, không phải chạy lại ngày lập bảng. Ngày hoàn thành/hạn đúng từng nhiệm vụ phải đối chiếu thêm nếu cần đánh giá đúng hạn; không suy ra từ ngày merge.
- Chưa chấm phần trăm đóng góp, số giờ, điểm hoặc mức độ hiểu độc lập. Trí tự nhận chưa có phần nào không hiểu; đây là tự đánh giá, chưa thay thế kiểm tra giải thích.

## Việc còn cần xác nhận trước nộp

- [ ] Trí đọc lại bảng và tự thuật, sửa câu chưa đúng trải nghiệm, xác nhận bản cuối và ký khi thực sự đồng ý.
- [ ] Đối chiếu phân công theo kế hoạch với phần làm thực tế trong báo cáo, slide và tự thuật.
- [ ] Kiểm tra lại bản báo cáo chính khôi phục, mục lục, bảng 4.8–4.9 và hai kịch bản.
- [ ] Bổ sung hồ sơ riêng của Luân nếu được bàn giao; không viết hoặc ký thay.
- [ ] Xác nhận các yêu cầu còn thiếu: người dùng thật, máy khác, video và bộ nộp theo quy định cập nhật của lớp. Kịch bản/mô phỏng không thay cho thực hiện thật.

## Rubric nội bộ đề xuất

Chất lượng và AC 35%; khối lượng/độ khó 25%; trách nhiệm và thời hạn 20%; nghiên cứu/hiểu/giải thích 10%; phối hợp/review 10%. Hai người thống nhất trước khi áp dụng. Đây không phải rubric chấm chính thức của giảng viên. Chưa chấm điểm ai.

Minh chứng nghiên cứu: ghi chú có nguồn và phần vận dụng; thiết kế: quyết định và wireframe; code: diff/PR; kiểm thử: lệnh và output có ngày/phiên bản; thực nghiệm: config/hash/CSV; báo cáo: lịch sử chỉnh sửa; bảo vệ: phần thực trình bày. Issue được nhập tự động bởi Trí không chứng minh Trí thực hiện công việc trong Issue.

Tự thuật cuối kỳ chỉ viết từ bảng đã xác minh, nêu phần AI hỗ trợ và giới hạn. Đã chuẩn bị bản tự thuật Trí ở trạng thái dự thảo, chờ đọc và xác nhận; chưa có tự thuật Luân được xác nhận.

## Cập nhật hồ sơ ngày 19/12/2026

Đã đối chiếu và chuẩn bị 9 file gồm báo cáo, slide, hai tự thuật, tài liệu thử nghiệm người dùng, hai bảng nhiệm vụ và hai kịch bản. Trí xác nhận đã kiểm tra hai bảng nhiệm vụ. Đường dẫn và giới hạn xác nhận: [docs/SUBMISSION_FILES.md](docs/SUBMISSION_FILES.md). Không thay đổi mã nguồn, kết quả test cuối hoặc tự ghi hoàn tất các mục chưa có minh chứng. Chưa commit/push trong bước chuẩn bị này.
