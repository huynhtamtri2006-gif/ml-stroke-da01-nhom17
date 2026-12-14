"""DA01-024 cục bộ: Brier/reliability/PAVA tự viết bằng NumPy.

Không đọc CSV hoặc fit classifier. Caller phải tách model-fit / calibration /
threshold-validation / outer evaluation; không truyền outer evaluation vào fit.
Mặc định calibration không dùng lại class weights của classifier balanced.
"""

import numpy as np


def _probabilities(values):
    values = np.asarray(values)
    if (values.ndim != 1 or not values.size or values.dtype.kind not in "biuf"
            or not np.isfinite(values).all() or ((values < 0) | (values > 1)).any()):
        raise ValueError("Xác suất phải là vector số không rỗng, hữu hạn trong [0,1].")
    return values.astype(float, copy=True)


def _paired(y_true, probabilities):
    p = _probabilities(probabilities)
    y = np.asarray(y_true)
    if y.shape != p.shape or y.dtype.kind not in "biuf" or not np.isin(y, [0,1]).all():
        raise ValueError("Nhãn phải cùng kích thước xác suất, chỉ gồm 0/1.")
    return y.astype(float, copy=True), p


def _weights(sample_weight, n):
    if sample_weight is None:
        return np.ones(n)
    w = np.asarray(sample_weight)
    if (w.shape != (n,) or w.dtype.kind not in "biuf" or not np.isfinite(w).all()
            or (w <= 0).any()):
        raise ValueError("Trọng số phải hữu hạn, dương và cùng số mẫu; không nhận trọng số 0.")
    # Chia cùng hằng số giữ nguyên nghiệm, tránh tràn khi tổng trọng số lớn.
    w = w.astype(float, copy=True)
    w /= w.max()
    if (w == 0).any():
        raise ValueError("Tỷ lệ trọng số quá lớn gây underflow; cần kiểm tra dữ liệu.")
    return w


def brier_score(y_true, probabilities, sample_weight=None):
    """Binary Brier = mean((p-y)^2), miền [0,1]; không nhân đôi theo hai lớp."""
    y, p = _paired(y_true, probabilities)
    w = _weights(sample_weight, len(y))
    return float(np.dot(w, (p-y)**2)/w.sum())


def reliability_table(y_true, probabilities, n_bins=10):
    """Các bin đều trên [0,1], không fit lại biên theo tập đang chấm.

    Bin đầu [0,1/n_bins], các bin sau (lower,upper]; score ở biên thuộc bin
    bên trái, tương thích calibration_curve(strategy='uniform'). Giữ bin rỗng:
    n=0, mean_probability/fraction_positive/brier=None, không ghi số 0 giả.
    Counts và tỷ lệ không dùng class weights hoặc sample weights.
    """
    y, p = _paired(y_true, probabilities)
    if type(n_bins) is not int or n_bins < 1:
        raise ValueError("Số bin phải là số nguyên dương.")
    edges = np.linspace(0., 1., n_bins+1)
    ids = np.searchsorted(edges[1:-1], p, side="left")
    counts = np.bincount(ids, minlength=n_bins)
    positives = np.bincount(ids, weights=y, minlength=n_bins)
    sums = np.bincount(ids, weights=p, minlength=n_bins)
    errors = np.bincount(ids, weights=(p-y)**2, minlength=n_bins)
    return [{"bin_id": i, "lower": float(edges[i]), "upper": float(edges[i+1]),
             "closed": "both" if i == 0 else "right", "n": int(counts[i]),
             "n_positive": int(positives[i]),
             "mean_probability": float(sums[i]/counts[i]) if counts[i] else None,
             "fraction_positive": float(positives[i]/counts[i]) if counts[i] else None,
             "brier": float(errors[i]/counts[i]) if counts[i] else None} for i in range(n_bins)]


