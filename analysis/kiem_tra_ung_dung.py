"""Exercise the real local app with ASGI HTTP; no browser/screenshot claim."""

import asyncio
import json
from pathlib import Path
import httpx

from app.main import tao_ung_dung
from models.ung_dung import FOLDER, IDS
from models.luu_mo_hinh import GOI_DEMO

ROOT=Path(__file__).resolve().parents[1]


async def check():
    app=tao_ung_dung(thu_muc_mo_hinh=GOI_DEMO,thu_muc_so_mo_hinh=FOLDER)
    out={"transport":"in_process_ASGI_not_browser_or_network_latency","screens":{},"n_test_used":0}
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://test") as client:
            for route in ("/","/du-doan","/huan-luyen","/giam-chieu","/so-sanh","/nguong-canh-bao"):
                r=await client.get(route);r.raise_for_status();out["screens"][route]=r.status_code
            for subset in ("train","validation"):
                r=await client.get("/api/giam-chieu/diem?subset="+subset);r.raise_for_status()
                if not len(r.json()["points"])<5000:raise AssertionError("Too many plotted points")
                out["pca_"+subset+"_points"]=r.json()["n_shown"]
            r=await client.get("/api/so-sanh");r.raise_for_status()
            out["comparison_rows"]={k:len(v["rows"]) for k,v in r.json()["scopes"].items()}
            r=await client.get("/api/nghien-cuu?ratio=20");r.raise_for_status()
            out["cost_rows_ratio_20"]=len(r.json()["costs"])
            profile=dict(gender="Female",age=49,hypertension=0,heart_disease=0,
                         ever_married="Yes",work_type="Private",Residence_type="Urban",
                         avg_glucose_level=112.31,bmi=None,smoking_status="Unknown")
            r=await client.post("/api/doi-chieu-mo-hinh",json={"profile":profile,"model_ids":list(IDS)});r.raise_for_status()
            out["saved_model_comparison_on_static_example"]=r.json()
            r=await client.post("/api/huan-luyen",json={});r.raise_for_status()
            final=await asyncio.to_thread(app.state.huan_luyen_jobs.wait,r.json()["job_id"],30.)
            if final["status"]!="completed" or final["elapsed_seconds"]>=30:raise AssertionError("Default demo did not complete below 30 seconds.")
            out["training"]={k:final[k] for k in ("status","elapsed_seconds","result")}
    finally:
        app.state.huan_luyen_jobs.close()
    path=ROOT/"results/app/api_check.json"
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(f"Six screens HTTP200; 5 saved models; PCA points <5000; default training completed in {out['training']['elapsed_seconds']:.3f}s. ASGI only, browser review pending.")
    return out


if __name__=="__main__":
    asyncio.run(check())
