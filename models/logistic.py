"""Weighted Logistic bằng NumPy: loss, gradient và gradient descent.

Phân công theo kế hoạch: Cao Minh Luân (DA01-008/010).
Triển khai trong phiên của Trí, có AI hỗ trợ; chưa ghi nhận Luân thực hiện.
"""

import numpy as np
import warnings
from time import perf_counter


class DungHuanLuyen(RuntimeError):
    """Tác vụ nhận yêu cầu dừng; mô hình đang học không được công bố là đã fit."""


def sigmoid(z):
    """Tính xác suất ổn định, tránh exp tràn với logit âm rất lớn."""
    z = np.asarray(z, dtype=float)
    if not np.isfinite(z).all():
        raise ValueError("Logit phải hữu hạn.")
    p = np.empty_like(z)
    duong = z >= 0
    p[duong] = 1.0 / (1.0 + np.exp(-z[duong]))
    exp_z = np.exp(z[~duong])
    p[~duong] = exp_z / (1.0 + exp_z)
    return p


def trong_so_can_bang(y):
    """n/(2*n_lop), tính từ nhãn train; không dùng nhãn validation/test."""
    y = np.asarray(y)
    if y.ndim != 1 or y.size == 0 or not np.isin(y, [0, 1]).all():
        raise ValueError("y phải là vector nhãn 0/1 không rỗng.")
    dem = np.bincount(y.astype(int), minlength=2)
    if (dem == 0).any():
        raise ValueError("Cần đủ hai lớp để tính trọng số cân bằng.")
    return y.size / (2.0 * dem[y.astype(int)])


def loss_va_gradient(X, y, w, b, l2=0.0, sample_weight=None):
    """J = sum(s_i*BCE_i)/sum(s_i) + l2/2 * ||w||².

    Không phạt bias b. Trả (loss, gradient_w, gradient_b).
    X phải là ma trận đã tiền xử lý, không gồm id hoặc nhãn.
    """
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    w = np.asarray(w, dtype=float)
    if X.ndim != 2 or min(X.shape) == 0:
        raise ValueError("X phải là ma trận không rỗng.")
    if y.shape != (X.shape[0],) or w.shape != (X.shape[1],):
        raise ValueError("Kích thước X, y và w không khớp.")
    if not np.isfinite(X).all() or not np.isfinite(w).all() or not np.isin(y, [0, 1]).all():
        raise ValueError("X/w phải hữu hạn; y chỉ gồm 0 và 1.")
    if np.ndim(b) != 0 or not np.isfinite(b):
        raise ValueError("Bias phải là số hữu hạn.")
    if np.ndim(l2) != 0 or not np.isfinite(l2) or l2 < 0:
        raise ValueError("L2 phải hữu hạn và không âm.")
    s = np.ones(X.shape[0]) if sample_weight is None else np.asarray(sample_weight, dtype=float)
    if s.shape != y.shape or not np.isfinite(s).all() or (s < 0).any():
        raise ValueError("Trọng số phải cùng kích thước y, hữu hạn và không âm.")
    tong = s.sum()
    if not np.isfinite(tong) or tong <= 0:
        raise ValueError("Tổng trọng số phải hữu hạn và dương.")
    z = X @ w + b
    p = sigmoid(z)
    # BCE theo dấu nhãn, không log(sigmoid) hay trừ hai số logit lớn.
    bce = np.logaddexp(0.0, np.where(y == 1, -z, z))
    trong_so = s / tong
    loss = trong_so @ bce + 0.5 * l2 * (w @ w)
    sai_so = trong_so * (p - y)
    grad_w = X.T @ sai_so + l2 * w
    grad_b = sai_so.sum()
    if not np.isfinite(loss) or not np.isfinite(grad_w).all() or not np.isfinite(grad_b):
        raise ValueError("Loss/gradient bị tràn; kiểm tra dữ liệu và tham số.")
    return float(loss), grad_w, float(grad_b)


