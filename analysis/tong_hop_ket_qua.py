"""DA01-028: traceable local results report from saved studies; no training."""

import argparse
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

from analysis.phan_tich_ghep_cap import ROOT, atomic, csv_bytes, digest, json_bytes, historical_code_match
from data.nap import DUONG_DAN_CSV, nap_du_lieu
from data.chia_du_lieu import FILE_CHIA
from experiments.chia_fold import FILE_CV, kiem_tra_cv
from experiments.hieu_chuan_chi_phi import validate_checkpoint

OUTPUT = ROOT/'results/results_report'
CAL_METRICS = ['brier', 'pr_auc_trapezoid', 'average_precision', 'precision', 'recall', 'f1']


class Sources:
    """Track raw bytes, including every historical prediction file read."""
    def __init__(self):
        self.hashes = {}

    def read(self, path):
        path = Path(path)
        raw = path.read_bytes()
        key = str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)
        hashed = digest(raw)
        if key in self.hashes and self.hashes[key] != hashed:
            raise ValueError('Source changed while reading: '+key)
        self.hashes[key] = hashed
        return raw

    def table(self, path):
        return pd.read_csv(io.BytesIO(self.read(path)))

    def unchanged(self):
        for name, expected in self.hashes.items():
            path = Path(name) if Path(name).is_absolute() else ROOT/name
            if digest(path.read_bytes()) != expected:
                raise ValueError('Source changed during export: '+name)


def compare_tables(actual, expected, keys):
    """Reject missing, extra, duplicate or numerically changed aggregate rows."""
    if set(actual.columns) != set(expected.columns) or actual.duplicated(keys).any() or expected.duplicated(keys).any():
        raise ValueError('Aggregate schema or duplicate keys mismatch.')
    def ordered(frame):
        return frame.sort_values(keys).reset_index(drop=True).reindex(sorted(frame.columns), axis=1)
    try:
        pd.testing.assert_frame_equal(ordered(actual), ordered(expected), check_dtype=False,
                                      check_exact=False, rtol=1e-12, atol=1e-12)
    except AssertionError as exc:
        raise ValueError('Saved aggregate differs from verified checkpoints.') from exc


def aggregate(frame, keys, metrics):
    grouped = frame.groupby(keys)[metrics].agg(['mean', 'std', 'count'])
    grouped.columns = ['_'.join(c) for c in grouped.columns]
    return grouped.reset_index()


