"use strict";
window.DACharts = (() => {
  const ns = "http://www.w3.org/2000/svg";
  const fmt = x => new Intl.NumberFormat("vi-VN", {maximumSignificantDigits: 3}).format(x);
  function node(tag, attrs = {}, text = null) {
    const n = document.createElementNS(ns, tag);
    for (const [k,v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (text !== null) n.textContent = text;
    return n;
  }
  function frame(container, title, xLabel, yLabel, xmin, xmax, ymin, ymax) {
    const svg = node("svg", {viewBox:"0 0 680 380", role:"img", "aria-label":title});
    svg.append(node("title", {}, title));
    const x = v => 85+(v-xmin)/(xmax-xmin || 1)*560;
    const y = v => 315-(v-ymin)/(ymax-ymin || 1)*250;
    svg.append(node("text", {x:365,y:24,"text-anchor":"middle",class:"plot-title"},title));
    svg.append(node("path", {d:"M85 65V315H645",fill:"none",stroke:"#516a83"}));
    for (let i=0;i<=4;i++) {
      const xv=xmin+(xmax-xmin)*i/4, yv=ymin+(ymax-ymin)*i/4;
      svg.append(node("text",{x:x(xv),y:338,"text-anchor":"middle"},fmt(xv)));
      svg.append(node("text",{x:76,y:y(yv)+4,"text-anchor":"end"},fmt(yv)));
    }
    svg.append(node("text",{x:365,y:365,"text-anchor":"middle"},xLabel));
    svg.append(node("text",{transform:"translate(20 190) rotate(-90)","text-anchor":"middle"},yLabel));
    container.replaceChildren(svg);
    return {svg,x,y};
  }
  function curve(container, title, yLabel, series, currentK = null) {
    const all=series.flatMap(s=>s.points), maxK=Math.max(...all.map(p=>p.k));
    const {svg,x,y}=frame(container,title,"Số chiều k",yLabel,Math.min(...all.map(p=>p.k)),maxK,0,1);
    if (currentK !== null) svg.append(node("path",{d:`M${x(currentK)} 65V315`,stroke:"#5b6470","stroke-dasharray":"5 4"}));
    series.forEach((s,j)=>{
      const color=j ? "#a44428" : "#174d81";
      svg.append(node("path",{d:s.points.map((p,i)=>`${i?'L':'M'}${x(p.k)} ${y(p.mean)}`).join(" "),fill:"none",stroke:color,"stroke-width":2,"stroke-dasharray":j?"6 3":"none"}));
      for(const p of s.points) {
        if (p.std !== undefined) svg.append(node("path",{d:`M${x(p.k)} ${y(Math.max(0,p.mean-p.std))}V${y(Math.min(1,p.mean+p.std))}`,stroke:color}));
        const dot=node("circle",{cx:x(p.k),cy:y(p.mean),r:currentK===p.k?6:3,fill:color});
        dot.append(node("title",{},`${s.label}; k=${p.k}; ${fmt(p.mean)}${p.std===undefined?'':` ± ${fmt(p.std)}`}`));
        svg.append(dot);
      }
      svg.append(node("text",{x:90+j*250,y:49,fill:color},`${j?'– –':'——'} ${s.label}`));
    });
  }
  function scatter(container, points, selected) {
    const xs=points.map(p=>p.PC1), ys=points.map(p=>p.PC2);
    const {svg,x,y}=frame(container,"PCA: tọa độ từng hồ sơ","PC1 (đơn vị sau tiền xử lý)","PC2 (đơn vị sau tiền xử lý)",Math.min(...xs)-.1,Math.max(...xs)+.1,Math.min(...ys)-.1,Math.max(...ys)+.1);
    let active = null;
    for (const p of points) {
      const cx=x(p.PC1),cy=y(p.PC2);
      const dot = p.stroke===1 ? node("path",{d:`M${cx} ${cy-5}l-5 9h10z`,fill:"#a44428"}) : node("circle",{cx,cy,r:4,fill:"#376795",opacity:.65});
      dot.setAttribute("tabindex","0"); dot.setAttribute("role","button");
      const label=`Dòng ${p.csv_row_position}, nhãn ${p.stroke}, PC1 ${fmt(p.PC1)}, PC2 ${fmt(p.PC2)}`;
      dot.setAttribute("aria-label",label); dot.append(node("title",{},label));
      const select=()=>{ if(active)active.remove(); active=node("circle",{cx,cy,r:8,fill:"none",stroke:"#17283b","stroke-width":2});svg.append(active);selected(label); };
      dot.addEventListener("click",select);dot.addEventListener("keydown",e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select();}});
      svg.append(dot);
    }
  }
  return {curve,scatter};
})();