class LogisticNumpy:
    """Full-batch gradient descent, giảm bước bằng điều kiện Armijo.

    l2 dùng đúng quy ước của loss_va_gradient. class_weight nhận None hoặc
    'balanced'. fit bắt đầu lại từ 0; không dùng trạng thái lượt fit trước.
    """

    def __init__(self, l2=0.1, learning_rate=1.0, max_iter=10000,
                 tol=1e-7, class_weight=None):
        self.l2 = l2
        self.learning_rate = learning_rate
        self.max_iter = max_iter
        self.tol = tol
        self.class_weight = class_weight
        self._xoa_trang_thai()

    def _xoa_trang_thai(self):
        self.coef_ = None
        self.intercept_ = None
        self.classes_ = None
        self.n_features_in_ = None
        self.loss_history_ = []
        self.n_iter_ = 0
        self.converged_ = False
        self.gradient_norm_ = None

    def fit(self, X, y, *, on_progress=None, should_stop=None, max_seconds=None):
        """Huấn luyện; tùy chọn callback tiến độ, cờ dừng và hạn thời gian.

        Dừng theo cơ chế hợp tác ở biên vòng lặp, không ngắt giữa phép toán NumPy.
        Callback nhận số bước/loss thật; số bước tối đa không phải % hội tụ.
        """
        self._xoa_trang_thai()
        started = perf_counter()
        for hook in [on_progress, should_stop]:
            if hook is not None and not callable(hook):
                raise ValueError("Callback tiến độ/cờ dừng phải là hàm hoặc None.")
        if max_seconds is not None and (
            isinstance(max_seconds, (bool, np.bool_))
            or not isinstance(max_seconds, (int, float, np.integer, np.floating))
            or not np.isfinite(max_seconds) or max_seconds <= 0
        ):
            raise ValueError("max_seconds phải là số hữu hạn dương hoặc None.")

        def kiem_tra_dung():
            if should_stop is not None and should_stop():
                raise DungHuanLuyen("Đã dừng huấn luyện theo yêu cầu; không lưu mô hình dang dở.")
            if max_seconds is not None and perf_counter() - started >= max_seconds:
                raise TimeoutError("Huấn luyện vượt giới hạn thời gian; không lưu mô hình dang dở.")

        def bao_tien_do(iteration, current_loss, grad_w, grad_b):
            if on_progress is not None:
                on_progress({"iteration": iteration, "max_iter": int(self.max_iter),
                             "loss": float(current_loss),
                             "gradient_norm": float(np.linalg.norm(np.r_[grad_w, grad_b])),
                             "elapsed_seconds": perf_counter() - started})
        for ten in ["l2", "learning_rate", "tol"]:
            value = getattr(self, ten)
            if (isinstance(value, (bool, np.bool_)) or not np.isscalar(value)
                    or not isinstance(value, (int, float, np.integer, np.floating))
                    or not np.isfinite(value) or value < 0
                    or (ten != "l2" and value == 0)):
                raise ValueError(f"Tham số {ten} không hợp lệ.")
        if (isinstance(self.max_iter, (bool, np.bool_))
                or not isinstance(self.max_iter, (int, np.integer)) or self.max_iter < 1):
            raise ValueError("max_iter phải là số nguyên dương.")
        if self.class_weight not in (None, "balanced"):
            raise ValueError("class_weight chỉ nhận None hoặc 'balanced'.")
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=float)
        if X.ndim != 2 or min(X.shape) == 0 or y.shape != (X.shape[0],):
            raise ValueError("X/y sai kích thước hoặc rỗng.")
        if not np.isin(y, [0, 1]).all() or np.unique(y).size != 2:
            raise ValueError("Train phải có đủ hai lớp 0 và 1.")
        s = trong_so_can_bang(y) if self.class_weight == "balanced" else None
        w, b = np.zeros(X.shape[1]), 0.0
        kiem_tra_dung()
        loss, gw, gb = loss_va_gradient(X, y, w, b, self.l2, s)
        history = [loss]
        n_iter = 0
        bao_tien_do(n_iter, loss, gw, gb)
        for _ in range(self.max_iter):
            kiem_tra_dung()
            norm = float(np.linalg.norm(np.r_[gw, gb]))
            if norm <= self.tol:
                break
            step = self.learning_rate
            for _ in range(60):
                kiem_tra_dung()
                new_w, new_b = w - step * gw, b - step * gb
                try:
                    candidate = loss_va_gradient(X, y, new_w, new_b, self.l2, s)
                except ValueError:
                    candidate = None
                if candidate is not None and candidate[0] <= loss - 1e-4 * step * norm**2:
                    break
                step *= 0.5
            else:
                raise RuntimeError("Không tìm được bước giảm loss; mô hình chưa được lưu trạng thái fit.")
            w, b = new_w, float(new_b)
            loss, gw, gb = candidate
            history.append(loss)
            n_iter += 1
            bao_tien_do(n_iter, loss, gw, gb)
        kiem_tra_dung()
        norm = float(np.linalg.norm(np.r_[gw, gb]))
        self.coef_, self.intercept_ = w.copy(), b
        self.classes_ = np.array([0, 1])
        self.n_features_in_ = X.shape[1]
        self.loss_history_, self.n_iter_ = history, n_iter
        self.gradient_norm_ = norm
        self.converged_ = norm <= self.tol
        if not self.converged_:
            warnings.warn("Đã hết max_iter nhưng gradient chưa đạt tol; không được ghi đã hội tụ.",
                          RuntimeWarning, stacklevel=2)
        return self

    def predict_proba(self, X):
        """Hai cột P(lớp 0), P(lớp 1); không thay đổi mô hình hoặc dữ liệu."""
        if self.coef_ is None:
            raise RuntimeError("Cần fit mô hình trước khi dự đoán.")
        X = np.asarray(X, dtype=float)
        if X.ndim != 2 or X.shape[1] != self.n_features_in_ or not np.isfinite(X).all():
            raise ValueError("X dự đoán phải hữu hạn và khớp số đặc trưng train.")
        p = sigmoid(X @ self.coef_ + self.intercept_)
        return np.column_stack([1.0 - p, p])

    def predict(self, X, threshold=0.5):
        if (isinstance(threshold, (bool, np.bool_)) or not np.isscalar(threshold)
                or not isinstance(threshold, (int, float, np.integer, np.floating))
                or not np.isfinite(threshold) or not 0 <= threshold <= 1):
            raise ValueError("Ngưỡng phải là số hữu hạn trong [0, 1].")
        return (self.predict_proba(X)[:, 1] >= threshold).astype(int)


if __name__ == "__main__":
    X = np.array([[-1., 0.], [0., 1.], [1., 1.]])
    y = np.array([0, 0, 1])
    s = trong_so_can_bang(y)
    loss, gw, gb = loss_va_gradient(X, y, np.zeros(2), 0., l2=0.1, sample_weight=s)
    print("VÍ DỤ MINH HỌA loss/gradient; chưa huấn luyện trên CSV Stroke.")
    print("Trọng số mẫu:", s)
    print(f"Loss ban đầu: {loss:.6f}")
    print("Gradient w:", gw)
    print(f"Gradient bias: {gb:.6f}")
    model = LogisticNumpy(l2=0.1, class_weight="balanced").fit(X, y)
    print("\nHUẤN LUYỆN MINH HỌA, chưa dùng CSV Stroke.")
    print("Số bước cập nhật:", model.n_iter_)
    print("Đã hội tụ:", model.converged_)
    print(f"Loss sau học: {model.loss_history_[-1]:.6f}")
    print("Xác suất lớp 1:", model.predict_proba(X)[:, 1])
    print("Nhãn ở ngưỡng 0.5:", model.predict(X))