def calibration_audit(src, progress=print):
    folder = ROOT/'results/calibration_study'
    raw = src.read(folder/'identity.json')
    identity = json.loads(raw)
    status = json.loads(src.read(folder/'status.json'))
    inputs = [src.read(p) for p in (DUONG_DAN_CSV, FILE_CHIA, FILE_CV)]
    if (not status['complete'] or status['completed_folds'] != 25 or status['n_test_used'] != 0
            or status['identity_sha256'] != digest(raw)
            or identity['input_hashes'] != list(map(digest, inputs))
            or identity['ks'] != list(range(2, 22))):
        raise ValueError('Calibration study identity, source or completeness mismatch.')
    # Compare the full intended design, not only its display label.
    expected_design = {'model_fit_fraction': .6, 'calibration_fraction': .2, 'threshold_fraction': .2,
                       'l2': .1, 'class_weight': 'balanced', 'pava_weight': 'unit', 'tol': 1e-7,
                       'max_iter': 20000, 'lda_ridge': 1e-6, 'ratios': list(range(5, 101)),
                       'cost': '(FP + ratio*FN)/n', 'tie_break': 'highest_threshold_fewest_alerts',
                       'n_test_used': 0, 'k_selection': 'descriptive_only_not_deployment_selection'}
    if identity['design'] != expected_design:
        raise ValueError('Unexpected calibration design.')
    code_validation = {name: historical_code_match(src.read(ROOT/name), h)
                       for name, h in identity['code_hashes'].items()}
    _, y = nap_du_lieu(DUONG_DAN_CSV)
    folds = kiem_tra_cv(json.loads(inputs[2]), json.loads(inputs[1]), y.to_numpy(),
                        digest(inputs[0]), digest(inputs[1]))
    reports = []
    for fold in folds:
        checkpoint = folder/'folds'/(fold['fold_id']+'.json')
        report = json.loads(src.read(checkpoint))
        predictions = src.read(checkpoint.with_suffix('.csv'))
        if report['identity_sha256'] != digest(raw) or report['predictions_sha256'] != digest(predictions):
            raise ValueError('Calibration checkpoint hash mismatch.')
        validate_checkpoint(report, pd.read_csv(io.BytesIO(predictions), converters={'score': float}),
                            fold, y, identity['ks'])
        reports.append(report)
        if progress:
            progress(f"026 {fold['fold_id']}: scores, PAVA, thresholds and bins verified", flush=True)
    tables = {}
    for field, name, keys in (
            ('metrics', 'calibration.csv', ['config_id', 'calibration', 'fold_id']),
            ('thresholds', 'thresholds.csv', ['config_id', 'calibration', 'fold_id', 'cost_ratio_fn_fp']),
            ('reliability', 'reliability.csv', ['config_id', 'calibration', 'fold_id', 'bin_id'])):
        saved = src.table(folder/name)
        calculated = pd.DataFrame([row for r in reports for row in r[field]])
        compare_tables(saved, calculated, keys)
        tables[field] = saved
    summary = aggregate(tables['metrics'], ['config_id', 'k', 'calibration'], CAL_METRICS)
    compare_tables(src.table(folder/'summary.csv'), summary, ['config_id', 'calibration'])
    return tables, summary, code_validation


def calibration_deltas(metrics):
    keys = ['config_id', 'k', 'fold_id']
    if metrics.duplicated(keys+['calibration']).any():
        raise ValueError('Duplicate calibration pairs.')
    before = metrics[metrics.calibration == 'none'].set_index(keys).sort_index()
    after = metrics[metrics.calibration == 'pava'].set_index(keys).sort_index()
    if not before.index.equals(after.index) or set(metrics.calibration) != {'none', 'pava'}:
        raise ValueError('Missing or extra calibration method/pair.')
    if len(before) != 550 or not (before.groupby(level='config_id').size() == 25).all():
        raise ValueError('Expected 22 configurations with 25 paired folds.')
    counts = ['n_model_fit', 'n_calibration', 'n_threshold_validation', 'n_evaluation', 'evaluation_positive']
    if not before[counts].equals(after[counts]):
        raise ValueError('Calibration methods have different populations.')
    delta = (after[CAL_METRICS]-before[CAL_METRICS]).reset_index()
    return aggregate(delta, ['config_id', 'k'], CAL_METRICS)


def verified_paired(src):
    folder = ROOT/'results/paired_analysis'
    manifest = json.loads(src.read(folder/'manifest.json'))
    if (manifest['complete'] is not True or manifest['n_configurations'] != 29
            or manifest['n_tests'] != 56 or manifest['n_pairs'] != 1400
            or manifest['n_folds'] != 25 or manifest['n_test_used'] != 0):
        raise ValueError('Incomplete paired analysis.')
    required = {'plan.json', 'summary.csv', 'wilcoxon.csv', 'paired_differences.csv',
                'k_findings.md', 'k_curves.png', 'baselines.png', 'paired_deltas.png'}
    if set(manifest['artifact_sha256']) != required:
        raise ValueError('Missing paired artifacts.')
    for name, hashed in manifest['artifact_sha256'].items():
        if digest(src.read(folder/name)) != hashed:
            raise ValueError('Paired artifact hash mismatch: '+name)
    plan = json.loads(src.read(folder/'plan.json'))
    if digest(src.read(folder/'plan.json')) != manifest['plan_sha256']:
        raise ValueError('Paired plan hash mismatch.')
    for name, hashed in {**plan['provenance'], **plan['analysis_code_sha256']}.items():
        if digest(src.read(ROOT/name)) != hashed:
            raise ValueError('Historical paired-analysis source changed: '+name)
    return src.table(folder/'summary.csv'), src.table(folder/'wilcoxon.csv')


