"""Ví dụ nhỏ báo tiến độ và dừng Logistic; chưa chạy tác vụ nền/API."""

from threading import Event

import numpy as np

from models.logistic import DungHuanLuyen, LogisticNumpy


if __name__ == "__main__":
    X = np.array([[-1., 0.], [0., 1.], [1., 1.]])
    y = np.array([0, 0, 1])
    print("VÍ DỤ TIẾN ĐỘ/DỪNG, chưa dùng CSV Stroke hoặc chạy nền.")

    def hien_tien_do(info):
        if info["iteration"] % 50 == 0:
            print(f"Bước {info['iteration']}: loss={info['loss']:.6f}")

    model = LogisticNumpy(class_weight="balanced")
    model.fit(X, y, on_progress=hien_tien_do, max_seconds=10.)
    print("Huấn luyện xong; hội tụ:", model.converged_)
    print("Số bước:", model.n_iter_)

    stop = Event()

    def yeu_cau_dung(info):
        if info["iteration"] == 5:
            print("Gửi yêu cầu dừng tại bước 5.")
            stop.set()

    cancelled = LogisticNumpy(class_weight="balanced")
    try:
        cancelled.fit(X, y, on_progress=yeu_cau_dung, should_stop=stop.is_set)
    except DungHuanLuyen as error:
        print(error)
    print("Mô hình bị dừng chưa có hệ số:", cancelled.coef_ is None)
