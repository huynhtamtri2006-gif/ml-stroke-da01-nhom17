"use strict";

const byId = (id) => document.getElementById(id);
const form = byId("training-form");
const states = {
  queued: "Đang chờ", running: "Đang chạy", cancelling: "Đang dừng",
  completed: "Hoàn tất", cancelled: "Đã dừng", timed_out: "Hết thời gian", failed: "Thất bại"
};
const terminal = new Set(["completed", "cancelled", "timed_out", "failed"]);
const number = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 6 });
byId("train-confusion").addEventListener("click",event=>{
  const button=event.target.closest("button[data-cell]");if(!button||!job?.result)return;
  const meanings={tn:"Nhãn thật 0, dự đoán 0: âm đúng",fp:"Nhãn thật 0, dự đoán 1: báo nhầm",fn:"Nhãn thật 1, dự đoán 0: bỏ sót",tp:"Nhãn thật 1, dự đoán 1: dương đúng"};
  byId("train-cell-detail").textContent=`${meanings[button.dataset.cell]} — ${job.result.validation_confusion_at_0_5[button.dataset.cell]} mẫu.`;
});
let job = null;
let busy = false;
let polling = false;
let recovering = true;
let timer = null;

function message(value, kind = "info") {
  byId("training-status").textContent = value;
  byId("training-status").dataset.kind = kind;
}

function controls() {
  const active = job !== null && !terminal.has(job.status);
  byId("training-fields").disabled = busy || recovering || active;
  byId("train-start").disabled = busy || recovering || active;
  byId("train-stop").disabled = busy || recovering || !active || job.status === "cancelling";
  byId("train-refresh").disabled = busy || recovering || polling;
  form.setAttribute("aria-busy", String(busy || recovering));
}