def bmi_tables(src):
    from app.du_lieu_so_sanh import doc_so_sanh
    folder = ROOT/'results/comparison'
    report = doc_so_sanh(folder, DUONG_DAN_CSV, FILE_CHIA, FILE_CV)
    src.read(folder/'so_sanh.json')
    for name, hashed in report['artifact_sha256'].items():
        if digest(src.read(folder/name)) != hashed:
            raise ValueError('Comparison artifact hash mismatch: '+name)
    # Capture the source identity/run/aggregate hashes checked by the existing reader.
    for study in ('results/experiments/full_cv', 'results/bmi_cv'):
        for name in ('identity.json', 'run.json', 'fold_metrics.csv'):
            src.read(ROOT/study/name)
    return {scope: src.table(folder/(scope+'_summary.csv')) for scope in ('bmi_common', 'bmi_all')}


def fmt(row, metric):
    return f"{row[metric+'_mean']:.6f} ± {row[metric+'_std']:.6f}"


def markdown_table(table, metrics, labels=None):
    labels = labels or ['config_id']
    columns = labels+metrics
    lines = ['| '+' | '.join(columns)+' |', '| '+' | '.join(['---']*len(columns))+' |']
    for _, row in table.iterrows():
        lines.append('| '+' | '.join([str(row[k]) for k in labels]+[fmt(row, m) for m in metrics])+' |')
    return '\n'.join(lines)


