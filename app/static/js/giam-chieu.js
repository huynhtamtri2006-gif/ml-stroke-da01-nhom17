"use strict";
(() => {
  const get = id => document.getElementById(id);
  const main = get("reduction-main"), content = get("reduction-content"), status = get("reduction-status");
  const reload = get("reduction-reload"), kInput = get("pca-k"), component = get("pca-component");
  const number = new Intl.NumberFormat("vi-VN", {maximumFractionDigits: 6});
  const percent = value => new Intl.NumberFormat("vi-VN", {style: "percent", maximumFractionDigits: 2}).format(value);
  let data = null, generation = 0;
  function row(values) {
    const tr = document.createElement("tr");
    for (const value of values) {
      const td = document.createElement("td"); td.textContent = value; tr.append(td);
    }
    return tr;
  }
  function coefficients() {
    if (!data) return;
    const values = data.pca.components[Number(component.value)];
    get("coefficient-rows").replaceChildren(...data.feature_names.map((name, i) => row([name, number.format(values[i])])));
  }
  function updateK() {
    if (!data) return;
    const k = Number(kInput.value), d = data.pca.n_features;
    const retained = data.pca.explained_variance_ratio.slice(0, k).reduce((a, b) => a + b, 0);
    get("pca-k-value").textContent = `${k} / ${d}`;
    get("pca-k-summary").textContent = `Giữ ${k} chiều: ${percent(retained)} phương sai train. ` +
      `Kích thước train ${number.format(data.n_train)} × ${k}; validation ${number.format(data.n_validation)} × ${k}. ` +
      `Hạng train sau centering: ${data.pca.train_rank} / ${d}.`;
    let cumulativeCurve = 0;
    window.DACharts.curve(get("variance-interactive"), "Phương sai tích lũy trên train demo", "Tỷ lệ phương sai (0–1)", [{label:"Tích lũy",points:data.pca.explained_variance_ratio.map((ratio,i)=>({k:i+1,mean:cumulativeCurve+=ratio}))}],k);
    document.dispatchEvent(new CustomEvent("pca-k-change",{detail:k}));
    const selected = Math.min(Number(component.value || 0), k - 1);
    component.replaceChildren(...Array.from({length: k}, (_, i) => {
      const option = document.createElement("option"); option.value = String(i); option.textContent = `PC${i+1}`; return option;
    }));
    component.value = String(selected);
    coefficients();
    let cumulative = 0;
    get("variance-rows").replaceChildren(...data.pca.explained_variance_ratio.map((ratio, i) => {
      cumulative += ratio;
      return row([`PC${i+1}`, number.format(data.pca.explained_variance[i]), percent(ratio), percent(cumulative), i < k ? "Có" : "—"]);
    }));
  }
  function showImage(id, filename, token) {
    const img = get(id);
    img.parentNode.querySelector(".image-error")?.remove();
    img.hidden = true;
    img.onload = () => { if (token === generation) img.hidden = false; };
    img.onerror = () => {
      if (token !== generation) return;
      img.hidden = true;
      const error = document.createElement("p"); error.className = "image-error"; error.setAttribute("role", "status");
      error.textContent = "Chưa tải được hình này. Bấm Tải lại kết quả để thử lại.";
      img.parentNode.querySelector(".image-error")?.remove(); img.after(error);
    };
    img.src = `/api/giam-chieu/tep/${encodeURIComponent(filename)}?v=${token}`;
  }
  async function load() {
    const token = ++generation;
    data = null; content.hidden = true; reload.disabled = true; kInput.disabled = true; component.disabled = true;
    main.setAttribute("aria-busy", "true"); status.dataset.kind = "info"; status.textContent = "Đang tải kết quả…";
    const controller = new AbortController(), timeout = setTimeout(() => controller.abort(), 10000);
    try {
      const response = await fetch("/api/giam-chieu", {signal: controller.signal, cache: "no-store"});
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Chưa tải được kết quả.");
      if (payload.schema_version !== 1 || !Array.isArray(payload.pca?.components) || payload.n_test_used !== 0)
        throw new Error("Dữ liệu giảm chiều không đúng cấu trúc được hỗ trợ.");
      if (token !== generation) return;
      data = payload; kInput.max = String(data.pca.n_features); kInput.value = "2";
      kInput.disabled = false; component.disabled = false;
      get("reduction-scope").textContent = `Train ${number.format(data.n_train)} / validation ${number.format(data.n_validation)}. ` +
        `Số mẫu test cuối được dùng: ${data.n_test_used}. Seed ${data.seed}.`;
      get("reduction-hash").textContent = `SHA-256 CSV: ${data.source_sha256}`;
      get("lda-summary").textContent = `Ridge cố định: ${number.format(data.lda.ridge)}; ` +
        `hạng covariance trong lớp: ${data.lda.within_rank} / ${data.pca.n_features}. Đầu ra một chiều.`;
      updateK();
      for (const [id, key] of [["variance-image", "variance"], ["scatter-image", "pca_scatter"],
        ["coefficient-image", "pca_coefficients"], ["lda-image", "lda_distribution"]]) showImage(id, data.images[key], token);
      content.hidden = false; status.textContent = "Đã tải kết quả giảm chiều của lượt chia demo.";
    } catch (error) {
      data = null; content.hidden = true; status.dataset.kind = "error";
      status.textContent = error.name === "AbortError" ? "Hết thời gian tải. Bấm Tải lại kết quả để thử lại." :
        (error instanceof TypeError ? "Không kết nối được máy chủ. Kiểm tra kết nối rồi tải lại." : error.message);
    } finally {
      clearTimeout(timeout); main.setAttribute("aria-busy", "false"); reload.disabled = false;
    }
  }
  kInput.addEventListener("input", updateK);
  component.addEventListener("change", coefficients);
  get("variance-presets").addEventListener("click", event => {
    const button = event.target.closest("button[data-target]");
    if (!button || !data) return;
    kInput.value = String(Math.max(2, data.pca.thresholds[button.dataset.target].k)); updateK();
  });
  reload.addEventListener("click", load);
  let scatterGeneration=0;
  async function scatterLoad() {
    const token=++scatterGeneration, status=get("scatter-status"), chart=get("scatter-interactive");
    chart.replaceChildren(); get("scatter-selected").textContent=""; status.dataset.kind="loading"; status.textContent="Đang đọc tọa độ…";
    const controller=new AbortController(), timeout=setTimeout(()=>controller.abort(),10000);
    try {
      const response=await fetch(`/api/giam-chieu/diem?subset=${encodeURIComponent(get("scatter-subset").value)}`,{cache:"no-store",signal:controller.signal});
      const p=await response.json();if(!response.ok)throw new Error(p.detail||"Không tải được tọa độ.");
      if(token!==scatterGeneration)return;
      if(!Array.isArray(p.points)||p.points.length>=5000||p.n_shown!==p.points.length)throw new Error("Tọa độ vượt giới hạn hoặc sai cấu trúc.");
      window.DACharts.scatter(chart,p.points,text=>{get("scatter-selected").textContent=text;});
      status.dataset.kind="success";status.textContent=`Đã hiển thị ${p.n_shown}/${p.n_original} điểm ${p.subset}; test cuối dùng 0.`;
    }catch(error){if(token===scatterGeneration){chart.replaceChildren();status.dataset.kind="error";status.textContent="Chưa tải được tọa độ. Bấm Tải lại tọa độ để thử lại.";}}
    finally{clearTimeout(timeout);}
  }
  get("scatter-subset").addEventListener("change",scatterLoad);get("scatter-reload").addEventListener("click",scatterLoad);scatterLoad();
  load();
})();
