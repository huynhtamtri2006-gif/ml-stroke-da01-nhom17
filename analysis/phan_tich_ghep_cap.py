"""DA01-022 local: audit saved scores, paired descriptive analysis and Wilcoxon.

This is a post-hoc analysis, not a pre-registration before training. No model
fitting or evaluation on the final holdout is performed here.
"""

import argparse
import hashlib
import io
import json
from pathlib import Path
import platform

import numpy as np
import pandas as pd
import scipy
from scipy.stats import wilcoxon

from data.nap import DUONG_DAN_CSV, nap_du_lieu
from data.chia_du_lieu import FILE_CHIA
from experiments.chia_fold import FILE_CV, kiem_tra_cv
from experiments.chay_day_du import danh_sach_cau_hinh, _check_checkpoint
from analysis.so_sanh import METRICS, tong_hop

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/"results/experiments/full_cv"
OUTPUT = ROOT/"results/paired_analysis"
REFERENCE = "weighted_lr_full"
TEST_METRICS = ("pr_auc_trapezoid", "f1")
ALPHA = .05
ROUND_DECIMALS = 12


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)+"\n").encode("utf-8")


def atomic(path, raw):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix(path.suffix+".tmp")
    temporary.write_bytes(raw)
    temporary.replace(path)


def csv_bytes(table):
    return table.to_csv(index=False,lineterminator="\n").encode("utf-8")


def historical_code_match(raw,expected):
    """Allow only a recorded CRLF->LF byte conversion, never arbitrary code edits."""
    actual=digest(raw)
    if actual==expected:
        kind="byte_exact"
    elif b"\r\n" in raw and digest(raw.replace(b"\r\n",b"\n"))==expected:
        kind="crlf_to_lf_exact_digest"
    else:
        raise ValueError("Historical algorithm source differs beyond Windows line endings.")
    return {"stored_sha256":expected,"current_sha256":actual,"match_kind":kind}


def holm(pvalues):
    """Step-down adjusted p: cumulative max of (m-i)*p_sorted, capped at 1."""
    p=np.asarray(pvalues)
    if p.ndim!=1 or not p.size or p.dtype.kind not in "iuf" or not np.isfinite(p).all() or ((p<0)|(p>1)).any():
        raise ValueError("p-values must be finite numbers in [0,1].")
    order=np.argsort(p,kind="stable")
    adjusted=np.minimum(1.,np.maximum.accumulate(p[order]*np.arange(len(p),0,-1)))
    result=np.empty(len(p))
    result[order]=adjusted
    return result


def test_difference(differences):
    """Pass rounded paired differences to SciPy, with an explicit all-zero case."""
    raw=np.asarray(differences)
    if raw.shape!=(25,) or raw.dtype.kind not in "iuf" or not np.isfinite(raw).all():
        raise ValueError("Exactly 25 finite paired differences are required.")
    d=np.round(raw.astype(float),ROUND_DECIMALS)
    n=int(np.count_nonzero(d))
    result={"n_pairs":25,"n_nonzero":n,"n_zero":25-n,
            "n_positive":int((d>0).sum()),"n_negative":int((d<0).sum()),
            "mean_difference":float(raw.mean()),"std_difference_ddof1":float(raw.std(ddof=1)),
            "median_difference":float(np.median(raw)),"normal_approximation_few_nonzero":n<10}
    if n==0:
        result.update(statistic=None,p_raw=1.,test_performed=False,
                      p_source="conservative_one_all_rounded_differences_zero")
    else:
        tested=wilcoxon(d,zero_method="pratt",correction=False,alternative="two-sided",
                        method="asymptotic",nan_policy="raise")
        if not np.isfinite([tested.statistic,tested.pvalue]).all():
            raise ValueError("Wilcoxon returned non-finite results; do not silently omit this pair.")
        result.update(statistic=float(tested.statistic),p_raw=float(tested.pvalue),test_performed=True,
                      p_source="scipy_wilcoxon_pratt_two_sided_asymptotic")
    return result