class PAVACalibrator:
    """Isotonic tăng: min sum w_i*(q(score_i)-y_i)^2, q không giảm.

    fit chỉ nhận scores/labels của calibration. predict chỉ nhận scores mới,
    nội suy tuyến tính giữa các score duy nhất và clip ở hai đầu miền đã fit.
    Score đầu vào phải trong [0,1]. Nhãn calibration một lớp hoặc score hằng
    vẫn có nghiệm; runner thực nghiệm cần báo rõ số mẫu/lớp, không gọi đó là
    minh chứng hiệu chuẩn đáng tin cậy. Lõi không gọi sklearn.
    """

    def __init__(self):
        self.x_thresholds_ = None
        self.y_thresholds_ = None
        self.n_fit_ = None

    def fit(self, scores_calibration, y_calibration, sample_weight=None):
        self.x_thresholds_ = self.y_thresholds_ = self.n_fit_ = None
        y, p = _paired(y_calibration, scores_calibration)
        weights = _weights(sample_weight, len(y))
        order = np.argsort(p, kind="stable")
        p, y, weights = p[order], y[order], weights[order]
        unique, starts = np.unique(p, return_index=True)
        mass = np.add.reduceat(weights, starts)
        positive_mass = np.add.reduceat(weights*y, starts)
        # Khối: chỉ số đầu/cuối trên unique, tổng trọng số, tổng w*y.
        stack = []
        for i, (w, positive) in enumerate(zip(mass, positive_mass)):
            stack.append([i, i, float(w), float(positive)])
            while len(stack) > 1 and stack[-2][3]/stack[-2][2] > stack[-1][3]/stack[-1][2]:
                right, left = stack.pop(), stack.pop()
                stack.append([left[0], right[1], left[2]+right[2], left[3]+right[3]])
        fitted = np.empty(len(unique))
        for start, stop, w, positive in stack:
            fitted[start:stop+1] = positive/w
        if not np.isfinite(fitted).all() or (np.diff(fitted) < 0).any():
            raise RuntimeError("Không tìm được ánh xạ PAVA hữu hạn, không giảm.")
        self.x_thresholds_, self.y_thresholds_ = unique.copy(), fitted.copy()
        self.n_fit_ = len(y)
        return self

    def predict(self, scores):
        if self.x_thresholds_ is None:
            raise RuntimeError("Cần fit PAVA trên calibration trước khi predict.")
        scores = _probabilities(scores)
        return np.interp(scores, self.x_thresholds_, self.y_thresholds_,
                         left=self.y_thresholds_[0], right=self.y_thresholds_[-1])

    def to_dict(self):
        """Tham số số học cho save/load sau này; không chứa hồ sơ hoặc nhãn."""
        if self.x_thresholds_ is None:
            raise RuntimeError("PAVA chưa fit.")
        return {"schema_version": 1, "method": "pava_linear_clip", "n_fit": self.n_fit_,
                "x_thresholds": self.x_thresholds_.tolist(), "y_thresholds": self.y_thresholds_.tolist()}

    @classmethod
    def from_dict(cls, payload):
        if (not isinstance(payload, dict) or set(payload) != {"schema_version", "method", "n_fit", "x_thresholds", "y_thresholds"}
                or type(payload["schema_version"]) is not int or payload["schema_version"] != 1
                or payload["method"] != "pava_linear_clip"):
            raise ValueError("Không hỗ trợ cấu trúc tham số PAVA này.")
        x, y = _probabilities(payload["x_thresholds"]), _probabilities(payload["y_thresholds"])
        if (x.shape != y.shape or (np.diff(x) <= 0).any() or (np.diff(y) < 0).any()
                or type(payload["n_fit"]) is not int or payload["n_fit"] < len(x)):
            raise ValueError("Tham số PAVA sai thứ tự/số mẫu/kích thước.")
        model = cls()
        model.x_thresholds_, model.y_thresholds_, model.n_fit_ = x, y, payload["n_fit"]
        return model


if __name__ == "__main__":
    # Hai nhóm mẫu tổng hợp riêng, không đọc CSV Stroke hoặc hiện vật ứng dụng.
    p_cal, y_cal = [.1, .4, .6, .9], [0, 1, 0, 1]
    p_eval, y_eval = [.2, .5, .8], [0, 1, 1]
    model = PAVACalibrator().fit(p_cal, y_cal)
    calibrated = model.predict(p_eval)
    print("DA01-024 CỤC BỘ — VÍ DỤ TỔNG HỢP, không phải kết quả Stroke.")
    print("Calibration: 4 mẫu; evaluation khác: 3 mẫu. Không đọc test cuối.")
    print("PAVA tại các score calibration:", model.predict(p_cal).tolist())
    print("Score evaluation sau hiệu chuẩn:", np.round(calibrated, 6).tolist())
    print(f"Brier evaluation trước / sau: {brier_score(y_eval, p_eval):.6f} / {brier_score(y_eval, calibrated):.6f}")
    print("Reliability sau hiệu chuẩn (4 bin):")
    for row in reliability_table(y_eval, calibrated, n_bins=4):
        print(row)
    print("Ví dụ này không chứng minh hiệu chuẩn luôn cải thiện trên dữ liệu mới.")
    print("Chưa nối ứng dụng, chưa chạy DA01-026, chưa push GitHub.")
