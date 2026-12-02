"""DA01-030: freeze development-only decisions, then explicitly score holdout.

prepare never transforms/scores the holdout. evaluate requires a reviewed lock
digest, never fits, and writes a permanent started marker before test access.
Completed evaluations can only be verified/reused, not silently rerun/refit.
"""

import argparse
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import platform

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import StratifiedKFold
from threadpoolctl import threadpool_limits

from analysis.phan_tich_ghep_cap import ROOT, atomic, csv_bytes, digest, json_bytes
from analysis.tong_hop_ket_qua import Sources, verified_paired
from data.nap import DUONG_DAN_CSV, nap_du_lieu
from data.chia_du_lieu import FILE_CHIA, SEED
from data.thu_tien_xu_ly import kiem_tra_ban_chia
from data.tien_xu_ly import BoTienXuLy
from experiments.chay_day_du import danh_sach_cau_hinh
from experiments.cau_hinh import L2_GRID, LDA_RIDGE_CV
from models.baselines import fit_baseline, diem_lop_1
from models.giam_chieu import PCANumpy, LDANumpy
from models.metrics import danh_gia_nhi_phan, pr_auc_hinh_thang
from models.calibration import brier_score
from models.thu_pca import so_chieu_can_giu

OUTPUT = ROOT/'results/final_holdout'
CODE = ('experiments/danh_gia_cuoi.py', 'experiments/chay_day_du.py', 'experiments/cau_hinh.py',
        'models/baselines.py', 'models/logistic.py', 'models/giam_chieu.py', 'models/metrics.py',
        'models/calibration.py', 'models/thu_pca.py', 'data/tien_xu_ly.py', 'data/nap.py',
        'data/chia_du_lieu.py', 'data/thu_tien_xu_ly.py')


def now():
    return datetime.now(timezone.utc).isoformat()


def versions():
    return {'python': platform.python_version(), 'numpy': np.__version__, 'pandas': pd.__version__,
            'sklearn': sklearn.__version__, 'joblib': joblib.__version__}


def code_hashes():
    # Git on Windows can change line endings; all other bytes must stay exact.
    return {name: digest((ROOT/name).read_bytes().replace(b'\r\n', b'\n')) for name in CODE}


def source_path(path):
    path = Path(path).resolve()
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def source_file(name):
    return Path(name) if Path(name).is_absolute() else ROOT/name


def development_evidence():
    src = Sources()
    summary, _ = verified_paired(src)
    folder = ROOT/'results/results_report'
    report = json.loads(src.read(folder/'manifest.json'))
    if report['complete'] is not True or report['n_test_used'] != 0:
        raise ValueError('DA01-028 report is incomplete or has used final test.')
    for name, expected in report['artifact_sha256'].items():
        if digest(src.read(folder/name)) != expected:
            raise ValueError('DA01-028 artifact changed: '+name)
    for name, expected in report['source_sha256'].items():
        if digest(src.read(source_file(name))) != expected:
            raise ValueError('DA01-028 study source changed: '+name)
    src.unchanged()
    return summary, src.hashes