def write_report(main, cal, delta, costs, bmi, tests):
    names = ['always_negative', 'logistic_numpy_unweighted', 'logistic_sklearn_balanced',
             'random_forest_balanced', 'weighted_lr_full', 'pca_k02', 'pca_k09', 'pca_k13', 'pca_k21', 'lda_1d']
    selected = main.set_index('config_id').loc[names].reset_index()
    full = cal[cal.config_id == 'full']
    paired_full = delta.set_index('config_id').loc['full']
    scenarios = costs[(costs.config_id == 'full') & costs.cost_ratio_fn_fp.isin([5, 20, 100])]
    pca = main[main.config_id.str.match(r'pca_k\d\d$')]
    k13 = main.set_index('config_id').loc['pca_k13']
    ref = main.set_index('config_id').loc['weighted_lr_full']
    common = bmi['bmi_common']
    drop = common[common.bmi_method == 'drop_rows']
    return '\n\n'.join([
        '# DA01-028 — Dự thảo tổng hợp kết quả chính và mở rộng',
        'Bản cục bộ ngày 2026-12-02. Phân công kế hoạch: Cao Minh Luân. Triển khai trong phiên Trí có AI hỗ trợ; chưa ghi nhận Luân bàn giao. Chưa nghiệm thu/đóng Issue, chưa push. Đây là dự thảo cho báo cáo, chưa phải đánh giá test cuối.',
        '## Câu hỏi và phạm vi',
        'Giảm chiều PCA/LDA có giữ được tín hiệu phân biệt nhãn đột quỵ hiếm không? Giữ phương sai không đồng nghĩa giữ tín hiệu nhãn. Khảo sát thêm BMI thiếu, PAVA và ngưỡng theo chi phí giả định. Đầu ra là nhãn dữ liệu, không phải nguy cơ theo thời gian.',
        '| Phần | Model-fit và lựa chọn | Evaluation |\n|---|---|---|\n| Chính 020/022 | Outer train 3270–3271; inner 3-fold chọn siêu tham số | 817–818, cùng 25 fold development |\n| BMI 021 | Train từng phương pháp, ghi số mẫu bị bỏ | common observed-BMI và all tách riêng |\n| Hiệu chuẩn 026 | Trong outer train: model-fit 60%, calibration 20%, threshold-validation 20%; L2=.1 cố định | Cùng outer evaluation, classifier học ít mẫu hơn phần chính |',
        'Development 4088, test giữ riêng 1022; test cuối đã dùng: 0. 5-fold phân tầng × 5 lần lặp tạo 25 lượt đánh giá, không phải 25 tập bệnh nhân độc lập. Mọi bảng sau là mean ± sample std (ddof=1), không phải khoảng tin cậy. Không xếp hạng chung hai thiết kế huấn luyện chính và hiệu chuẩn.',
        '## 1. Baseline, Logistic và giảm chiều',
        markdown_table(selected, ['pr_auc_trapezoid', 'average_precision', 'precision', 'recall', 'f1']),
        'Bảng trên là nhóm cố định để đọc; [toàn bộ 29 cấu hình](../../results/results_report/main_summary.csv) gồm cả PCA theo tỷ lệ phương sai. PR-AUC hình thang và AP là hai phép tổng hợp khác nhau, không đổi tên hoặc thay thế lẫn nhau.',
        '![Baseline và giảm chiều](../../results/results_report/baselines.png)',
        'Baseline score hằng có PR-AUC hình thang khoảng .524339 nhưng AP .048679, recall/F1 bằng 0. Endpoint đường PR làm diện tích hình thang cao; không coi baseline này phát hiện lớp hiếm tốt. Logistic không cân bằng có F1 bằng 0 ở ngưỡng .5. Logistic balanced phát hiện nhiều nhãn 1 hơn nhưng precision thấp; Random Forest có F1 mean cao hơn trong nhóm hiển thị song không có PR-AUC/AP cao nhất. Các độ đo trả lời các đánh đổi khác nhau.',
        '## 2. Quét số chiều k và kiểm định ghép cặp',
        '![PCA theo k](../../results/results_report/k_curves.png)',
        f'Trong 20 k cố định được khảo sát, k=13 có PR-AUC mean lớn nhất quan sát: {fmt(k13,"pr_auc_trapezoid")}; full: {fmt(ref,"pr_auc_trapezoid")}. Không chọn k chỉ theo cực trị hậu nghiệm này. k thấp, đặc biệt k=2, giảm mạnh PR-AUC/AP; đường cong về gần full khi giữ thêm chiều. Các k cao trùng nhiều kết quả; không diễn giải các cấu hình trùng như bằng chứng độc lập.',
        f'Kiểm định 022 ghép bằng fold_id: 28 ứng viên × PR-AUC/F1 = 56 so sánh, một family Holm; mốc full balanced. Có {int(tests.nominal_reject_holm.sum())} quyết định danh nghĩa p_Holm<.05 trên cả hai độ đo, bao gồm chênh lệch bất lợi và baseline endpoint. Không gọi đây là số mô hình thắng. [Bảng p-value](../../results/results_report/wilcoxon.csv); [phương pháp và giới hạn chi tiết](k_findings.md).',
        'Wilcoxon yêu cầu hiệu số độc lập và đối xứng; fold CV lặp dùng chung dữ liệu nên giới hạn độc lập vẫn còn. Holm không khắc phục phụ thuộc CV hoặc chọn k sau xem kết quả. p lớn không chứng minh tương đương; p nhỏ không chứng minh thắng trên dữ liệu mới. Toàn hiệu số làm tròn bằng 0 được ghi riêng, không chạy kiểm định và quy ước p=1 bảo thủ.',
        '## 3. BMI thiếu — hai cohort phải đọc riêng',
        'Common observed-BMI: chỉ so các phương pháp trên cùng mẫu evaluation có BMI. Không dùng chênh lệch với bảng all để tuyên bố cải thiện.',
        markdown_table(common, ['pr_auc_trapezoid', 'average_precision', 'f1']),
        f'Drop-row loại {int(drop.n_train_removed_min.min())}–{int(drop.n_train_removed_max.max())} mẫu train/fold, trong đó {int(drop.train_positive_removed_min.min())}–{int(drop.train_positive_removed_max.max())} nhãn dương. Common evaluation có {int(common.n_evaluation_used_min.min())}–{int(common.n_evaluation_used_max.max())} mẫu, loại {int(common.n_evaluation_excluded_min.min())}–{int(common.n_evaluation_excluded_max.max())} mẫu/fold. Việc bỏ BMI thiếu làm mất ca dương; không chỉ là thay bộ điền khuyết.',
        'All evaluation: chỉ các phương pháp điền khuyết; drop-row không có mặt. Giữ bảng riêng để tránh so khác quần thể.',
        markdown_table(bmi['bmi_all'], ['pr_auc_trapezoid', 'average_precision', 'f1']),
        'Các cột khoảng số mẫu, số nhãn dương và số chiều đầy đủ được giữ trong hai CSV BMI. Hiện vật BMI được kiểm tra hash qua báo cáo 021; không chạy lại mô hình hoặc tuyên bố kiểm định BMI mới ở bước 028.',
        '## 4. Hiệu chuẩn PAVA — cải thiện và đánh đổi',
        'Thiết kế 026 fit preprocessor/PCA/LDA/Logistic chỉ trên model-fit 1962 mẫu; calibration 654 mẫu với 32 ca dương; threshold-validation 654–655 mẫu. PAVA dùng trọng số đơn vị trên calibration riêng. Không dùng nhãn evaluation để fit PAVA hoặc chọn ngưỡng.',
        markdown_table(full, CAL_METRICS, ['config_id', 'calibration']),
        '![Brier và PR-AUC theo k](../../results/results_report/brier_pr_auc_by_k.png)',
        f'Hiệu số ghép full, sau−trước PAVA: Brier {fmt(paired_full,"brier")}; PR-AUC hình thang {fmt(paired_full,"pr_auc_trapezoid")}; AP {fmt(paired_full,"average_precision")}; recall ở .5 {fmt(paired_full,"recall")}. Đây là mean/std của hiệu số cùng fold, không suy ra bằng cách trừ các std và không có kiểm định mới.',
        'Full Brier giảm nhưng AP giảm, dù PR-AUC hình thang tăng; recall ở .5 giảm từ khoảng .832256 xuống .028308. Vì vậy không kết luận PAVA luôn cải thiện phân loại. Thang score thay đổi làm ngưỡng .5 tạo quyết định khác; cần đánh giá riêng hiệu chuẩn, xếp hạng và ngưỡng. Trong lớp hiếm, Brier thấp cũng cần đọc cùng tỷ lệ nhãn và các độ đo khác.',
        '![Reliability ở k=2,12,21](../../results/results_report/reliability.png)',
        'Đường chéo là hiệu chuẩn lý tưởng. Điểm bin có ít mẫu có thể dao động mạnh; xem số mẫu bin từng fold trong `results/calibration_study/reliability.csv`. Hình gộp evaluation lặp, một hồ sơ xuất hiện nhiều lần; không phải kiểm định trên các bệnh nhân độc lập hoặc bằng chứng hiệu chuẩn đã hoàn hảo.',
        '## 5. Ngưỡng theo chi phí giả định',
        'Chi phí=(FP+r×FN)/n, TP/TN=0. Mỗi fold chọn ngưỡng trên threshold-validation rồi chấm outer evaluation. Ba tỷ số dưới đây được cố định để minh họa; CSV giữ đủ 96 tỷ số và 22 cấu hình, không chọn tỷ số sau xem evaluation để tuyên bố tối ưu.',
        markdown_table(scenarios, ['selected_threshold', 'evaluation_cost', 'recall', 'precision'], ['config_id', 'calibration', 'cost_ratio_fn_fp']),
        '![Chi phí và recall theo tỷ số FN/FP](../../results/results_report/cost_full.png)',
        'Tại r=20, full chưa hiệu chuẩn có cost mean khoảng .445783, sau PAVA khoảng .465001: Brier tốt hơn không bảo đảm chi phí thấp hơn. Tăng r ưu tiên tránh FN và thường tăng recall, đồng thời có thể tăng FP. Không so cost giữa r khác nhau như cùng một mục tiêu, vì hàm chi phí đã đổi.',
        'Mean ngưỡng chỉ mô tả 25 chính sách, không phải một ngưỡng chung để đưa vào ứng dụng. Phương án không cảnh báo có thể dùng sentinel >1; CSV gốc thresholds.csv giữ cờ no_alert_policy, còn cost_summary.csv ghi tỷ lệ fold chọn chính sách này tại no_alert_policy_mean. Không làm tròn sentinel thành 1 để dự đoán. Tỷ số này là giả định khảo sát, chưa được xác nhận bằng chi phí thực tế.',
        '## Dự thảo kết luận',
        'Trên development hiện có, giảm chiều vừa phải có thể cho độ đo gần full trong các lượt chia đã khảo sát; giảm xuống rất ít chiều mất tín hiệu phân biệt. Giữ phương sai cao không tự chứng minh giữ nhãn hiếm tốt nhất. LDA một chiều là phương án gọn đáng mô tả, nhưng không có đủ bằng chứng độc lập để chọn một cấu hình thắng.',
        'Cân bằng lớp hỗ trợ recall nhưng precision vẫn thấp. PAVA cải thiện Brier trong thí nghiệm này, đồng thời bộc lộ giảm AP và recall ở ngưỡng cố định. Chọn ngưỡng phải gắn mục tiêu FP/FN và được đánh giá tách khỏi dữ liệu chọn ngưỡng. BMI thiếu ảnh hưởng cả số lượng và thành phần nhãn nếu bỏ dòng.',
        '## Giới hạn, thất bại và hướng mở rộng',
        '- Chưa chấm test cuối; chưa có kiểm định trên dữ liệu ngoài, dữ liệu theo thời gian hoặc đánh giá triển khai thực tế.\n- CV lặp phụ thuộc; mean±std không phải CI. Chọn k/siêu tham số và đọc nhiều độ đo gây thiên lệch lựa chọn; không khẳng định thắng.\n- Precision thấp, baseline không cân bằng bỏ hết nhãn dương ở .5, PCA ít chiều suy giảm, PAVA giảm recall .5/AP và có trường hợp tăng cost là các kết quả bất lợi cần giữ trong báo cáo.\n- Chỉ 32 ca dương để fit PAVA/fold; bin thưa, score đồng hạng và nội suy có thể làm AP/PR-AUC khác nhau. Chưa khảo sát độ nhạy đủ với cỡ calibration hoặc phương pháp hiệu chuẩn khác.\n- Chưa chọn cấu hình triển khai. Bước sau cần khóa quy tắc chọn cấu hình/ngưỡng trên development, đánh giá lồng phù hợp nếu tiếp tục chọn, rồi chỉ chấm final holdout sau khi khóa quy trình.\n- Có thể khảo sát calibration khác, kiểm tra độ ổn định lợi ích của chỉ báo BMI thiếu trên dữ liệu mới, độ ổn định theo nhóm và độ nhạy tỷ số chi phí; đây là hướng tiếp, chưa phải kết quả đã làm.',
        '## Nguồn và tái tạo',
        '[Manifest đầu ra và SHA256](../../results/results_report/manifest.json) ghi hash mọi nguồn đã đọc, mã tổng hợp và hiện vật. Nguồn chính: 022/020; mở rộng BMI: 021; hiệu chuẩn/ngưỡng: 026. Giữ nguyên byte các kết quả lịch sử. 028 kiểm tra lại toàn bộ checkpoint 026 chỉ đọc; kiểm tra manifest và nguồn dự đoán đã audit của 022; BMI kiểm tra báo cáo/hash hiện vật và nguồn tổng hợp, không tuyên bố audit lại dự đoán từng dòng BMI.',
        '```powershell\n.\\.venv\\Scripts\\python.exe -X utf8 -m analysis.tong_hop_ket_qua\n```',
        'Bản đầy đủ xuất tại `results/results_report/report.md`; bản đọc trong docs tại `docs/analysis/results_findings.md`. Hai bản có cùng nội dung phân tích, đường dẫn tương đối điều chỉnh theo vị trí. Chưa cập nhật giao diện, chưa thay model/score/ngưỡng ứng dụng.',
    ])+'\n'