async function request(path, options = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 8000);
  try {
    const response = await fetch(path, { ...options, cache: "no-store", signal: controller.signal });
    const data = await response.json();
    if (!response.ok) {
      let detail = typeof data.detail === "string" ? data.detail : "Máy chủ chưa xử lý được yêu cầu.";
      if (response.status === 422 && Array.isArray(data.detail)) {
        detail = `Kiểm tra cấu hình: ${data.detail.map((error) => error.loc.slice(1).join(".")).join(", ")}.`;
      }
      const error = new Error(detail);
      error.status = response.status;
      throw error;
    }
    return data;
  } catch (error) {
    if (error.name === "AbortError" || error instanceof TypeError) {
      throw new Error("Không đọc được phản hồi máy chủ. Bấm Tải lại trạng thái để kiểm tra; tác vụ có thể vẫn đang chạy.");
    }
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

function render(snapshot) {
  if (!snapshot || typeof snapshot.job_id !== "string" || !Object.hasOwn(states, snapshot.status)) {
    throw new Error("Phản hồi tác vụ không hợp lệ.");
  }
  // Không để phản hồi 'đang dừng' đến chậm ghi đè trạng thái đã kết thúc.
  if (job && job.job_id === snapshot.job_id && terminal.has(job.status) && !terminal.has(snapshot.status)) return;
  job = snapshot;
  const text = (id, value) => { byId(id).textContent = value; };
  byId("training-job").hidden = false;
  text("train-job-id", job.job_id);
  text("train-state", states[job.status]);
  text("train-job-config", `L2 ${number.format(job.config.l2)}; ${job.config.class_weight === "balanced" ? "cân bằng lớp" : "không trọng số"}; tối đa ${number.format(job.config.time_limit_seconds)} giây`);
  const iteration = job.progress ? job.progress.iteration : 0;
  text("train-steps", `${number.format(iteration)} / ${number.format(job.config.max_iter)}`);
  text("train-loss", job.progress ? number.format(job.progress.loss) : "Chưa có cập nhật");
  text("train-elapsed", `${number.format(job.elapsed_seconds)} giây`);
  text("train-log",(job.history||[]).map(r=>`Bước ${r.iteration}: loss ${number.format(r.loss)}`).join("\n")||"Chưa có cập nhật loss.");
  text("train-cell-detail","");
  byId("train-budget").max = job.config.max_iter;
  byId("train-budget").value = iteration;
  byId("training-result").hidden = true;
  if (job.status === "completed" && job.result) {
    const result = job.result;
    text("train-converged", result.converged ? "Đã hội tụ" : "Chưa hội tụ");
    text("train-counts", `${number.format(result.n_train)} / ${number.format(result.n_validation)}`);
    text("train-test-used", number.format(result.n_test_used));
    text("train-feature-count", number.format(result.n_features));
    text("train-loss-change", `${number.format(result.loss_initial)} → ${number.format(result.loss_final)}`);
    for (const key of ["tn", "fp", "fn", "tp"]) text(`train-${key}`, number.format(result.validation_confusion_at_0_5[key]));
    byId("train-class-metrics").replaceChildren(...(result.class_metrics||[]).map(r=>{const tr=document.createElement("tr");for(const value of [r.label,number.format(r.precision),number.format(r.recall),number.format(r.f1),r.support]){const td=document.createElement("td");td.textContent=value;tr.append(td);}return tr;}));
    for(const b of byId("train-confusion").querySelectorAll("button"))b.textContent=`${b.dataset.cell.toUpperCase()}: ${result.validation_confusion_at_0_5[b.dataset.cell]}`;
    byId("training-result").hidden = false;
  }
  message(job.message, ["failed", "timed_out"].includes(job.status) ? "error" : "info");
  controls();
}

function schedule() {
  clearTimeout(timer);
  if (job && !terminal.has(job.status)) timer = setTimeout(readJob, 400);
}

async function readLatest() {
  recovering = true;
  clearTimeout(timer);
  controls();
  try {
    const data = await request("/api/huan-luyen");
    if (data.job) {
      render(data.job);
      schedule();
    } else {
      job = null;
      byId("training-job").hidden = true;
      byId("training-result").hidden = true;
      message("Chưa có tác vụ trong phiên máy chủ. Bạn có thể bắt đầu huấn luyện.");
    }
  } catch (error) {
    message(error.message, "error");
  } finally {
    recovering = false;
    controls();
  }
}

async function readJob() {
  if (!job || polling || busy) return;
  polling = true;
  const jobId = job.job_id;
  controls();
  try {
    const snapshot = await request(`/api/huan-luyen/${encodeURIComponent(jobId)}`);
    if (job && job.job_id === jobId) {
      render(snapshot);
      schedule();
    }
  } catch (error) {
    if (error.status === 404) {
      job = null;
      byId("training-job").hidden = true;
      byId("training-result").hidden = true;
    }
    message(error.message, "error");
    // Dừng polling khi lỗi mạng; người dùng chủ động tải lại để tiếp tục theo dõi.
  } finally {
    polling = false;
    controls();
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!form.reportValidity() || busy || (job && !terminal.has(job.status))) return;
  const fields = new FormData(form);
  const config = {
    l2: Number(fields.get("l2")), max_iter: Number(fields.get("max_iter")),
    class_weight: fields.get("class_weight") === "none" ? null : "balanced",
    time_limit_seconds: Number(fields.get("time_limit_seconds"))
  };
  busy = true;
  clearTimeout(timer);
  byId("training-result").hidden = true;
  controls();
  message("Đang gửi yêu cầu huấn luyện…");
  try {
    const snapshot = await request("/api/huan-luyen", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(config)
    });
    render(snapshot);
    schedule();
  } catch (error) {
    message(error.message, "error");
    // Kể cả khi POST mất phản hồi hoặc có job khác, đọc lại để tránh tạo trùng.
    await readLatest();
  } finally {
    busy = false;
    controls();
  }
});

byId("train-stop").addEventListener("click", async () => {
  if (!job || busy || terminal.has(job.status)) return;
  busy = true;
  clearTimeout(timer);
  controls();
  try {
    const snapshot = await request(`/api/huan-luyen/${encodeURIComponent(job.job_id)}/dung`, { method: "POST" });
    render(snapshot);
    schedule();
  } catch (error) {
    message(error.message, "error");
  } finally {
    busy = false;
    controls();
  }
});

byId("train-refresh").addEventListener("click", () => {
  clearTimeout(timer);
  if (job) readJob(); else readLatest();
});
readLatest();