def select_configurations(summary):
    configs = danh_sach_cau_hinh(21)
    ids = [c['config_id'] for c in configs]
    if (summary.config_id.duplicated().any() or set(summary.config_id) != set(ids)
            or not summary.n_folds.eq(25).all()):
        raise ValueError('Selection requires all 29 configurations and 25 folds.')
    value = summary[['pr_auc_trapezoid_mean', 'pr_auc_trapezoid_std',
                     'average_precision_mean', 'average_precision_std', 'f1_mean', 'f1_std']].to_numpy(float)
    if not np.isfinite(value).all() or ((value < 0) | (value > 1)).any():
        raise ValueError('Invalid development summary metrics.')
    lookup = summary.set_index('config_id')
    own = [c for c in configs if c['model_id'] == 'logistic_numpy_balanced']
    def best(candidates):
        maximum = max(float(lookup.loc[c['config_id'], 'pr_auc_trapezoid_mean']) for c in candidates)
        # Fixed source order; PCA fixed-k order is increasing k.
        return next(c for c in candidates if lookup.loc[c['config_id'], 'pr_auc_trapezoid_mean'] >= maximum-1e-12)
    primary = best(own)
    pca = best([c for c in own if c['projection'] == 'pca' and 'k' in c])
    chosen = []
    for config in (next(c for c in configs if c['config_id'] == 'always_negative'),
                   next(c for c in configs if c['config_id'] == 'weighted_lr_full'), pca, primary):
        if config not in chosen:
            chosen.append(config)
    policy = {'primary_metric': 'pr_auc_trapezoid', 'secondary_metrics': ['average_precision', 'f1', 'precision', 'recall', 'brier'],
              'eligible_primary_family': [c['config_id'] for c in own],
              'reason_family': 'self-written balanced Logistic full/PCA/LDA research family; other baselines remain development controls',
              'selection_rule': 'maximum 25-fold development mean; ties within 1e-12 use full-CV configuration order',
              'fixed_comparators': 'always_negative, weighted_lr_full, best fixed-k PCA; deduplicated with primary',
              'primary_config_id': primary['config_id'], 'pca_comparator_config_id': pca['config_id'],
              'timing': 'posthoc after development results were seen, before current final holdout scoring',
              'not_independent_cv_winner_claim': True}
    return chosen, policy


def project_train(train, labels, config):
    if config['projection'] == 'full':
        return None, train
    if config['projection'] == 'lda':
        projection = LDANumpy(ridge=LDA_RIDGE_CV).fit(train, labels)
    else:
        if 'k' in config:
            k = config['k']
        else:
            probe = PCANumpy(None).fit(train)
            k = so_chieu_can_giu(probe.explained_variance_ratio_, config['variance_target'])
        projection = PCANumpy(k).fit(train)
    return projection, projection.transform(train)


def transform(projection, matrix):
    return matrix if projection is None else projection.transform(matrix)


def fit_development(Xdev, ydev, dev_indices, configs, progress=print):
    if set(ydev.tolist()) != {0, 1} or min(np.bincount(ydev, minlength=2)) < 3:
        raise ValueError('Development needs at least three examples per class.')
    inner = []
    split_records = []
    for tr, va in StratifiedKFold(3, shuffle=True, random_state=SEED).split(Xdev, ydev):
        prep = BoTienXuLy().fit(Xdev.iloc[tr])
        train, validation = prep.transform(Xdev.iloc[tr]).to_numpy(), prep.transform(Xdev.iloc[va]).to_numpy()
        views = {}
        for config in configs:
            projection, matrix = project_train(train, ydev[tr], config)
            views[config['config_id']] = (matrix, transform(projection, validation))
        inner.append((views, ydev[tr], ydev[va]))
        split_records.append({'train_indices': [dev_indices[int(i)] for i in tr],
                              'validation_indices': [dev_indices[int(i)] for i in va]})
    selected, tuning = {}, []
    for config in configs:
        cid = config['config_id']
        if config['model_id'] == 'always_negative':
            selected[cid] = {}
            continue
        best_mean = -np.inf
        for l2 in L2_GRID:
            scores = []
            for views, ytr, yva in inner:
                tr, va = views[cid]
                model, _ = fit_baseline(config['model_id'], tr, ytr, {'l2': l2}, SEED)
                scores.append(pr_auc_hinh_thang(yva, diem_lop_1(model, va)))
            mean = float(np.mean(scores))
            tuning.append({'config_id': cid, 'l2': l2, 'fold_pr_auc_trapezoid': scores, 'mean': mean})
            if mean > best_mean+1e-12:
                best_mean, selected[cid] = mean, {'l2': l2}
        if progress:
            progress(f"Development-only tuning {cid}: selected {selected[cid]}", flush=True)
    prep = BoTienXuLy().fit(Xdev)
    train = prep.transform(Xdev).to_numpy()
    fitted, actual = {}, []
    for config in configs:
        cid = config['config_id']
        projection, matrix = project_train(train, ydev, config)
        model, used = fit_baseline(config['model_id'], matrix, ydev, selected[cid], SEED)
        fitted[cid] = {'projection': projection, 'model': model}
        actual.append({**config, 'params': selected[cid], 'actual_classifier': used,
                       'n_features_model': matrix.shape[1]})
    return {'preprocessor': prep, 'models': fitted}, {'selected_configurations': actual,
            'inner_splits': split_records, 'tuning': tuning, 'n_preprocessed_features': train.shape[1],
            'bmi_median_development': float(prep.bmi_.trung_vi_), 'feature_names': prep.feature_names_}


