"""Metrics nhị phân tự viết bằng NumPy; PR-AUC hình thang khác AP."""

import numpy as np


def _nhan(y):
    y = np.asarray(y)
    if y.ndim != 1 or not y.size or not np.isin(y, [0, 1]).all():
        raise ValueError("Nhãn phải là vector không rỗng, chỉ gồm 0/1.")
    return y.astype(np.int64)


def _diem(y, scores):
    y = _nhan(y)
    scores = np.asarray(scores, dtype=float)
    if scores.shape != y.shape or not np.isfinite(scores).all():
        raise ValueError("Điểm phải hữu hạn và cùng kích thước nhãn.")
    return y, scores


def chi_so_phan_loai(y_true, y_pred):
    """Precision/recall/F1 cho lớp 1; mẫu số bằng 0 thì trả 0."""
    y_true, y_pred = _nhan(y_true), _nhan(y_pred)
    if y_true.shape != y_pred.shape:
        raise ValueError("Nhãn thật và dự đoán phải cùng kích thước.")
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    tn = int(((y_true == 0) & (y_pred == 0)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    return {
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": tp/(tp+fp) if tp+fp else 0.,
        "recall": tp/(tp+fn) if tp+fn else 0.,
        "f1": 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.,
    }


def duong_precision_recall(y_true, scores):
    """Trả precision, recall, thresholds với threshold tăng dần.

    Dự đoán dương khi score >= threshold. Gom toàn bộ điểm bằng nhau trước
    tính TP/FP. Thêm endpoint precision=1, recall=0, không có threshold tương ứng.
    Không có nhãn dương thì báo lỗi để runner không ghi một AUC gây hiểu nhầm.
    """
    y, scores = _diem(y_true, scores)
    positives = int(y.sum())
    if positives == 0:
        raise ValueError("Không có mẫu lớp 1 để tính recall/PR-AUC; kiểm tra bộ chia.")
    order = np.argsort(-scores, kind="stable")
    sorted_scores, sorted_y = scores[order], y[order]
    group_ends = np.r_[np.flatnonzero(sorted_scores[:-1] != sorted_scores[1:]), y.size-1]
    tp = np.cumsum(sorted_y)[group_ends]
    predicted_positive = group_ends + 1
    precision = tp / predicted_positive
    recall = tp / positives
    return np.r_[precision[::-1], 1.], np.r_[recall[::-1], 0.], sorted_scores[group_ends][::-1]


def pr_auc_hinh_thang(y_true, scores):
    """Tích phân hình thang theo recall tăng; dùng điểm số, không ngưỡng hóa trước."""
    precision, recall, _ = duong_precision_recall(y_true, scores)
    return float(np.trapezoid(precision[::-1], recall[::-1]))


def average_precision(y_true, scores):
    """AP không nội suy: tổng độ tăng recall nhân precision của đoạn đó."""
    precision, recall, _ = duong_precision_recall(y_true, scores)
    return float(-np.sum(np.diff(recall)*precision[:-1]))


def danh_gia_nhi_phan(y_true, scores, threshold=.5):
    y, scores = _diem(y_true, scores)
    if (isinstance(threshold, (bool, np.bool_))
            or not isinstance(threshold, (int, float, np.integer, np.floating))
            or not np.isfinite(threshold)):
        raise ValueError("Ngưỡng phải là số hữu hạn.")
    result = chi_so_phan_loai(y, (scores >= threshold).astype(int))
    result.update(threshold=float(threshold), pr_auc_trapezoid=pr_auc_hinh_thang(y, scores),
                  average_precision=average_precision(y, scores))
    return result


if __name__ == "__main__":
    y = np.array([0, 0, 1, 1])
    scores = np.array([.1, .4, .35, .8])
    result = danh_gia_nhi_phan(y, scores)
    print("METRICS MINH HỌA, chưa đánh giá CSV Stroke hoặc chạy CV.")
    print("TP / FP / TN / FN:", result["tp"], "/", result["fp"], "/", result["tn"], "/", result["fn"])
    for key in ["precision", "recall", "f1", "pr_auc_trapezoid", "average_precision"]:
        print(f"{key}: {result[key]:.6f}")
    print("PR-AUC hình thang và AP được lưu thành hai chỉ số riêng.")
