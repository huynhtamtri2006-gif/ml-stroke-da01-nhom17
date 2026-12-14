"""DA01-025 local: kiểm tra save/load -> API bằng fixture tổng hợp, không CSV Stroke."""

import asyncio
import json
from pathlib import Path
import tempfile

import httpx
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from app.main import tao_ung_dung
from data.chia_du_lieu import tao_manifest, SEED
from data.nap import nap_du_lieu
from data.tien_xu_ly import BoTienXuLy
from models.calibration import PAVACalibrator
from models.giam_chieu import PCANumpy, LDANumpy
from models.goi_tich_hop import luu_goi_tich_hop, nap_goi_tich_hop
from models.inference import du_doan_goi
from models.logistic import LogisticNumpy


def tao_fixture(folder):
    folder = Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    csv, split = folder/"synthetic.csv", folder/"holdout.json"
    rng = np.random.default_rng(SEED)
    n = 480
    age, glucose = rng.uniform(18,82,n), rng.uniform(70,220,n)
    signal = .035*age+.005*glucose+rng.normal(0,.8,n)
    bmi = rng.uniform(18,38,n)
    bmi[::7] = np.nan
    pd.DataFrame({"id":np.arange(n),"gender":rng.choice(["Female","Male"],n),"age":age,
                  "hypertension":rng.integers(0,2,n),"heart_disease":rng.integers(0,2,n),
                  "ever_married":rng.choice(["No","Yes"],n),"work_type":rng.choice(["Govt_job","Private","Self-employed"],n),
                  "Residence_type":rng.choice(["Urban","Rural"],n),"avg_glucose_level":glucose,"bmi":bmi,
                  "smoking_status":rng.choice(["Unknown","never smoked","smokes"],n),
                  "stroke":(signal >= np.quantile(signal,.8)).astype(int)}).to_csv(csv,index=False)
    manifest = tao_manifest(csv)
    split.write_text(json.dumps(manifest),encoding="utf-8")
    X,y = nap_du_lieu(csv)
    fit, remaining = train_test_split(manifest["development_indices"],test_size=.5,random_state=SEED,stratify=y.iloc[manifest["development_indices"]])
    calibration, rest = train_test_split(remaining,test_size=2/3,random_state=SEED+1,stratify=y.iloc[remaining])
    threshold, evaluation = train_test_split(rest,test_size=.5,random_state=SEED+2,stratify=y.iloc[rest])
    roles = {"model_fit":list(fit),"calibration":list(calibration),"threshold_validation":list(threshold),"evaluation":list(evaluation)}
    return csv,split,X,y,roles


def fit_fixture(X,y,roles,projection="none",calibrate=True):
    """Chỉ fit thuật toán trên các nhóm được khai báo; không dùng nhóm evaluation."""
    bo = BoTienXuLy().fit(X.iloc[roles["model_fit"]])
    train = bo.transform(X.iloc[roles["model_fit"]]).to_numpy()
    project = None if projection == "none" else PCANumpy(2) if projection == "pca" else LDANumpy(ridge=1e-6)
    if project is not None:
        if projection == "pca":
            project.fit(train)
        else:
            project.fit(train,y.iloc[roles["model_fit"]].to_numpy())
        train = project.transform(train)
    model = LogisticNumpy(l2=.1,class_weight="balanced",max_iter=20000,tol=1e-7).fit(train,y.iloc[roles["model_fit"]].to_numpy())
    if not model.converged_:
        raise RuntimeError("Fixture chưa hội tụ.")
    calibrator = None
    if calibrate:
        calibration = bo.transform(X.iloc[roles["calibration"]]).to_numpy()
        if project is not None:
            calibration = project.transform(calibration)
        calibrator = PAVACalibrator().fit(model.predict_proba(calibration)[:,1],y.iloc[roles["calibration"]].to_numpy())
    return {"preprocessor":bo,"projection":project,"model":model,"calibrator":calibrator}


async def kiem_tra():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        csv,split,X,y,roles = tao_fixture(root)
        print("DA01-025 CỤC BỘ — DỮ LIỆU TỔNG HỢP, không đánh giá Stroke.")
        print("Số mẫu theo nhóm:", {key:len(indices) for key,indices in roles.items()})
        for projection in ("none","pca","lda"):
            bundle = fit_fixture(X,y,roles,projection)
            folder = root/(projection+"_bundle")
            meta = luu_goi_tich_hop(bundle,roles,folder,csv,split)
            expected = du_doan_goi(bundle,meta,X.iloc[roles["evaluation"]])
            restored,loaded_meta = nap_goi_tich_hop(folder,csv,split)
            actual = du_doan_goi(restored,loaded_meta,X.iloc[roles["evaluation"]])
            if not np.array_equal(expected,actual):
                raise AssertionError("Dự đoán đổi sau save/load.")
            app = tao_ung_dung(csv,split,thu_muc_mo_hinh=folder)
            try:
                sample = X.iloc[[roles["evaluation"][0]]].astype(object).where(pd.notna(X.iloc[[roles["evaluation"][0]]]),None).to_dict(orient="records")[0]
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://test") as client:
                    response = await client.post("/api/du-doan",json=sample)
                    if response.status_code != 200 or response.json()["probability_class_1"] != float(expected[0,1]):
                        raise AssertionError("API không khớp pipeline gọi trực tiếp.")
                print(f"{projection} + PAVA: save/load giữ nguyên {len(actual)} dự đoán; API 200 khớp; max_error=0.0")
            finally:
                app.state.huan_luyen_jobs.close()
        print("Không dùng nhóm test giữ riêng; không sửa gói mặc định/hiện vật Stroke.")
        print("Fixture và gói thử trong thư mục tạm đã được dọn; chưa push GitHub.")


if __name__ == "__main__":
    asyncio.run(kiem_tra())