def verified_lock(output, expected=None, load_model=False):
    output = Path(output)
    raw = (output/'lock.json').read_bytes()
    locked = digest(raw)
    if (output/'LOCK.sha256').read_text(encoding='ascii').strip() != locked or (expected is not None and expected != locked):
        raise ValueError('Lock hash mismatch; do not evaluate a changed configuration.')
    lock = json.loads(raw)
    if (lock['schema_version'] != 1 or lock['stage'] != 'locked_before_holdout_scoring'
            or lock['n_test_used_at_lock'] != 0 or lock['threshold'] != .5 or lock['calibration'] != 'none'
            or lock['versions'] != versions() or lock['code_sha256_lf'] != code_hashes()):
        raise ValueError('Lock protocol, code or library versions changed.')
    for name, hashed in lock['input_sha256'].items():
        if digest(source_file(name).read_bytes()) != hashed:
            raise ValueError('Locked input changed: '+name)
    blob = (output/'model.joblib').read_bytes()
    if digest(blob) != lock['model_sha256']:
        raise ValueError('Model hash mismatch before deserialization.')
    if lock['model_state_hash'] is None:
        raise ValueError('Missing frozen model state.')
    bundle = joblib.load(io.BytesIO(blob)) if load_model else None
    if bundle is not None and (joblib.hash(bundle) != lock['model_state_hash']
                              or list(bundle['models']) != [c['config_id'] for c in lock['fit']['selected_configurations']]):
        raise ValueError('Frozen models do not match the locked configuration.')
    return lock, locked, bundle