def paired_analysis(table, ids, fold_ids):
    """Join by fold identity, never by input row order; apply one Holm family."""
    _,summary=tong_hop(table,ids,fold_ids)
    if REFERENCE not in ids or len(ids)!=len(set(ids)):
        raise ValueError("Unique configuration ids must include the fixed reference.")
    rows,details=[],[]
    align_fields=("repeat","fold","seed","n_evaluation","evaluation_positive","n_train","train_positive")
    reference=table[table.config_id==REFERENCE].set_index("fold_id").loc[fold_ids]
    for config in ids:
        if config==REFERENCE:
            continue
        candidate=table[table.config_id==config].set_index("fold_id").loc[fold_ids]
        if any(not candidate[key].equals(reference[key]) for key in align_fields):
            raise ValueError("Paired folds have different seeds, counts or populations.")
        for metric in TEST_METRICS:
            d=candidate[metric].to_numpy()-reference[metric].to_numpy()
            rows.append({"candidate":config,"reference":REFERENCE,"metric":metric,
                         "candidate_mean":float(candidate[metric].mean()),
                         "reference_mean":float(reference[metric].mean()),
                         "constant_score_endpoint_caveat":config=="always_negative",
                         **test_difference(d)})
            details.extend({"candidate":config,"reference":REFERENCE,"metric":metric,"fold_id":f,
                            "candidate_value":float(candidate.loc[f,metric]),
                            "reference_value":float(reference.loc[f,metric]),
                            "difference_raw":float(v),"difference_for_test":float(np.round(v,ROUND_DECIMALS))}
                           for f,v in zip(fold_ids,d))
    adjusted=holm([r["p_raw"] for r in rows])
    for row,p in zip(rows,adjusted):
        row.update(p_holm=float(p),family_size=len(rows),alpha=ALPHA,
                   nominal_reject_holm=bool(p<ALPHA),
                   interpretation="not_independent_cv_evidence_no_winner_claim")
    return summary,pd.DataFrame(rows),pd.DataFrame(details)


def audited_table(source=SOURCE,csv=DUONG_DAN_CSV,split=FILE_CHIA,cv=FILE_CV,progress=print):
    """Read-only audit of every saved fold against its row-level predictions."""
    source=Path(source)
    paths=list(map(Path,(csv,split,cv)))
    snapshots={}
    def read(path):
        path=Path(path)
        blob=path.read_bytes()
        snapshots[path]=digest(blob)
        return blob
    inputs=list(map(read,paths))
    _,y=nap_du_lieu(paths[0])
    hashes=list(map(digest,inputs))
    folds=kiem_tra_cv(json.loads(inputs[2]),json.loads(inputs[1]),y.to_numpy(),hashes[0],hashes[1])
    configs=danh_sach_cau_hinh(21)
    identity=json.loads(read(source/"identity.json"))
    state=json.loads(read(source/"run.json"))
    signature=digest(json.dumps(identity,sort_keys=True).encode())
    if (state["complete"] is not True or state["records_completed"]!=725 or state["n_test_used"]!=0
            or state["run_signature"]!=signature or identity["configs"]!=configs
            or identity["threshold"]!=.5 or identity["calibration"]!="none"
            or [identity[k] for k in ("source_sha256","holdout_manifest_sha256","cv_manifest_sha256")]!=hashes):
        raise ValueError("CV is incomplete or does not match the expected protocol/source.")
    source_validation={name:historical_code_match(read(ROOT/name),expected)
                       for name,expected in identity["code_sha256"].items()}
    records=[]
    for fold in folds:
        path=source/"folds"/(fold["fold_id"]+".json")
        report=json.loads(read(path))
        blob=read(path.with_suffix(".csv"))
        if report["run_signature"]!=signature or report["predictions_sha256"]!=digest(blob):
            raise ValueError("CV checkpoint signature or prediction hash mismatch.")
        predictions=pd.read_csv(io.BytesIO(blob),converters={"score":float})
        _check_checkpoint(report,predictions,fold,configs,y)
        records.extend(report["metrics"])
        if progress:
            progress(f"{fold['fold_id']}: saved predictions and metrics verified",flush=True)
    table=pd.read_csv(io.BytesIO(read(source/"fold_metrics.csv")),converters={m:float for m in METRICS})
    try:
        pd.testing.assert_frame_equal(table,pd.DataFrame(records)[table.columns],check_dtype=False,
                                      check_exact=False,rtol=1e-13,atol=1e-14)
    except AssertionError as exc:
        raise ValueError("Aggregate metrics differ from verified fold checkpoints.") from exc
    for path,expected in snapshots.items():
        if digest(path.read_bytes())!=expected:
            raise ValueError("Source changed during audit.")
    provenance={str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path):value for path,value in snapshots.items()}
    return table,configs,[f["fold_id"] for f in folds],provenance,source_validation


