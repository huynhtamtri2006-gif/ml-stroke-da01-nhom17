"use strict";
(() => {
  const get = id => document.getElementById(id), status = get("threshold-status"), content = get("threshold-content");
  const slider = get("threshold-slider"), number = get("threshold-number"), pointSelect = get("threshold-point");
  const form = get("threshold-form"), profileStatus = get("threshold-profile-status"), fields = get("threshold-fields");
  const nf = new Intl.NumberFormat("vi-VN", {maximumFractionDigits: 6});
  const axisNumber = new Intl.NumberFormat("vi-VN", {maximumFractionDigits: 3, maximumSignificantDigits: 4});
  const svgNS = "http://www.w3.org/2000/svg";
  let data = null, threshold = .5, selected = null, newPoint = null, generation = 0, submitting = false;
  function element(tag, attrs, text) {
    const node = document.createElementNS(svgNS, tag);
    for (const [key,value] of Object.entries(attrs)) node.setAttribute(key, String(value));
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function draw(id, xKey, yKey) {
    const svg = get(id), h = yKey ? 360 : 180, all = newPoint ? [...data.points, newPoint] : data.points;
    const extent = key => {
      const values = all.map(p => p[key]), lo = Math.min(...values), hi = Math.max(...values), pad = (hi-lo || 1)*.08;
      return [lo-pad, hi+pad];
    };
    const [xmin,xmax] = extent(xKey), yrange = yKey ? extent(yKey) : [0,1];
    const left = 90, right = 560, width = right-left;
    const x = p => left+(p[xKey]-xmin)/(xmax-xmin)*width;
    const y = p => yKey ? h-45-(p[yKey]-yrange[0])/(yrange[1]-yrange[0])*(h-75) : 75;
    const nodes = [element("line", {x1:left,y1:h-45,x2:right,y2:h-45,stroke:"#60748a"}),
      element("text", {x:(left+right)/2,y:h-5,"text-anchor":"middle","font-size":15}, xKey)];
    if (yKey) {
      nodes.push(element("line", {x1:left,y1:30,x2:left,y2:h-45,stroke:"#60748a"}));
      nodes.push(element("text", {x:18,y:h/2,transform:`rotate(-90 18 ${h/2})`,"text-anchor":"middle","font-size":15}, yKey));
    } else nodes.push(element("line", {x1:left,y1:75,x2:right,y2:75,stroke:"#d4dce6"}));
    for (let i=0;i<5;i++) {
      const v = xmin+(xmax-xmin)*i/4, px = left+width*i/4;
      nodes.push(element("text", {x:px,y:h-25,"text-anchor":"middle","font-size":11}, axisNumber.format(v)));
      if (yKey) nodes.push(element("text", {x:left-8,y:h-45-(h-75)*i/4,"text-anchor":"end","font-size":11}, axisNumber.format(yrange[0]+(yrange[1]-yrange[0])*i/4)));
    }
    const ordered = [...all.filter(p => p.csv_row_position !== selected), ...all.filter(p => p.csv_row_position === selected)];
    for (const p of ordered) {
      const px = x(p), py = y(p), active = p.score >= threshold, isNew = p === newPoint;
      const chosen = !isNew && p.csv_row_position === selected, radius = isNew || chosen ? 7 : 4;
      const color = isNew ? "#723f9b" : p.y_true ? "#a44428" : "#376795";
      const attr = {fill:color,stroke:active ? "#dc7100" : color,"stroke-width":active ? 2.5 : 1,opacity: chosen || isNew ? 1 : .65};
      let node;
      if (isNew) node = element("polygon", {...attr,points:`${px},${py-radius} ${px+radius},${py} ${px},${py+radius} ${px-radius},${py}`});
      else if (p.y_true === 1) node = element("polygon", {...attr,points:`${px},${py-radius} ${px+radius},${py+radius} ${px-radius},${py+radius}`});
      else node = element("circle", {...attr,cx:px,cy:py,r:radius});
      if (!isNew) { node.dataset.row = String(p.csv_row_position); node.style.cursor = "pointer"; }
      node.append(element("title", {}, `${isNew ? "Nhập thử" : `Dòng ${p.csv_row_position}, nhãn ${p.y_true}`} · score ${nf.format(p.score)} · ${active ? "cảnh báo" : "không cảnh báo"}`));
      nodes.push(node);
      if (chosen) nodes.push(element("circle", {cx:px,cy:py,r:11,fill:"none",stroke:"#111","stroke-width":2,"pointer-events":"none"}));
    }
    svg.replaceChildren(...nodes);
  }
  function update() {
    if (!data) return;
    let tp=0,fp=0,tn=0,fn=0;
    for (const p of data.points) {
      if (p.score >= threshold) { if (p.y_true === 1) tp++; else fp++; }
      else { if (p.y_true === 1) fn++; else tn++; }
    }
    const precision = tp+fp ? tp/(tp+fp) : 0, recall = tp+fn ? tp/(tp+fn) : 0, f1 = 2*tp+fp+fn ? 2*tp/(2*tp+fp+fn) : 0;
    for (const [key,value] of Object.entries({precision,recall,f1,alerts:tp+fp})) get(`threshold-${key}`).textContent = nf.format(value);
    for (const [key,value] of Object.entries({tn,fp,fn,tp})) get(`threshold-${key}`).textContent = `${key.toUpperCase()}: ${value}`;
    get("threshold-value").textContent = nf.format(threshold);
    get("threshold-auc").textContent = `Toàn bộ ${data.points.length} mẫu validation · PR-AUC hình thang ${nf.format(data.metrics.pr_auc_trapezoid)} · AP ${nf.format(data.metrics.average_precision)} (không đổi khi đổi ngưỡng).`;
    const p = data.points.find(p => p.csv_row_position === selected);
    if (p) {
      const alert = p.score >= threshold, kind = p.y_true ? (alert ? "TP" : "FN") : (alert ? "FP" : "TN");
      get("threshold-selection").textContent = `Dòng CSV ${p.csv_row_position} (vị trí từ 0): nhãn thật ${p.y_true}, score ${nf.format(p.score)}; ${kind} tại ngưỡng ${nf.format(threshold)}. PC1 ${nf.format(p.PC1)}, PC2 ${nf.format(p.PC2)}, LD1 ${nf.format(p.LD1)}.`;
    }
    if (newPoint) profileStatus.textContent = `Điểm nhập thử: score ${nf.format(newPoint.score)} · ${newPoint.score >= threshold ? "cảnh báo" : "không cảnh báo"} tại ngưỡng ${nf.format(threshold)}. Chưa có nhãn, không tính vào độ đo. PC1 ${nf.format(newPoint.PC1)}, PC2 ${nf.format(newPoint.PC2)}, LD1 ${nf.format(newPoint.LD1)}.`;
    draw("threshold-pca", "PC1", "PC2"); draw("threshold-lda", "LD1", null);
  }
  function change(source) {
    if (source.value.trim() === "" || !Number.isFinite(Number(source.value)) || Number(source.value)<0 || Number(source.value)>1) {
      get("threshold-error").textContent = "Nhập ngưỡng hữu hạn từ 0 đến 1. Kết quả đang giữ ngưỡng hợp lệ trước đó.";
      source.setAttribute("aria-invalid", "true"); return;
    }
    threshold = Number(source.value); slider.value = String(threshold); number.value = String(threshold);
    number.removeAttribute("aria-invalid"); get("threshold-error").textContent = ""; update();
  }
  slider.addEventListener("input", () => change(slider)); number.addEventListener("input", () => change(number));
  get("threshold-reset").addEventListener("click", () => {number.value = ".5"; change(number);});
  pointSelect.addEventListener("change", () => {selected=Number(pointSelect.value); update();});
  for (const id of ["threshold-pca", "threshold-lda"]) get(id).addEventListener("click", event => {
    const value = event.target.closest("[data-row]")?.dataset.row;
    if (value !== undefined) {selected=Number(value); pointSelect.value=value; update();}
  });
  async function fetchJSON(url, options={}) {
    const controller = new AbortController(), timer = setTimeout(() => controller.abort(), 10000);
    try {
      const response = await fetch(url, {...options,cache:"no-store",signal:controller.signal}), payload = await response.json();
      if (!response.ok) {
        const message = Array.isArray(payload.detail) ? payload.detail.map(v => `${v.loc.at(-1)}: ${v.msg}`).join("; ") : payload.detail;
        throw new Error(message || "Không đọc được dữ liệu.");
      }
      return payload;
    } finally {clearTimeout(timer);}
  }
  async function load() {
    const token = ++generation;
    data=null; newPoint=null; content.hidden=true; submitting=false; fields.disabled=false;
    get("threshold-submit").disabled=false; get("threshold-example").disabled=false; get("threshold-clear").disabled=false; get("threshold-reload").disabled=true;
    get("threshold-main").setAttribute("aria-busy","true"); status.dataset.kind="loading"; status.textContent="Đang tải dữ liệu…";
    profileStatus.textContent="Chưa gửi hồ sơ.";
    try {
      const payload=await fetchJSON("/api/nguong"); if (token!==generation) return;
      data=payload; selected=data.points[0].csv_row_position; threshold=.5; slider.value=".5"; number.value=".5";
      get("threshold-error").textContent=""; number.removeAttribute("aria-invalid");
      pointSelect.replaceChildren(...data.points.map(p => {const o=document.createElement("option"); o.value=String(p.csv_row_position); o.textContent=`Dòng ${p.csv_row_position} · nhãn ${p.y_true}`; return o;}));
      get("threshold-scope").textContent=`Train ${data.n_train} / validation ${data.n_validation}. Dùng toàn bộ ${data.points.length} mẫu validation cho cả hai hình và ma trận; không lấy mẫu. Test cuối dùng ${data.n_test_used}, giữ riêng ${data.n_test_reserved} mẫu.`;
      get("threshold-source").textContent=`CSV SHA-256: ${data.source_sha256}`;
      update(); content.hidden=false; status.dataset.kind="success"; status.textContent="Đã tải score và hai tọa độ chiếu cùng validation. Có thể thử ngưỡng từ 0 đến 1.";
    } catch(error) {
      if (token!==generation) return;
      data=null; content.hidden=true; status.dataset.kind="error"; status.textContent=`${error.name==="AbortError" ? "Tải dữ liệu quá thời gian." : error.message} Bấm Tải lại dữ liệu để thử lại.`;
    } finally {if (token===generation) {get("threshold-reload").disabled=false; get("threshold-main").setAttribute("aria-busy","false");}}
  }
  get("threshold-reload").addEventListener("click", load);
  const missing=get("threshold-missing");
  missing.addEventListener("change", () => {form.elements.bmi.disabled=missing.checked; form.elements.bmi.required=!missing.checked; newPoint=null; profileStatus.textContent="Hồ sơ đã đổi; gửi lại để chiếu điểm."; update();});
  form.addEventListener("input", () => {newPoint=null; profileStatus.textContent="Hồ sơ đã đổi; gửi lại để chiếu điểm."; update();});
  get("threshold-example").addEventListener("click", () => {
    const example={gender:"Female",age:49,hypertension:0,heart_disease:0,ever_married:"Yes",work_type:"Private",Residence_type:"Urban",avg_glucose_level:112.31,bmi:25,smoking_status:"Unknown"};
    missing.checked=false; form.elements.bmi.disabled=false; form.elements.bmi.required=true;
    for (const [key,value] of Object.entries(example)) form.elements.namedItem(key).value=String(value);
    newPoint=null; profileStatus.textContent="Đã điền ví dụ giả định, chưa gửi dự đoán."; update();
  });
  get("threshold-clear").addEventListener("click", () => {newPoint=null; profileStatus.textContent="Đã xóa điểm nhập thử."; update();});
  form.addEventListener("submit", async event => {
    event.preventDefault(); if (!data || submitting || !form.reportValidity()) return;
    const token=generation, profile=Object.fromEntries(new FormData(form));
    for (const key of ["age","hypertension","heart_disease","avg_glucose_level","bmi"]) profile[key]=key==="bmi" && missing.checked ? null : Number(profile[key]);
    newPoint=null; update(); submitting=true; fields.disabled=true; get("threshold-submit").disabled=true;
    get("threshold-example").disabled=true; get("threshold-clear").disabled=true; profileStatus.textContent="Đang dự đoán và chiếu…";
    try {
      const p=await fetchJSON(`/api/nguong/chieu?threshold=${threshold}`, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(profile)});
      if (token!==generation) return;
      newPoint=p; update();
    } catch(error) {if (token===generation) {profileStatus.textContent=`${error.name==="AbortError" ? "Quá thời gian xử lý." : error.message} Bạn có thể gửi lại.`;}}
    finally {if (token===generation) {submitting=false; fields.disabled=false; get("threshold-submit").disabled=false; get("threshold-example").disabled=false; get("threshold-clear").disabled=false;}}
  });
  load();
})();