def write_lock(output, csv, split, summary, provenance, scope, progress=print):
    """Internal reusable preparation core; tests pass synthetic sources explicitly."""
    output, csv, split = Path(output), Path(csv), Path(split)
    if output.exists() and any(output.iterdir()):
        raise ValueError('Lock folder must be empty; never overwrite a previous final lock.')
    raw_csv, raw_split = csv.read_bytes(), split.read_bytes()
    X, y = nap_du_lieu(csv)
    partition = json.loads(raw_split)
    kiem_tra_ban_chia(partition, len(y), digest(raw_csv))
    dev, test = partition['development_indices'], partition['test_indices']
    configs, policy = select_configurations(summary)
    inputs = {**provenance, source_path(csv): digest(raw_csv), source_path(split): digest(raw_split)}
    before_code = code_hashes()
    # Only these .iloc rows may enter fit, transform, tuning or predictions here.
    with threadpool_limits(limits=1):
        bundle, fitted = fit_development(X.iloc[dev], y.iloc[dev].to_numpy(), dev, configs, progress)
    for name, hashed in inputs.items():
        if digest(source_file(name).read_bytes()) != hashed:
            raise ValueError('Preparation inputs changed.')
    if code_hashes() != before_code:
        raise ValueError('Code changed during development fitting.')
    output.mkdir(parents=True, exist_ok=True)
    model = io.BytesIO(); joblib.dump(bundle, model, compress=3)
    blob = model.getvalue()
    restored = joblib.load(io.BytesIO(blob))
    original_train = bundle['preprocessor'].transform(X.iloc[dev]).to_numpy()
    restored_train = restored['preprocessor'].transform(X.iloc[dev]).to_numpy()
    for cid, original in bundle['models'].items():
        other = restored['models'][cid]
        if not np.array_equal(diem_lop_1(original['model'], transform(original['projection'], original_train)),
                              diem_lop_1(other['model'], transform(other['projection'], restored_train))):
            raise ValueError('Serialized locked model changes development predictions.')
    # Hash the deserialized representation, which may differ structurally from
    # the in-memory training representation even when all scores are identical.
    restored_state_hash = joblib.hash(joblib.load(io.BytesIO(blob)))
    lock = {'schema_version': 1, 'scope': scope, 'stage': 'locked_before_holdout_scoring',
            'locked_utc': now(), 'policy': policy, 'fit': fitted,
            'threshold': .5, 'calibration': 'none', 'bmi_method': 'median_from_fit_rows',
            'threshold_choice': 'fixed .5 from main study, not optimized on holdout; no cost ratio selected',
            'calibration_choice': '026 is separate exploratory design; no final PAVA/cost policy promoted',
            'inner_tuning': {'folds': 3, 'seed': SEED, 'metric': 'pr_auc_trapezoid', 'l2_grid': list(L2_GRID),
                             'tie_break': 'first candidate within 1e-12', 'all_preprocessing_refit_each_inner_train': True},
            'development_indices': dev, 'test_indices_reserved': test,
            'n_development': len(dev), 'n_test_reserved': len(test), 'n_test_used_at_lock': 0,
            'csv_path': source_path(csv), 'split_path': source_path(split),
            'input_sha256': inputs, 'code_sha256_lf': before_code, 'versions': versions(),
            'model_sha256': digest(blob), 'model_state_hash': restored_state_hash,
            'limitations': ['posthoc development selection, not independent CV winner evidence',
                            'all source CSV bytes are read for parsing/integrity; heldout rows never fit/transform/scored at preparation',
                            'after final evaluation, changing code/models/threshold needs a new assessment; this holdout is no longer unseen',
                            'no final PAVA/cost-ratio claims; no app model replacement']}
    atomic(output/'model.joblib', blob)
    raw_lock = json_bytes(lock)
    atomic(output/'lock.json', raw_lock)
    atomic(output/'LOCK.sha256', (digest(raw_lock)+'\n').encode('ascii'))
    text = ['# DA01-030 — Cấu hình đã khóa, chưa chấm test', '',
            f"Mô hình chính theo development: **{policy['primary_config_id']}**.",
            f"Các cấu hình chấm cố định: {', '.join(c['config_id'] for c in configs)}.",
            'Chọn bằng PR-AUC hình thang mean25fold trong họ Logistic balanced tự viết; AP/F1 riêng.',
            'Đây là lựa chọn hậu nghiệm từ development, không khẳng định cấu hình thắng độc lập.',
            'Baseline âm chỉ là đối chứng; PR-AUC hình thang của score hằng có cảnh báo endpoint.', '',
            f"Fit lại trên {len(dev)} mẫu development; inner3fold chỉ development chọn L2 .01/.1/1.",
            'Ngưỡng .5; BMI trung vị từ phần fit, schema gốc21chiều; PCA/LDA chỉ fit cùng phần train.',
            'Không hiệu chuẩn PAVA, không chọn tỷ số chi phí, không đổi mô hình ứng dụng.', '',
            '| Cấu hình | L2 | Số chiều mô hình |', '|---|---:|---:|']
    for c in fitted['selected_configurations']:
        text.append(f"| {c['config_id']} | {c['params'].get('l2', 'không có')} | {c['n_features_model']} |")
    text += ['', f"Test giữ riêng: {len(test)}; đã dùng tại lúc khóa: **0**.",
             f"SHA256 lock: `{digest(raw_lock)}`", '',
             'Lock ghi code/source/model/version hashes. Không sửa khóa sau khi xem test.',
             'Chuẩn bị mã và kiểm tra lock trước; evaluate cần truyền đúng SHA đã đọc.',
             'Nếu định tích hợp thuật toán mới từ Luân, cân nhắc đợi bản tích hợp ổn định rồi mới chấm.',
             'Chấm bản cục bộ hiện tại sẽ làm holdout không còn mới đối với các thay đổi sau đó.', '']
    atomic(output/'LOCK_README.md', '\n'.join(text).encode('utf-8'))
    if progress:
        progress(f"Locked {len(configs)} configurations; primary={policy['primary_config_id']}; development={len(dev)}; final test used=0.", flush=True)
        progress('Lock SHA256: '+digest(raw_lock), flush=True)
    return lock, digest(raw_lock)