def findings(summary,tests):
    def value(config,metric):
        row=summary.set_index("config_id").loc[config]
        return f"{row[metric+'_mean']:.6f} ± {row[metric+'_std']:.6f}"
    pca=summary[summary.config_id.str.match(r"pca_k\d\d$")]
    best=float(pca.pr_auc_trapezoid_mean.max())
    near=pca[pca.pr_auc_trapezoid_mean>=best-1e-12].config_id.tolist()
    baseline=summary.set_index("config_id").loc["always_negative"]
    lines=["# DA01-022 — Phân tích k và kiểm định ghép cặp cục bộ", "",
           "Phân công kế hoạch: Cao Minh Luân. Triển khai trong phiên Trí có AI hỗ trợ; chưa ghi nhận Luân bàn giao.",
           "Bản tổng hợp tự sinh từ kết quả DA01-020 đã kiểm tra; chưa nghiệm thu/đóng Issue, chưa push GitHub.","",
           "## Phạm vi và phương pháp", "",
           "29 cấu hình × 25 fold (5×5), cùng development và toàn outer evaluation; BMI trung vị train, chưa hiệu chuẩn, ngưỡng .5. Test cuối dùng 0.",
           "Mean ± sample std (ddof=1) mô tả biến thiên, không phải khoảng tin cậy; không coi 25 fold lặp là độc lập.",
           "Các ứng viên được tinh chỉnh L2/siêu tham số bằng inner CV chỉ trong outer train. Quét k là khảo sát; cực trị của bảng không phải kết quả độc lập sau chọn k.","",
           "Logistic NumPy balanced đủ đặc trưng là mốc cố định. Kiểm tra cả 28 cấu hình còn lại theo PR-AUC hình thang (chính) và F1 (phụ), một family Holm gồm 56 phép so sánh; alpha=.05.",
           "Ghép bằng fold_id và đối chiếu seed/counts, không theo thứ tự dòng. Δ=ứng viên−mốc. Hiệu số làm tròn 12 chữ số chỉ khi đưa vào kiểm định; bảng độ đo/mean Δ giữ giá trị gốc.",
           "SciPy Wilcoxon hai phía, Pratt cho zero, xấp xỉ chuẩn, không continuity correction. Nếu toàn bộ hiệu số sau làm tròn bằng 0: không chạy SciPy, W để trống, quy ước p=1 bảo thủ để giữ đủ family; không coi đây là bằng chứng tương đương.",
           "Kế hoạch phân tích này được khóa trước khi tính p-value ở bước022 nhưng sau khi đã xem bảng CV ở các bước trước; không phải tiền đăng ký từ trước thí nghiệm.","",
           "## Các số mô tả", "",
           "| Cấu hình cố định để đọc | PR-AUC hình thang | AP | F1 ở .5 |", "|---|---:|---:|---:|"]
    for config in ("always_negative","logistic_numpy_unweighted","logistic_sklearn_balanced","random_forest_balanced",REFERENCE,"pca_k02","pca_k09","pca_k21","lda_1d"):
        lines.append(f"| {config} | {value(config,'pr_auc_trapezoid')} | {value(config,'average_precision')} | {value(config,'f1')} |")
    lines.extend(["",f"Trong nhóm PCA k cố định, mức PR-AUC trung bình lớn nhất quan sát được: {', '.join(near)}, khoảng {best:.6f} (ngưỡng đồng hạng số học1e-12). Đây chỉ là mô tả sau quét, không chọn k triển khai.","",
                  f"Baseline score hằng có PR-AUC hình thang {baseline.pr_auc_trapezoid_mean:.6f} nhưng AP {baseline.average_precision_mean:.6f}, recall/F1 bằng0. PR-AUC này phụ thuộc endpoint của đường PR; không diễn giải nó là baseline phát hiện lớp hiếm tốt hơn hay cấu hình thắng.","",
                  "## Kiểm định và giới hạn", "",
                  "Bảng đầy đủ tại `results/paired_analysis/wilcoxon.csv`; hiệu số từng cặp tại `paired_differences.csv`. Trạng thái nominal_reject_holm chỉ là quyết định theo mô hình giả định của kiểm định.",
                  "Wilcoxon giả định các hiệu số độc lập và phân phối đối xứng dưới giả thuyết không. Outer CV lặp dùng chung dữ liệu nên giả định độc lập không thỏa đầy đủ. Holm xử lý nhiều so sánh, không sửa phụ thuộc do tái sử dụng mẫu hoặc thiên lệch chọn k.",
                  "p-value không là xác suất mô hình đúng; p lớn không chứng minh tương đương; p nhỏ trong thiết kế này không đủ chứng minh cấu hình thắng trên dữ liệu mới. Với ít cặp khác0, xấp xỉ chuẩn còn yếu hơn; xem cờ normal_approximation_few_nonzero.","",
                  "| Độ đo | Số so sánh | p_Holm < .05 (danh nghĩa) | Toàn hiệu số làm tròn bằng0 |", "|---|---:|---:|---:|"])
    for metric in TEST_METRICS:
        block=tests[tests.metric==metric]
        lines.append(f"| {metric} | {len(block)} | {int(block.nominal_reject_holm.sum())} | {int((block.n_nonzero==0).sum())} |")
    lines.extend(["", "Khi p_Holm≥.05: chưa đủ bằng chứng phân biệt theo kiểm định đã chọn, không khẳng định hai mô hình bằng nhau. Khi p_Holm<.05: chỉ báo cáo chênh lệch và tín hiệu danh nghĩa kèm giới hạn CV; không tuyên bố thắng.","",
                  "Không gộp BMI common với toàn evaluation, không trộn nghiên cứu hiệu chuẩn026 có số mẫu model-fit khác. Chưa dùng test cuối hoặc huấn luyện lại, chưa thay giao diện/điểm số cũ.","",
                  "## Hiện vật và tái tạo", "",
                  "`results/summary.csv` sao bảng29cấu hình; `results/paired_analysis/` có plan, summary, wilcoxon, paired_differences, baPNG và manifest SHA256/provenance. Giữ các nguồn cũ nguyên byte.","",
                  "```powershell", ".\\.venv\\Scripts\\python.exe -X utf8 -m analysis.phan_tich_ghep_cap", "```", "",
                  "## Tài liệu phương pháp", "",
                  "- [SciPy Wilcoxon: giả định, ties/zeros và roundoff](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.wilcoxon.html).",
                  "- [statsmodels: Holm step-down Bonferroni](https://www.statsmodels.org/stable/_modules/statsmodels/stats/multitest.html).", ""])
    return "\n".join(lines)


