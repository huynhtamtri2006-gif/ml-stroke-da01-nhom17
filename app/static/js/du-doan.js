"use strict";

const form = document.getElementById("prediction-form");
const status = document.getElementById("prediction-status");
const submit = document.getElementById("predict-submit");
const example = document.getElementById("fill-example");
const bmiMissing = document.getElementById("bmi-missing");
const bmi = document.getElementById("bmi");
const result = document.getElementById("prediction-result");
const fields = document.getElementById("profile-fields");

function xoaKetQua() {
  result.hidden = true;
  status.dataset.kind = "info";
  status.textContent = "Hồ sơ đã thay đổi. Bấm Dự đoán để nhận kết quả mới.";
}
form.addEventListener("input", xoaKetQua);
form.addEventListener("change", xoaKetQua);

async function taiTrangThaiMoHinh() {
  const notice = document.getElementById("model-notice");
  notice.textContent = "Đang kiểm tra mô hình demo…";
  const controller = new AbortController(), timeout = setTimeout(() => controller.abort(), 10000);
  try {
    const response = await fetch("/api/mo-hinh", { cache: "no-store", signal: controller.signal });
    if (!response.ok) throw new Error("Không tải được trạng thái mô hình.");
    const data = await response.json();
    notice.textContent = data.ready ? `Đã nạp ${data.model_id}. ${data.description}` : data.description;
  } catch (error) {
    notice.textContent = "Chưa kiểm tra được mô hình. Kiểm tra kết nối máy chủ rồi tải lại trang.";
  } finally {
    clearTimeout(timeout);
  }
}
taiTrangThaiMoHinh();

function capNhatBMI() {
  bmi.disabled = bmiMissing.checked;
  bmi.required = !bmiMissing.checked;
}
bmiMissing.addEventListener("change", capNhatBMI);
capNhatBMI();

example.addEventListener("click", () => {
  const values = {
    gender: "Female", age: 49, hypertension: 0, heart_disease: 0,
    ever_married: "Yes", work_type: "Private", Residence_type: "Urban",
    avg_glucose_level: 112.31, smoking_status: "Unknown"
  };
  for (const [key, value] of Object.entries(values)) form.elements.namedItem(key).value = value;
  bmi.value = "";
  bmiMissing.checked = true;
  capNhatBMI();
  result.hidden = true;
  status.dataset.kind = "info";
  status.textContent = "Đã điền hồ sơ minh họa, chưa gửi đến máy chủ.";
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!form.reportValidity()) return;
  const payload = Object.fromEntries(new FormData(form));
  for (const key of ["age", "hypertension", "heart_disease", "avg_glucose_level"]) {
    payload[key] = Number(payload[key]);
  }
  payload.bmi = bmiMissing.checked ? null : Number(payload.bmi);
  const numeric = [payload.age, payload.hypertension, payload.heart_disease, payload.avg_glucose_level];
  result.hidden = true;
  if (payload.bmi !== null) numeric.push(payload.bmi);
  if (!numeric.every(Number.isFinite)) {
    status.dataset.kind = "error";
    status.textContent = "Các trường số phải là số hữu hạn.";
    return;
  }
  submit.disabled = true;
  example.disabled = true;
  fields.disabled = true;
  form.setAttribute("aria-busy", "true");
  status.dataset.kind = "loading";
  status.textContent = "Đang dự đoán bằng mô hình đã nạp…";
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch("/api/du-doan", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload), signal: controller.signal
    });
    const data = await response.json();
    if (response.status === 422 && Array.isArray(data.detail)) {
      const fields = [...new Set(data.detail.map((error) => error.loc.slice(1).join(".")))];
      throw new Error(`Hồ sơ không hợp lệ. Kiểm tra các trường: ${fields.join(", ")}.`);
    }
    if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Máy chủ chưa xử lý được hồ sơ.");
    if (!Number.isFinite(data.probability_class_1) || data.probability_class_1 < 0 || data.probability_class_1 > 1
        || !Number.isFinite(data.threshold) || data.threshold < 0 || data.threshold > 1
        || ![0, 1].includes(data.label) || data.label !== Number(data.probability_class_1 >= data.threshold)
        || !Number.isFinite(data.elapsed_ms) || data.elapsed_ms < 0
        || !["none", "pava"].includes(data.calibration) || !Array.isArray(data.warnings)
        || !data.warnings.every((warning) => typeof warning === "string")) {
      throw new Error("Kết quả máy chủ không đúng cấu trúc; chưa hiển thị dự đoán.");
    }
    const show = (id, value) => { document.getElementById(id).textContent = value; };
    show("result-probability", new Intl.NumberFormat("vi-VN", { style: "percent", maximumFractionDigits: 2 }).format(data.probability_class_1));
    show("result-label", `${data.label} — ${data.label === 1 ? "có nhãn đột quỵ" : "không có nhãn đột quỵ"} theo mô hình`);
    show("result-threshold", new Intl.NumberFormat("vi-VN").format(data.threshold));
    show("result-model", data.model_id);
    show("result-score-title", data.calibration === "none" ? "Xác suất lớp 1 (chưa hiệu chuẩn)" : "Xác suất lớp 1 (sau PAVA)");
    show("result-time", `${new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 2 }).format(data.elapsed_ms)} ms`);
    show("result-warning", data.warnings.join(" "));
    result.hidden = false;
    status.dataset.kind = "success";
    status.textContent = "Đã dự đoán bằng mô hình demo. Xem giới hạn bên dưới kết quả.";
  } catch (error) {
    status.dataset.kind = "error";
    status.textContent = error.name === "AbortError"
      ? "Máy chủ phản hồi quá lâu. Bạn có thể thử lại."
      : error instanceof TypeError
        ? "Không kết nối được máy chủ. Kiểm tra máy chủ đang chạy rồi thử lại."
        : error.message;
  } finally {
    clearTimeout(timeout);
    submit.disabled = false;
    example.disabled = false;
    fields.disabled = false;
    form.setAttribute("aria-busy", "false");
  }
});
