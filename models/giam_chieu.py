"""PCA tự viết bằng NumPy SVD, học trung bình và hướng chiếu từ train.

Phân công theo kế hoạch: Cao Minh Luân (DA01-012).
Triển khai trong phiên làm việc của Trí, có AI hỗ trợ.
"""

import numpy as np


class PCANumpy:
    """PCA có centering, không tự chuẩn hóa hoặc whitening.

    Đầu vào phải được xử lý thiếu/mã hóa/chuẩn hóa từ train trước đó.
    Giữ các chiều phương sai bằng 0 nếu k yêu cầu; không tự thay đổi k.
    """

    def __init__(self, n_components=2):
        self.n_components = n_components
        self._xoa_trang_thai()

    def _xoa_trang_thai(self):
        self.mean_ = None
        self.components_ = None
        self.singular_values_ = None
        self.explained_variance_ = None
        self.explained_variance_ratio_ = None
        self.n_features_in_ = None
        self.n_samples_ = None
        self.n_components_ = None
        self.rank_ = None

    @staticmethod
    def _ma_tran(X):
        X = np.asarray(X, dtype=float)
        if X.ndim != 2 or min(X.shape) == 0 or not np.isfinite(X).all():
            raise ValueError("Đầu vào phải là ma trận số hữu hạn, không rỗng.")
        return X

    def fit(self, X):
        self._xoa_trang_thai()
        X = self._ma_tran(X)
        n, d = X.shape
        if n < 2:
            raise ValueError("PCA cần ít nhất hai mẫu train để tính phương sai.")
        k = min(n, d) if self.n_components is None else self.n_components
        if (isinstance(k, (bool, np.bool_)) or not isinstance(k, (int, np.integer))
                or not 1 <= k <= min(n, d)):
            raise ValueError("n_components phải là số nguyên trong [1, min(n_train, n_features)] hoặc None.")
        mean = X.mean(axis=0)
        centered = X - mean
        if not np.isfinite(centered).all():
            raise ValueError("Centering bị tràn; kiểm tra độ lớn dữ liệu.")
        _, singular_values, vt = np.linalg.svd(centered, full_matrices=False)
        variance = singular_values**2 / (n - 1)
        total = float(variance.sum())
        if not np.isfinite(total) or total <= 0:
            raise ValueError("Train không có tổng phương sai hữu hạn và dương.")
        # Quy ước dấu để dễ đọc; dấu không làm thay đổi không gian PCA.
        components = vt[:k].copy()
        biggest = np.argmax(np.abs(components), axis=1)
        signs = np.sign(components[np.arange(k), biggest])
        components *= signs[:, None]
        tol = max(n, d) * np.finfo(float).eps * singular_values[0]
        self.mean_ = mean.copy()
        self.components_ = components
        self.singular_values_ = singular_values[:k].copy()
        self.explained_variance_ = variance[:k].copy()
        self.explained_variance_ratio_ = variance[:k] / total
        self.n_features_in_, self.n_samples_, self.n_components_ = d, n, int(k)
        self.rank_ = int((singular_values > tol).sum())
        return self

    def _can_fit(self):
        if self.components_ is None:
            raise RuntimeError("Cần fit PCA trên train trước khi biến đổi.")

    def transform(self, X):
        self._can_fit()
        X = self._ma_tran(X)
        if X.shape[1] != self.n_features_in_:
            raise ValueError("Số đặc trưng đầu vào không khớp train.")
        Z = (X - self.mean_) @ self.components_.T
        if not np.isfinite(Z).all():
            raise ValueError("Phép chiếu bị tràn.")
        return Z

    def inverse_transform(self, Z):
        self._can_fit()
        Z = self._ma_tran(Z)
        if Z.shape[1] != self.n_components_:
            raise ValueError("Số chiều Z không khớp PCA đã fit.")
        X = Z @ self.components_ + self.mean_
        if not np.isfinite(X).all():
            raise ValueError("Khôi phục dữ liệu bị tràn.")
        return X