def build(source=SOURCE,output=OUTPUT,progress=print):
    output=Path(output)
    table,configs,fold_ids,provenance,source_validation=audited_table(source,progress=progress)
    ids=[c["config_id"] for c in configs]
    plan={"schema_version":1,"scope":"posthoc_paired_cv_descriptive_not_independent_confirmation",
          "reference":REFERENCE,"candidates":[c for c in ids if c!=REFERENCE],"metrics":list(TEST_METRICS),
          "family_size":56,"multiple_testing":"Holm_one_family_across_both_metrics", "alpha":ALPHA,
          "wilcoxon":{"zero_method":"pratt","method":"asymptotic","alternative":"two-sided","correction":False},
          "difference_round_decimals":ROUND_DECIMALS,"all_zero_policy":"no_test_statistic_null_p_one_for_Holm",
          "n_folds":25,"n_test_used":0,"analysis_timing":"after_CV_metrics_seen_before_current_pvalues",
          "versions":{"python":platform.python_version(),"numpy":np.__version__,"pandas":pd.__version__,"scipy":scipy.__version__},
          "provenance":provenance,
          "historical_source_validation":source_validation,
          "analysis_code_sha256":{name:digest((ROOT/name).read_bytes()) for name in ("analysis/phan_tich_ghep_cap.py","analysis/ve_phan_tich_ghep_cap.py")}}
    target=output/"plan.json"
    if target.exists() and json.loads(target.read_bytes())!=plan:
        raise ValueError("Analysis plan/source changed; use a new --output folder instead of mixing runs.")
    atomic(target,json_bytes(plan))
    summary,tests,pairs=paired_analysis(table,ids,fold_ids)
    if len(tests)!=56 or len(pairs)!=1400:
        raise ValueError("Incomplete paired analysis; no partial conclusions.")
    for name,data in (("summary.csv",summary),("wilcoxon.csv",tests),("paired_differences.csv",pairs)):
        atomic(output/name,csv_bytes(data))
    from analysis.ve_phan_tich_ghep_cap import plot
    plot(summary,tests,output)
    text=findings(summary,tests)
    atomic(output/"k_findings.md",text.encode("utf-8"))
    if output.resolve()==OUTPUT.resolve():
        atomic(ROOT/"results/summary.csv",csv_bytes(summary))
        atomic(ROOT/"docs/analysis/k_findings.md",text.encode("utf-8"))
    for name,expected in {**provenance,**plan["analysis_code_sha256"]}.items():
        path=Path(name) if Path(name).is_absolute() else ROOT/name
        if digest(path.read_bytes())!=expected:
            raise ValueError("Source changed during analysis; do not use unfinished output.")
    artifacts=["plan.json","summary.csv","wilcoxon.csv","paired_differences.csv","k_findings.md","k_curves.png","baselines.png","paired_deltas.png"]
    manifest={"schema_version":1,"complete":True,"n_configurations":29,"n_folds":25,"n_test_used":0,
              "n_tests":56,"n_pairs":1400,"plan_sha256":digest(target.read_bytes()),
              "artifact_sha256":{name:digest((output/name).read_bytes()) for name in artifacts}}
    atomic(output/"manifest.json",json_bytes(manifest))
    if progress:
        progress("29 configurations, 56 comparisons, 1400 paired differences; no training; final test used=0.",flush=True)
    return summary,tests,pairs


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=OUTPUT)
    args=parser.parse_args()
    build(output=args.output)
