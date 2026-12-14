"""Synthetic test fixture for calibration checks; no web/API dependency.

Extracted unchanged from the DA01-025 fixture authored in Tri's AI-assisted session.
This helper permits testing DA01-026 before publishing the application integration.
It reads no real Stroke records and does not change saved experiment results.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from data.chia_du_lieu import tao_manifest, SEED
from data.nap import nap_du_lieu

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