def cost_plot(costs, output):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), layout='constrained')
    full = costs[costs.config_id == 'full']
    for method in ('none', 'pava'):
        block = full[full.calibration == method]
        for ax, metric in zip(axes, ('evaluation_cost', 'recall')):
            x, y = block.cost_ratio_fn_fp.to_numpy(), block[metric+'_mean'].to_numpy()
            sd = block[metric+'_std'].to_numpy()
            ax.plot(x, y, label=method)
            ax.fill_between(x, y-sd, y+sd, alpha=.15)
            ax.set(xlabel='Assumed FN/FP cost ratio', ylabel=metric)
            ax.legend(); ax.grid(alpha=.2)
    fig.suptitle('Full model, 25 folds: mean +/- sample std, not confidence intervals')
    fig.savefig(output/'cost_full.png', dpi=150)
    plt.close(fig)


def build(output=OUTPUT, progress=print):
    output = Path(output)
    src = Sources()
    src.read(Path(__file__))
    main, tests = verified_paired(src)
    tables, cal, code_validation = calibration_audit(src, progress)
    delta = calibration_deltas(tables['metrics'])
    costs = aggregate(tables['thresholds'], ['config_id', 'k', 'calibration', 'cost_ratio_fn_fp'],
                      ['selected_threshold', 'evaluation_cost', 'recall', 'precision', 'f1', 'fp', 'fn', 'no_alert_policy'])
    bmi = bmi_tables(src)
    export = {'main_summary.csv': main, 'pca_summary.csv': main[main.config_id.str.match(r'pca_k\d\d$')],
              'calibration_summary.csv': cal, 'calibration_deltas.csv': delta,
              'cost_summary.csv': costs, 'wilcoxon.csv': tests,
              **{scope+'_summary.csv': t for scope, t in bmi.items()}}
    output.mkdir(parents=True, exist_ok=True)
    # Never leave an old completed manifest certifying a partially refreshed export.
    atomic(output/'manifest.json', json_bytes({'schema_version': 1, 'complete': False}))
    for name, table in export.items():
        atomic(output/name, csv_bytes(table))
    images = {name: ROOT/'results/paired_analysis'/name for name in ('k_curves.png', 'baselines.png', 'paired_deltas.png')}
    images.update({name: ROOT/'results/calibration_study'/name for name in ('reliability.png', 'brier_pr_auc_by_k.png')})
    for name, path in images.items():
        atomic(output/name, src.read(path))
    cost_plot(costs, output)
    text = write_report(main, cal, delta, costs, bmi, tests)
    portable = text.replace('../../results/results_report/', './').replace('(k_findings.md)', '(../paired_analysis/k_findings.md)')
    atomic(output/'report.md', portable.encode('utf-8'))
    if output.resolve() == OUTPUT.resolve():
        atomic(ROOT/'docs/analysis/results_findings.md', text.encode('utf-8'))
    src.unchanged()
    files = list(export)+list(images)+['cost_full.png', 'report.md']
    manifest = {'schema_version': 1, 'complete': True, 'n_test_used': 0, 'n_folds': 25,
                'table_rows': {name: len(t) for name, t in export.items()},
                'std_ddof': 1, 'no_training': True, 'source_sha256': src.hashes,
                'calibration_code_validation': code_validation,
                'artifact_sha256': {name: digest((output/name).read_bytes()) for name in files}}
    if output.resolve() == OUTPUT.resolve():
        manifest['docs_report'] = {'path': 'docs/analysis/results_findings.md',
                                   'sha256': digest(text.encode('utf-8'))}
    atomic(output/'manifest.json', json_bytes(manifest))
    if progress:
        progress('028 report complete: main/BMI/calibration scopes separate; no training; final test used=0.', flush=True)
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    build(parser.parse_args().output)
