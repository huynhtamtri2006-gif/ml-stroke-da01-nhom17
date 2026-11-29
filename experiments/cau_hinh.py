"""Cấu hình bộ chia CV dùng chung; không thay seed để chọn kết quả đẹp."""

from data.chia_du_lieu import SEED

SO_FOLD = 5
SEEDS_CV = tuple(SEED + i for i in range(5))

# Cấu hình cố định cho runner kiểm tra luồng, không chọn theo outer evaluation.
LOGISTIC_CO_DINH = {
    "l2": .1, "class_weight": "balanced", "max_iter": 20000, "tol": 1e-7,
}
NGUONG_CO_DINH = .5
