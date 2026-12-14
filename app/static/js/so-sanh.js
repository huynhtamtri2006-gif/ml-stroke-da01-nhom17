"use strict";
(() => {
  const get = id => document.getElementById(id);
  const content = get("comparison-content"), status = get("comparison-status"), main = get("comparison-main");
  const scopeInput = get("comparison-scope"), metricInput = get("comparison-metric"), reload = get("comparison-reload");
  const labels = {pr_auc_trapezoid: "PR-AUC hình thang", average_precision: "Average Precision", precision: "Precision", recall: "Recall", f1: "F1"};
  const number = new Intl.NumberFormat("vi-VN", {minimumFractionDigits: 4, maximumFractionDigits: 4});
  const percent = new Intl.NumberFormat("vi-VN", {style: "percent", maximumFractionDigits: 2});
  let data = null, generation = 0, chartGeneration = 0;
  const url = name => `/api/so-sanh/tep/${encodeURIComponent(name)}`;
  const meanStd = value => `${number.format(value.mean)} ± ${number.format(value.std)}`;
  function row(values) {
    const tr = document.createElement("tr");
    for (const value of values) { const td = document.createElement("td"); td.textContent = value; tr.append(td); }
    return tr;
  }
  function update() {
    if (!data) return;
    const key = scopeInput.value, scope = data.scopes[key], metric = metricInput.value;
    get("comparison-protocol").textContent = `${data.protocol}. ${scope.rows.length} cấu hình × 25 fold = ${scope.n_records} dòng. Test cuối được sử dụng: ${data.n_test_used}; giữ riêng ${data.n_test_reserved} mẫu.`;
    get("comparison-cohort").textContent = key === "bmi_common"
      ? "Bảng chính BMI: cả bốn cách chấm trên cùng mẫu evaluation có BMI quan sát. Bỏ dòng làm giảm train; điểm số ở đây chỉ đại diện nhóm có BMI quan sát."
      : key === "bmi_all" ? "Bảng bổ sung BMI: ba cách điền chấm trên cùng toàn bộ evaluation, gồm mẫu thiếu BMI. Không so trực tiếp với điểm bỏ dòng ở bảng chính."
      : "Các cấu hình dùng cùng 25 lượt chia development và toàn evaluation; BMI điền trung vị train. Baseline, Logistic, PCA và LDA được trình bày cùng phạm vi.";
    get("comparison-summary").href = url(scope.summary_csv);
    get("comparison-folds").href = url(scope.folds_csv);
    get("comparison-source").textContent = `CSV SHA-256: ${data.source_sha256}`;
    const range = (r, field) => {
      const value = r.ranges[field];
      return !value ? "—" : value.min === value.max ? String(value.min) : `${value.min}–${value.max}`;
    };
    const sorted=scope.rows.slice(), sort=get("comparison-sort").value;
    if(sort==="name")sorted.sort((a,b)=>a.config_id.localeCompare(b.config_id));
    if(sort==="desc"||sort==="asc")sorted.sort((a,b)=>(a.metrics[metric].mean-b.metrics[metric].mean)*(sort==="asc"?1:-1));
    get("comparison-rows").replaceChildren(...sorted.map(r => row([r.config_id, r.n_folds,
      ...Object.keys(labels).map(m => meanStd(r.metrics[m])), range(r, "n_features_model")])));
    get("comparison-counts").replaceChildren(...scope.rows.map(r => {
      const bmi = key !== "full_cv";
      return row([r.config_id,
        bmi ? `${range(r,"n_train_used")} / ${range(r,"n_train_original")}` : `${range(r,"n_train")} / ${range(r,"n_train")}`,
        bmi ? `${range(r,"n_train_removed")} (${range(r,"train_positive_removed")})` : "0 (0)",
        bmi ? `${range(r,"n_evaluation_used")} / ${range(r,"n_evaluation_original")}` : `${range(r,"n_evaluation")} / ${range(r,"n_evaluation")}`,
        bmi ? `${range(r,"n_evaluation_excluded")} (${range(r,"evaluation_positive_excluded")})` : "0 (0)",
        `${range(r,bmi ? "train_positive_used" : "train_positive")} / ${range(r,bmi ? "evaluation_positive_used" : "evaluation_positive")}`,
        range(r,"pca_k90_train"), r.pca_variance90 ? `${percent.format(r.pca_variance90.min)}–${percent.format(r.pca_variance90.max)}` : "—"]);
    }));
    get("comparison-times").replaceChildren(...scope.rows.map(r => row([r.config_id, r.model_seconds ? meanStd(r.model_seconds) : "Chưa ghi riêng"])));
    const image = get("comparison-chart"), token = ++chartGeneration;
    image.hidden = true;
    image.parentNode.querySelector(".image-error")?.remove();
    image.onload = () => { if (token === chartGeneration) image.hidden = false; };
    image.onerror = () => {
      if (token !== chartGeneration) return;
      image.hidden = true;
      const error = document.createElement("p"); error.className = "image-error"; error.setAttribute("role", "status");
      error.textContent = "Chưa tải được biểu đồ. Bấm Tải lại kết quả để thử lại.";
      image.parentNode.querySelector(".image-error")?.remove(); image.after(error);
    };
    image.alt = `${labels[metric]}: mean ± độ lệch chuẩn qua 25 fold, ${scope.title}`;
    image.src = `${url(scope.images[metric])}?v=${generation}-${token}`;
    get("comparison-chart-caption").textContent = `${scope.title} · ${labels[metric]}. Thứ tự theo cấu hình, không xếp hạng thắng/thua.`;
  }
  async function load() {
    const token = ++generation;
    ++chartGeneration; data = null; content.hidden = true; reload.disabled = true;
    main.setAttribute("aria-busy", "true"); status.dataset.kind = "loading"; status.textContent = "Đang tải kết quả…";
    const controller = new AbortController(), timer = setTimeout(() => controller.abort(), 10000);
    try {
      const response = await fetch("/api/so-sanh", {cache: "no-store", signal: controller.signal});
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Không tải được kết quả.");
      if (token !== generation) return;
      data = payload; update(); content.hidden = false;
      status.dataset.kind = "success"; status.textContent = "Đã tải kết quả đủ 25 fold cho từng cấu hình. Đổi lựa chọn chỉ xem kết quả đã lưu.";
    } catch (error) {
      if (token !== generation) return;
      data = null; content.hidden = true; status.dataset.kind = "error";
      const message = error.name === "AbortError" ? "Tải kết quả quá thời gian." :
        error instanceof TypeError ? "Không kết nối được máy chủ." : error.message;
      status.textContent = `${message} Bấm Tải lại kết quả để thử lại.`;
    } finally {
      clearTimeout(timer);
      if (token === generation) { reload.disabled = false; main.setAttribute("aria-busy", "false"); }
    }
  }
  scopeInput.addEventListener("change", update); metricInput.addEventListener("change", update);
  get("comparison-sort").addEventListener("change",update);
  reload.addEventListener("click", load); load();
})();