class LDANumpy:
    """Fisher LDA nhị phân: chiếu về một chiều, không phải bộ phân loại.

    C = S_W/n dùng prior thực nghiệm n_lớp/n. Hướng giải
    (C + ridge*I)w = mean_1 - mean_0, rồi chuẩn hóa độ dài bằng 1.
    ridge=0 dùng giả nghịch đảo trên không gian có phương sai trong lớp.
    """

    def __init__(self, ridge=0.0):
        self.ridge = ridge
        self._xoa_trang_thai()

    def _xoa_trang_thai(self):
        self.mean_ = None
        self.class_means_ = None
        self.class_counts_ = None
        self.priors_ = None
        self.classes_ = None
        self.scatter_within_ = None
        self.scatter_between_ = None
        self.within_covariance_ = None
        self.components_ = None
        self.n_features_in_ = None
        self.rank_ = None

    def fit(self, X, y):
        self._xoa_trang_thai()
        if (isinstance(self.ridge, (bool, np.bool_))
                or not isinstance(self.ridge, (int, float, np.integer, np.floating))
                or not np.isfinite(self.ridge) or self.ridge < 0):
            raise ValueError("ridge phải là số hữu hạn không âm.")
        X = PCANumpy._ma_tran(X)
        y = np.asarray(y)
        if y.shape != (len(X),) or not np.isin(y, [0, 1]).all():
            raise ValueError("y phải cùng số dòng X và chỉ có nhãn 0/1.")
        counts = np.array([(y == c).sum() for c in [0, 1]])
        if (counts < 2).any():
            raise ValueError("Demo LDA cần ít nhất hai mẫu train ở mỗi lớp.")
        means = np.array([X[y == c].mean(axis=0) for c in [0, 1]])
        mean = X.mean(axis=0)
        sw = np.zeros((X.shape[1], X.shape[1]))
        sb = np.zeros_like(sw)
        for c in [0, 1]:
            centered = X[y == c] - means[c]
            sw += centered.T @ centered
            delta_c = means[c] - mean
            sb += counts[c] * np.outer(delta_c, delta_c)
        covariance = sw / len(X)
        delta = means[1] - means[0]
        if not np.isfinite(covariance).all() or not np.isfinite(delta).all() or not np.isfinite(sb).all():
            raise ValueError("Scatter/trung bình bị tràn; kiểm tra dữ liệu.")
        if np.linalg.norm(delta) == 0:
            raise ValueError("Hai lớp có cùng trung bình; không có hướng Fisher phân biệt.")
        values, vectors = np.linalg.eigh(covariance)
        values = np.maximum(values, 0.)
        cutoff = max(X.shape) * np.finfo(float).eps * values.max()
        positive = values > cutoff
        rank = int(positive.sum())
        if self.ridge > 0:
            direction = vectors @ ((vectors.T @ delta) / (values + self.ridge))
        else:
            supported = vectors[:, positive]
            residual = delta - supported @ (supported.T @ delta)
            if rank == 0 or np.linalg.norm(residual) > 1e-10 * max(1., np.linalg.norm(delta)):
                raise ValueError("Chênh lệch trung bình có phần trong không gian null của scatter; cần ridge dương.")
            direction = supported @ ((supported.T @ delta) / values[positive])
        norm = np.linalg.norm(direction)
        if not np.isfinite(norm) or norm == 0:
            raise ValueError("Không tìm được hướng LDA hữu hạn khác 0.")
        direction /= norm
        # Chọn chiều dương hướng từ trung bình lớp 0 sang lớp 1.
        if direction @ delta < 0:
            direction *= -1
        self.mean_, self.class_means_ = mean.copy(), means.copy()
        self.class_counts_, self.priors_ = counts.copy(), counts / counts.sum()
        self.classes_ = np.array([0, 1])
        self.scatter_within_, self.scatter_between_ = sw, sb
        self.within_covariance_ = covariance
        self.components_ = direction[None, :]
        self.n_features_in_, self.rank_ = X.shape[1], rank
        return self

    def transform(self, X):
        if self.components_ is None:
            raise RuntimeError("Cần fit LDA bằng train và nhãn train trước.")
        X = PCANumpy._ma_tran(X)
        if X.shape[1] != self.n_features_in_:
            raise ValueError("Số đặc trưng không khớp LDA đã fit.")
        Z = (X - self.mean_) @ self.components_.T
        if not np.isfinite(Z).all():
            raise ValueError("Phép chiếu LDA bị tràn.")
        return Z


if __name__ == "__main__":
    # Bốn điểm có phương sai lớn hơn theo trục x; không dùng CSV Stroke.
    X = np.array([[-2., 0.], [2., 0.], [0., -1.], [0., 1.]]) + [10., -3.]
    pca = PCANumpy(n_components=1).fit(X)
    Z = pca.transform(X)
    print("PCA MINH HỌA, chưa dùng CSV Stroke.")
    print("Trung bình học từ train:", pca.mean_)
    print("Hướng chiếu:", pca.components_)
    print("Tỷ lệ phương sai giữ lại:", pca.explained_variance_ratio_)
    print("Kích thước trước/sau:", X.shape, "→", Z.shape)
    print("Dữ liệu sau chiếu:\n", Z)
    print("Khôi phục gần đúng:\n", pca.inverse_transform(Z))
