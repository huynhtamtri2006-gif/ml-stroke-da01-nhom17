"""Cấu hình bộ chia CV dùng chung; không thay seed để chọn kết quả đẹp."""

from data.chia_du_lieu import SEED

SO_FOLD = 5
SEEDS_CV = tuple(SEED + i for i in range(5))

# Cấu hình cố định cho runner kiểm tra luồng, không chọn theo outer evaluation.
LOGISTIC_CO_DINH = {
    "l2": .1, "class_weight": "balanced", "max_iter": 20000, "tol": 1e-7,
}
NGUONG_CO_DINH = .5

# DA01-018: cùng 3 ứng viên x 3 inner fold cho mỗi họ mô hình có tuning.
# Thứ tự là quy tắc hòa: ưu tiên ứng viên đứng trước, không xem outer evaluation.
INNER_FOLDS = 3
BASELINE_GRIDS = {
    "always_negative": [{}],
    "logistic_numpy_unweighted": [{"l2": v} for v in (.01, .1, 1.)],
    "logistic_sklearn_balanced": [{"l2": v} for v in (.01, .1, 1.)],
    "random_forest_balanced": [
        {"max_depth": depth, "min_samples_leaf": 5} for depth in (8, 16, None)
    ],
}
RF_N_ESTIMATORS = 100

# DA01-020: cùng L2 grid cho weighted LR full/PCA/LDA, ridge LDA đặt trước.
L2_GRID = (.01, .1, 1.)
PCA_VARIANCE_TARGETS = (.80, .90, .95)
LDA_RIDGE_CV = 1e-6
