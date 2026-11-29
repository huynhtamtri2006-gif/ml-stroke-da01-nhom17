"""Ví dụ Fisher LDA: sáu hồ sơ tổng hợp, hai biến, ba mẫu mỗi lớp."""

import numpy as np

from models.giam_chieu import LDANumpy


def tao_vi_du_lda():
    X = np.array([[1., 2.], [2., 1.], [2., 3.], [5., 5.], [6., 4.], [6., 6.]])
    y = np.array([0, 0, 0, 1, 1, 1])
    return X, y


if __name__ == "__main__":
    X, y = tao_vi_du_lda()
    lda = LDANumpy().fit(X, y)
    Z = lda.transform(X)
    print("LDA MINH HỌA: 6 hồ sơ tổng hợp, không phải CSV Stroke.")
    print("Số mẫu từng lớp:", lda.class_counts_)
    print("Trung bình từng lớp:\n", lda.class_means_)
    print("Scatter trong lớp:\n", lda.scatter_within_)
    print("Hướng chiếu LDA:", lda.components_)
    print("Kích thước trước/sau:", X.shape, "→", Z.shape)
    print("Tọa độ sau chiếu:", np.round(Z[:, 0], 6))
    print("Trung bình chiếu lớp 0:", round(float(Z[y == 0].mean()), 6))
    print("Trung bình chiếu lớp 1:", round(float(Z[y == 1].mean()), 6))
    print("Tọa độ LDA không phải xác suất hoặc nhãn dự đoán.")