def prepare(output=OUTPUT):
    output = Path(output)
    if (output/'lock.json').exists():
        lock, hashed, _ = verified_lock(output)
        print('Existing lock verified; no refit. Final test used at lock=0. SHA256: '+hashed)
        return lock, hashed
    summary, provenance = development_evidence()
    return write_lock(output, DUONG_DAN_CSV, FILE_CHIA, summary, provenance,
                      'stroke_local_final_protocol_not_yet_holdout_scored')


def evaluation_table(lock, bundle, Xtest, ytest, indices):
    before = joblib.hash(bundle)
    transformed = bundle['preprocessor'].transform(Xtest).to_numpy()
    metrics, rows = [], []
    for cid, fitted in bundle['models'].items():
        scores = diem_lop_1(fitted['model'], transform(fitted['projection'], transformed))
        metrics.append({'config_id': cid, 'primary': cid == lock['policy']['primary_config_id'],
                        'n_test': len(ytest), 'threshold': lock['threshold'],
                        **danh_gia_nhi_phan(ytest, scores, lock['threshold']),
                        'brier': brier_score(ytest, scores)})
        rows.extend({'config_id': cid, 'csv_row_position': int(i), 'y_true': int(y),
                     'score': float(s), 'y_pred': int(s >= lock['threshold'])}
                    for i, y, s in zip(indices, ytest, scores))
    if joblib.hash(bundle) != before or before != lock['model_state_hash']:
        raise ValueError('Transform/predict changed the frozen fitted state.')
    return pd.DataFrame(metrics), pd.DataFrame(rows)


def verify_evaluation(output, expected):
    output = Path(output)
    lock, hashed, _ = verified_lock(output, expected)
    report = json.loads((output/'evaluation.json').read_bytes())
    started = json.loads((output/'evaluation_started.json').read_bytes())
    if (report['lock_sha256'] != hashed or started['lock_sha256'] != hashed
            or report['complete'] is not True or report['n_test_used'] != lock['n_test_reserved']):
        raise ValueError('Evaluation does not match the lock.')
    for name, saved in report['artifact_sha256'].items():
        if digest((output/name).read_bytes()) != saved:
            raise ValueError('Final evaluation artifact changed: '+name)
    predictions = pd.read_csv(io.BytesIO((output/'predictions.csv').read_bytes()), converters={'score': float})
    metrics = pd.read_csv(output/'metrics.csv')
    expected_ids = [c['config_id'] for c in lock['fit']['selected_configurations']]
    if (len(predictions) != len(expected_ids)*lock['n_test_reserved'] or set(predictions.config_id) != set(expected_ids)
            or metrics.config_id.tolist() != expected_ids):
        raise ValueError('Missing final predictions/configurations.')
    _, labels = nap_du_lieu(source_file(lock['csv_path']))
    for _, row in metrics.iterrows():
        block = predictions[predictions.config_id == row.config_id]
        if (block.csv_row_position.tolist() != lock['test_indices_reserved']
                or block.y_true.tolist() != labels.iloc[lock['test_indices_reserved']].tolist()
                or not np.array_equal(block.y_pred, (block.score >= lock['threshold']).astype(int))):
            raise ValueError('Final row identities, labels or threshold changed.')
        actual = {**danh_gia_nhi_phan(block.y_true, block.score, lock['threshold']),
                  'brier': brier_score(block.y_true, block.score)}
        if any(not np.isclose(row[k], value, atol=1e-12, rtol=1e-12) for k, value in actual.items()):
            raise ValueError('Final metrics differ from saved predictions.')
    try:
        pd.testing.assert_frame_equal(metrics, pd.DataFrame(report['metrics'])[metrics.columns],
                                      check_dtype=False, check_exact=False, rtol=1e-12, atol=1e-12)
    except (AssertionError, KeyError) as exc:
        raise ValueError('Evaluation report differs from the verified metric table.') from exc
    if (report['n_test_positive'] != int(labels.iloc[lock['test_indices_reserved']].sum())
            or report['primary_config_id'] != lock['policy']['primary_config_id']
            or report['threshold'] != lock['threshold'] or report['calibration'] != lock['calibration']):
        raise ValueError('Evaluation counts or protocol mismatch.')
    print('Completed evaluation verified from saved predictions; no refit or new model selection.')
    return report


