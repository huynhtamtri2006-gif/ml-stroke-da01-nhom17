"use strict";
(() => {
  const get=id=>document.getElementById(id), form=get("prediction-form"), result=get("compare-result"), button=get("compare-submit");
  const number=new Intl.NumberFormat("vi-VN",{maximumFractionDigits:6});
  let ready=false;
  new MutationObserver(()=>{const busy=form.getAttribute("aria-busy")==="true";button.disabled=busy||!ready;get("compare-fields").disabled=busy;get("compare-model-reload").disabled=busy;}).observe(form,{attributes:true,attributeFilter:["aria-busy"]});
  async function fetchJSON(url,options={}) {
    const controller=new AbortController(), timeout=setTimeout(()=>controller.abort(),12000);
    try{const response=await fetch(url,{...options,signal:controller.signal,cache:"no-store"});const p=await response.json();if(!response.ok)throw new Error(typeof p.detail==="string"?p.detail:"Hồ sơ không hợp lệ. Kiểm tra các trường đầu vào.");return p;}
    finally{clearTimeout(timeout);}
  }
  async function loadModels() {
    get("compare-model-reload").disabled=true;
    ready=false;button.disabled=true;get("compare-models").replaceChildren();result.hidden=true;
    const status=get("compare-model-status");status.dataset.kind="loading";status.textContent="Đang đọc danh sách mô hình…";
    try {
      const p=await fetchJSON("/api/doi-chieu-mo-hinh");if(!p.ready)throw new Error(p.description);
      for(const r of p.models){const label=document.createElement("label"),input=document.createElement("input");input.type="checkbox";input.value=r.model_id;input.checked=true;label.append(input,document.createTextNode(` ${r.title}`));get("compare-models").append(label);}
      ready=true;status.dataset.kind="success";status.textContent=`Đã nạp ${p.models.length} mô hình; train ${p.n_train}, validation ${p.n_validation}, test cuối dùng 0. ${p.description}`;button.disabled=false;
    }catch(error){status.dataset.kind="error";status.textContent=`${error.message} Bấm Tải lại danh sách mô hình để thử lại.`;}
    finally{get("compare-model-reload").disabled=form.getAttribute("aria-busy")==="true";}
  }
  function clear(){result.hidden=true;get("compare-status").textContent="Hồ sơ hoặc lựa chọn đã đổi. Bấm So sánh để nhận kết quả mới.";}
  form.addEventListener("input",clear);form.addEventListener("change",clear);get("compare-models").addEventListener("change",clear);get("fill-example").addEventListener("click",clear);
  button.addEventListener("click",async()=>{
    if(!form.reportValidity())return;
    const model_ids=[...get("compare-models").querySelectorAll("input:checked")].map(n=>n.value);
    const status=get("compare-status");result.hidden=true;
    if(!model_ids.length){status.dataset.kind="error";status.textContent="Chọn ít nhất một mô hình.";return;}
    const profile=Object.fromEntries(new FormData(form));
    for(const key of ["age","hypertension","heart_disease","avg_glucose_level"])profile[key]=Number(profile[key]);
    profile.bmi=get("bmi-missing").checked?null:Number(profile.bmi);
    button.disabled=true;get("profile-fields").disabled=true;get("compare-fields").disabled=true;get("predict-submit").disabled=true;get("fill-example").disabled=true;get("compare-model-reload").disabled=true;
    form.setAttribute("aria-busy","true");
    status.dataset.kind="loading";status.textContent="Đang so sánh cùng hồ sơ bằng các mô hình đã lưu…";
    try {
      const p=await fetchJSON("/api/doi-chieu-mo-hinh",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({profile,model_ids})});
      if(!Array.isArray(p.rows)||p.rows.length!==model_ids.length||p.rows.some(r=>![r.probability_class_0,r.probability_class_1,r.elapsed_ms].every(Number.isFinite)||r.probability_class_1<0||r.probability_class_1>1||Math.abs(r.probability_class_0+r.probability_class_1-1)>1e-10||r.label!==Number(r.probability_class_1>=r.threshold)))throw new Error("Kết quả so sánh không hợp lệ.");
      get("compare-rows").replaceChildren(...p.rows.map(r=>{const tr=document.createElement("tr");for(const value of [r.title,number.format(r.probability_class_0),number.format(r.probability_class_1),r.label,number.format(r.elapsed_ms)]){const td=document.createElement("td");td.textContent=value;tr.append(td);}return tr;}));
      get("compare-warning").textContent=p.warning;result.hidden=false;status.dataset.kind="success";status.textContent="Đã so sánh cùng một hồ sơ; không lưu hồ sơ vào kết quả nghiên cứu.";
    }catch(error){status.dataset.kind="error";status.textContent=`${error instanceof TypeError?"Không kết nối được máy chủ.":error.message} Bạn có thể thử lại.`;}
    finally{form.setAttribute("aria-busy","false");button.disabled=false;get("profile-fields").disabled=false;get("compare-fields").disabled=false;get("predict-submit").disabled=false;get("fill-example").disabled=false;get("compare-model-reload").disabled=false;}
  });
  get("compare-model-reload").addEventListener("click",()=>{loadModels();taiTrangThaiMoHinh();});loadModels();
})();
