"use strict";

const byId = (id) => document.getElementById(id);
const formatNumber = new Intl.NumberFormat("vi-VN");
const formatPercent = new Intl.NumberFormat("vi-VN", {
  style: "percent", minimumFractionDigits: 2, maximumFractionDigits: 2
});
const text = (id, value) => { byId(id).textContent = value; };

function hienThi(data) {
  const c = data.counts;
  text("rows", formatNumber.format(c.rows));
  text("columns", formatNumber.format(c.columns));
  text("positive", formatNumber.format(c.stroke_1));
  text("positive-rate", `${formatPercent.format(data.positive_rate)} tổng hồ sơ`);
  text("bmi", formatNumber.format(c.bmi_missing));
  text("bmi-rate", `${formatPercent.format(c.bmi_missing / c.rows)} tổng hồ sơ`);
  for (const [id, count] of [["zero", c.stroke_0], ["one", c.stroke_1]]) {
    text(`label-${id}`, `${formatNumber.format(count)} hồ sơ · ${formatPercent.format(count / c.rows)}`);
    byId(`bar-${id}`).style.width = `${count / c.rows * 100}%`;
  }
  const body = byId("missing-rows");
  body.replaceChildren();
  for (const [column, count] of Object.entries(data.missing_by_column)) {
    const row = document.createElement("tr");
    for (const value of [column, formatNumber.format(count), formatPercent.format(count / c.rows)]) {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    }
    body.append(row);
  }
  byId("source-link").href = data.source.url;
  text("filename", data.source.filename);
  text("sha256", data.source.sha256);
  text("generated", new Date(data.generated_at_utc).toLocaleString("vi-VN"));
  text("model-state", data.model_status === "demo_ready"
    ? "Đã nạp Logistic demo. Mở màn Dự đoán để thử; mô hình chưa đánh giá test cuối hoặc hiệu chuẩn."
    : "Chưa nạp được mô hình. Màn Dự đoán sẽ báo chưa sẵn sàng.");
  const warnings = byId("warning-list");
  warnings.replaceChildren();
  for (const warning of data.warnings) {
    const item = document.createElement("li");
    item.textContent = warning;
    warnings.append(item);
  }
  byId("warnings").hidden = data.warnings.length === 0;
}

async function taiMauTrain() {
  byId("sample-wrap").hidden = true;
  byId("sample-status").dataset.kind = "loading";
  text("sample-status", "Đang tải mẫu train…");
  try {
    const response = await fetch("/api/mau?limit=5", { cache: "no-store" });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Không thể đọc mẫu train.");
    const head = byId("sample-head");
    const body = byId("sample-body");
    head.replaceChildren();
    body.replaceChildren();
    for (const column of data.columns) {
      const cell = document.createElement("th");
      cell.scope = "col";
      cell.textContent = column;
      head.append(cell);
    }
    for (const record of data.records) {
      const row = document.createElement("tr");
      for (const column of data.columns) {
        const cell = document.createElement("td");
        cell.textContent = record[column] === null ? "Thiếu" : String(record[column]);
        row.append(cell);
      }
      body.append(row);
    }
    text("sample-caption", `${data.n_returned} hồ sơ từ ${formatNumber.format(data.n_train)} mẫu train minh họa`);
    byId("sample-wrap").hidden = false;
    byId("sample-status").dataset.kind = "success";
    text("sample-status", "Đã tải mẫu train. Không dùng hồ sơ test cuối.");
  } catch (error) {
    byId("sample-status").dataset.kind = "error";
    text("sample-status", `${error.message} Bấm Tải lại thống kê để thử lại.`);
  }
}

async function taiThongKe() {
  byId("content").hidden = true;
  byId("main").setAttribute("aria-busy", "true");
  byId("reload").disabled = true;
  byId("status").dataset.kind = "loading";
  text("status", "Đang tải thống kê từ dữ liệu…");
  try {
    const response = await fetch("/api/thong-ke", { cache: "no-store" });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Không thể đọc thống kê.");
    hienThi(data);
    byId("content").hidden = false;
    byId("status").dataset.kind = "success";
    text("status", "Đã tải thống kê thành công.");
    await taiMauTrain();
  } catch (error) {
    byId("status").dataset.kind = "error";
    text("status", `Không tải được thống kê. ${error.message} Bạn có thể bấm Tải lại thống kê.`);
  } finally {
    byId("reload").disabled = false;
    byId("main").setAttribute("aria-busy", "false");
  }
}

byId("reload").addEventListener("click", taiThongKe);
taiThongKe();
