"use strict";
(() => {
  const get=id=>document.getElementById(id), status=get("research-status"), content=get("research-content");
  const number=new Intl.NumberFormat("vi-VN",{maximumFractionDigits:6});
  let data=null, generation=0, k=2;
  function cvRender() {
    if(!data||!get("cv-k-chart"))return;
    const points=data.cv_curves.map(r=>({k:r.k,...r.metrics.pr_auc_trapezoid}));
    window.DACharts.curve(get("cv-k-chart"),"Logistic balanced sau PCA · 25 fold","PR-AUC hình thang (0–1)",[{label:"Mean ± std mẫu",points}],k);
    const row=data.cv_curves.find(r=>r.k===k);
    get("cv-k-value").textContent=`k=${k}: PR-AUC ${number.format(row.metrics.pr_auc_trapezoid.mean)} ± ${number.format(row.metrics.pr_auc_trapezoid.std)}; F1 ${number.format(row.metrics.f1.mean)} ± ${number.format(row.metrics.f1.std)}.`;
  }
  function calRender() {
    if(!get("calibration-panel"))return;
    for(const [id,metric,title] of [["cal-brier-chart","brier","Brier theo k"],["cal-pr-chart","pr_auc_trapezoid","PR-AUC sau/trước PAVA"]]) {
      const series=["none","pava"].map(method=>({label:method==="none"?"Trước PAVA":"Sau PAVA",points:data.calibration.filter(r=>r.calibration===method&&r.config_id.startsWith("pca_")).map(r=>({k:r.k,mean:r[metric+"_mean"],std:r[metric+"_std"]}))}));
      window.DACharts.curve(get(id),title,metric==="brier"?"Brier (0–1, thấp hơn tốt hơn)":"PR-AUC hình thang (0–1)",series);
    }
    get("cost-rows").replaceChildren(...data.costs.map(r=>{
      const tr=document.createElement("tr");
      for(const value of [r.config_id,r.calibration==="none"?"Chưa hiệu chuẩn":"PAVA",number.format(r.selected_threshold_mean),`${number.format(r.evaluation_cost_mean)} ± ${number.format(r.evaluation_cost_std)}`,`${number.format(r.recall_mean)} ± ${number.format(r.recall_std)}`]){const td=document.createElement("td");td.textContent=value;tr.append(td);}return tr;
    }));
    get("cost-ratio-value").textContent=String(data.cost_ratio);
    get("research-source").textContent=`CSV nguồn SHA-256: ${data.source_sha256}; 25 fold, test cuối dùng 0.`;
  }
  async function load() {
    const token=++generation, ratio=get("cost-ratio")?.value||20;
    data=null;content.hidden=true;status.dataset.kind="loading";status.textContent="Đang đọc nghiên cứu đã lưu…";
    const controller=new AbortController(), timeout=setTimeout(()=>controller.abort(),10000);
    try {
      const response=await fetch(`/api/nghien-cuu?ratio=${ratio}`,{cache:"no-store",signal:controller.signal});
      const p=await response.json();if(!response.ok)throw new Error(p.detail||"Không đọc được nghiên cứu.");
      if(token!==generation)return;
      if(p.n_folds!==25||p.n_test_used!==0||!Array.isArray(p.costs)||p.costs.length!==44)throw new Error("Nghiên cứu chưa đủ kết quả.");
      data=p;cvRender();calRender();content.hidden=false;
      if(get("cal-reliability")) {
        const img=get("cal-reliability");img.hidden=false;
        img.onload=()=>{if(token===generation)get("reliability-error")?.remove();};
        img.onerror=()=>{if(token!==generation)return;img.hidden=true;get("reliability-error")?.remove();const error=document.createElement("p");error.id="reliability-error";error.className="image-error";error.textContent="Không tải được hình reliability. Bấm Tải lại nghiên cứu.";img.after(error);};
        img.src=`/api/nghien-cuu/tep/reliability.png?v=${token}`;
      }
      status.dataset.kind="success";status.textContent="Đã tải nghiên cứu đủ 25 fold. Các lựa chọn chỉ đọc kết quả đã lưu.";
    }catch(error){if(token===generation){data=null;content.hidden=true;status.dataset.kind="error";status.textContent=`${error instanceof TypeError?"Không kết nối được máy chủ.":error.message} Bấm Tải lại nghiên cứu để thử lại.`;}}
    finally{clearTimeout(timeout);}
  }
  document.addEventListener("pca-k-change",event=>{k=event.detail;cvRender();});
  get("research-reload").addEventListener("click",load);get("cost-ratio")?.addEventListener("change",load);
  get("cost-ratio")?.addEventListener("input",event=>{get("cost-ratio-value").textContent=event.target.value;});
  load();
})();
