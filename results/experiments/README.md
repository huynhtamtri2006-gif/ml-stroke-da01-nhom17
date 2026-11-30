# DA01-020 — Trạng thái thực nghiệm

Runner: `python -X utf8 -m experiments.chay_day_du --so-fold 1`.
Sau khi kiểm tra, dùng `--so-fold 25` để chạy tiếp cùng protocol và checkpoint.

**Trạng thái sau lượt chạy đầy đủ của Trí:** 29 cấu hình đều đủ 25 fold,
725 dòng metrics, 592.760 dự đoán, complete=true, số mẫu test cuối được dùng 0.
AI đã kiểm toán lại toàn bộ checkpoint/metrics/inner tuning, không fit lại.
Báo cáo: `../validation/thi_nghiem_day_du.json`. Chưa có kết luận mô hình thắng.

## Hiện vật

- `full_cv/identity.json`: danh sách 29 cấu hình, SHA-256 nguồn/bộ chia/mã và phiên bản.
- `full_cv/run.json`: số record hoàn tất, số fold từng cấu hình, cờ complete.
- `full_cv/fold_metrics.csv` và `../fold_metrics.csv`: bảng metrics từng fold/config.
- `full_cv/folds/rXX_fYY.json`: inner splits, điểm tuning, metadata và metrics outer.
- `full_cv/folds/rXX_fYY.csv`: score/nhãn từng mẫu evaluation theo cấu hình.

Các đường dẫn này được chương trình cập nhật khi chạy thêm fold. Không sửa tay
checkpoint hoặc identity, không xóa để vượt kiểm tra dữ liệu/mã khác nhau.
File đang ghi được lưu tạm rồi thay thế; JSON checkpoint ghi cuối cùng.

## Phân tích phạm vi

DA01-020 là phần Cao Minh Luân theo kế hoạch; Trí hỗ trợ chạy để có đầu vào
cho DA01-021 (khảo sát BMI/màn so sánh). Bộ hiện vật này phục vụ so sánh cùng cặp
fold; chưa tự thực hiện kiểm định hoặc chọn mô hình thắng.

29 cấu hình gồm 4 baseline, weighted LR full, 20 cấu hình PCA k=2..21,
3 mức phương sai PCA 80/90/95% và LDA 1D. Mỗi cấu hình cần đủ 25 outer fold,
tổng **725 dòng**, mới complete=true. Khi đủ, số dự đoán là 592.760 dòng
trong 25 file CSV (một mẫu development được đánh giá ở mỗi lần lặp/config).

Ở bước kiểm tra đầu tiên, AI đã hoàn tất r01_f01: 29 dòng metrics, 23.722
dự đoán (818 mẫu x 29 cấu hình); **chưa đủ 25 fold**. Xem `full_cv/run.json`
để biết trạng thái mới nhất sau các lượt chạy tiếp, không suy ra hoàn tất chỉ
vì đã có file `fold_metrics.csv`.

## Cách đọc và giới hạn

Inner 3-fold train-only, ba ứng viên mỗi họ có tuning; weights/tiền xử lý/PCA/LDA
học riêng từ train tương ứng. Ngưỡng 0.5 cố định, không calibration. Cùng inner
split, tiêu chí PR-AUC hình thang và quy tắc hòa; chi phí tính toán khác nhau.
Mỗi mức phương sai PCA tự chọn k trên train tương ứng, k có thể khác giữa fold.

Quét k là khảo sát, không dùng điểm outer cao nhất làm bằng chứng hiệu năng
độc lập sau chọn k. Baseline score hằng có PR-AUC hình thang phụ thuộc endpoint;
đọc cùng AP và counts. Các fold có phụ thuộc. Chưa đánh giá test cuối, khảo sát
BMI hoặc chạy Wilcoxon. Thời gian row gồm tuning/final model, còn cache projection
được tính dùng chung; đây không phải benchmark thời gian công bằng giữa mô hình.

Chi tiết: `docs/notes/TRI_14_THI_NGHIEM.md` và `experiments/README.md`.
