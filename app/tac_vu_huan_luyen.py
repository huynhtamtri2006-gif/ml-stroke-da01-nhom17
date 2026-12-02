"""Một tác vụ huấn luyện demo trong luồng nền; trạng thái chỉ lưu trong RAM."""

from copy import deepcopy
import logging
from threading import Condition, Event, Thread
from time import monotonic
from uuid import uuid4

from models.huan_luyen_thu import huan_luyen_thu
from models.logistic import DungHuanLuyen


TRANG_THAI_CUOI = {"completed", "cancelled", "timed_out", "failed"}


class DangHuanLuyen(RuntimeError):
    pass


class QuanLyHuanLuyen:
    """Giới hạn một job, tối đa 10 trạng thái; không ghi/đổi gói dự đoán.

    Dùng một worker Uvicorn. Dừng/timeout hợp tác, không ngắt phép toán NumPy
    đang chạy. Giới hạn 25 giây không phải cam kết hard realtime.
    """

    def __init__(self, duong_dan_csv, file_chia, runner=huan_luyen_thu):
        self.csv, self.split, self.runner = duong_dan_csv, file_chia, runner
        self._condition = Condition()
        self._jobs = {}
        self._active = None
        self._closed = False

    def start(self, config):
        with self._condition:
            if self._closed:
                raise RuntimeError("Bộ quản lý đã đóng.")
            if self._active is not None:
                raise DangHuanLuyen("Đã có tác vụ đang chạy; hãy chờ hoặc yêu cầu dừng.")
            while len(self._jobs) >= 10:
                self._jobs.pop(next(iter(self._jobs)))
            job_id = uuid4().hex
            stop = Event()
            job = {"job_id": job_id, "status": "queued", "phase": "queued",
                   "history": [],
                   "config": dict(config), "progress": None, "result": None,
                   "message": "Đã nhận yêu cầu huấn luyện.", "elapsed_seconds": 0.}
            self._jobs[job_id] = {"view": job, "stop": stop, "started": monotonic()}
            self._active = job_id
            worker = Thread(target=self._run, args=(job_id,), daemon=True, name="da01-training-demo")
            try:
                worker.start()
            except Exception:
                self._jobs.pop(job_id)
                self._active = None
                raise
            return deepcopy(job)

    def _snapshot(self, record):
        view = deepcopy(record["view"])
        if view["status"] not in TRANG_THAI_CUOI:
            view["elapsed_seconds"] = monotonic() - record["started"]
        return view

    def get(self, job_id):
        with self._condition:
            return self._snapshot(self._jobs[job_id])

    def latest(self):
        with self._condition:
            if not self._jobs:
                return None
            return self._snapshot(self._jobs[next(reversed(self._jobs))])

    def cancel(self, job_id):
        with self._condition:
            record = self._jobs[job_id]
            if record["view"]["status"] not in TRANG_THAI_CUOI:
                record["stop"].set()
                record["view"].update(status="cancelling", message="Đã nhận yêu cầu dừng; đang chờ vòng lặp kết thúc.")
            return self._snapshot(record)

    def wait(self, job_id, timeout=5.):
        """Dùng trong kiểm thử/CLI; API chỉ đọc trạng thái và không chờ worker."""
        with self._condition:
            done = self._condition.wait_for(
                lambda: self._jobs[job_id]["view"]["status"] in TRANG_THAI_CUOI, timeout=timeout)
            if not done:
                raise TimeoutError("Chưa có trạng thái cuối trong thời gian chờ.")
            return self._snapshot(self._jobs[job_id])

    def close(self):
        with self._condition:
            self._closed = True
            for record in self._jobs.values():
                if record["view"]["status"] not in TRANG_THAI_CUOI:
                    record["stop"].set()

    def _run(self, job_id):
        with self._condition:
            record = self._jobs[job_id]
            config = record["view"]["config"].copy()
            stop, started = record["stop"], record["started"]
            if not stop.is_set():
                record["view"].update(status="running", phase="preprocessing", message="Đang chuẩn bị train/validation.")

        def check_stop():
            if stop.is_set():
                return True
            if monotonic() - started >= config["time_limit_seconds"]:
                raise TimeoutError("Tác vụ vượt giới hạn thời gian.")
            return False

        def progress(info):
            with self._condition:
                record["view"]["progress"] = {key: info[key] for key in ["iteration", "max_iter", "loss", "gradient_norm"]}
                history = record["view"]["history"]
                if not history or info["iteration"] != history[-1]["iteration"]:
                    history.append({"iteration": info["iteration"], "loss": info["loss"]})
                    if len(history) > 100:
                        del history[0]
                record["view"]["phase"] = "training"
                if not stop.is_set():
                    record["view"]["message"] = "Đang huấn luyện Logistic NumPy."

        status, result, message = "failed", None, "Huấn luyện chưa hoàn tất."
        try:
            if check_stop():
                raise DungHuanLuyen("Đã dừng.")
            _, _, report = self.runner(
                self.csv, self.split, l2=config["l2"], max_iter=config["max_iter"],
                class_weight=config["class_weight"], on_progress=progress, should_stop=check_stop,
                max_seconds=config["time_limit_seconds"], max_train_rows=5000,
            )
            if check_stop():
                raise DungHuanLuyen("Đã dừng.")
            result = {key: report[key] for key in [
                "scope", "source_sha256", "n_train", "n_validation", "n_test_used", "n_features",
                "config", "converged", "n_iter", "loss_initial", "loss_final", "validation_confusion_at_0_5",
            ]}
            c = result["validation_confusion_at_0_5"]
            # Derive per-class metrics from the exact confusion counts; no copied preprocessing.
            result["class_metrics"] = []
            for label, tp, fp, fn, support in ((0, c["tn"], c["fn"], c["fp"], c["tn"]+c["fp"]),
                                               (1, c["tp"], c["fp"], c["fn"], c["tp"]+c["fn"])):
                result["class_metrics"].append({"label": label, "support": support,
                    "precision": tp/(tp+fp) if tp+fp else 0., "recall": tp/(tp+fn) if tp+fn else 0.,
                    "f1": 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.})
            status, message = "completed", "Huấn luyện demo hoàn tất; không thay mô hình đang phục vụ dự đoán."
        except DungHuanLuyen:
            status, message = "cancelled", "Đã dừng; không lưu mô hình dang dở."
        except TimeoutError:
            status, message = "timed_out", "Đã hết thời gian cho phép; không lưu mô hình dang dở."
        except Exception:
            message = "Không hoàn tất huấn luyện. Kiểm tra dữ liệu, bản chia hoặc tăng số bước trong giới hạn."
            logging.getLogger(__name__).exception("Tác vụ huấn luyện demo thất bại.")
        finally:
            with self._condition:
                if stop.is_set():
                    status, result, message = "cancelled", None, "Đã dừng; không lưu mô hình dang dở."
                record["view"].update(status=status, result=result, message=message,
                                       phase="finished", elapsed_seconds=monotonic()-started)
                self._active = None
                self._condition.notify_all()