def evaluate(output, expected):
    if not isinstance(expected, str) or len(expected) != 64:
        raise ValueError('Explicit reviewed --lock-sha256 is required before accessing test rows.')
    output = Path(output)
    lock, hashed, _ = verified_lock(output, expected)
    if (output/'evaluation.json').exists():
        return verify_evaluation(output, expected)
    marker = output/'evaluation_started.json'
    if marker.exists():
        raise ValueError('A final evaluation was already started. Inspect the failure; do not silently retry or change the lock.')
    _, _, bundle = verified_lock(output, expected, load_model=True)
    # Exclusive permanent receipt is written BEFORE slicing or transforming test.
    with marker.open('xb') as stream:
        stream.write(json_bytes({'lock_sha256': hashed, 'started_utc': now(),
                                 'rule': 'no automatic retry or new selection after test access'}))
    X, y = nap_du_lieu(source_file(lock['csv_path']))
    indices = lock['test_indices_reserved']
    with threadpool_limits(limits=1):
        metrics, predictions = evaluation_table(lock, bundle, X.iloc[indices], y.iloc[indices].to_numpy(), indices)
    verified_lock(output, expected)  # Sources/code/model still match before writing results.
    atomic(output/'metrics.csv', csv_bytes(metrics))
    atomic(output/'predictions.csv', csv_bytes(predictions))
    report = {'schema_version': 1, 'complete': True, 'scope': 'single_final_holdout_after_development_lock',
              'data_scope': lock['scope'],
              'lock_sha256': hashed, 'completed_utc': now(), 'n_test_used': len(indices),
              'n_development_fit': lock['n_development'], 'n_test_positive': int(y.iloc[indices].sum()),
              'primary_config_id': lock['policy']['primary_config_id'], 'threshold': lock['threshold'],
              'calibration': lock['calibration'], 'fitted_state_unchanged': True,
              'metrics': metrics.to_dict(orient='records'),
              'interpretation': ['one holdout result, not CV mean +/- std', 'do not select a new winner/threshold from this table',
                                 'constant-score trapezoidal PR-AUC has endpoint caveat; read AP and recall/F1',
                                 'holdout no longer unseen for future changes; no app model replacement'],
              'artifact_sha256': {name: digest((output/name).read_bytes()) for name in ('metrics.csv', 'predictions.csv', 'evaluation_started.json')}}
    atomic(output/'evaluation.json', json_bytes(report))
    print(f"Final evaluation completed once: {len(indices)} heldout rows; primary={report['primary_config_id']}; no fitting or retuning.")
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('prepare', 'verify', 'evaluate'))
    parser.add_argument('--output', type=Path, default=OUTPUT)
    parser.add_argument('--lock-sha256')
    args = parser.parse_args()
    if args.mode == 'prepare':
        prepare(args.output)
    elif args.mode == 'evaluate':
        evaluate(args.output, args.lock_sha256)
    elif (args.output/'evaluation.json').exists():
        verify_evaluation(args.output, args.lock_sha256)
    elif (args.output/'evaluation_started.json').exists():
        raise ValueError('Final evaluation started but did not complete; inspect instead of silently retrying.')
    else:
        _, hashed, _ = verified_lock(args.output, args.lock_sha256)
        print('Lock verified; final evaluation has not been completed. SHA256: '+hashed)
