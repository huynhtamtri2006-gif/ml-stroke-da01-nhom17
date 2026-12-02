"""DA01-030: synthetic-only final protocol, isolation, freeze and one-shot checks."""

from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import joblib
import numpy as np
import pandas as pd

from experiments.kiem_tra_tich_hop import tao_fixture
from experiments.chay_day_du import danh_sach_cau_hinh
from experiments.danh_gia_cuoi import (write_lock, verified_lock, select_configurations,
                                      evaluate, verify_evaluation, digest)
from data.tien_xu_ly import BoTienXuLy
from models.logistic import LogisticNumpy
from models.giam_chieu import PCANumpy, LDANumpy
from models.calibration import PAVACalibrator


def summary_fixture():
    rows = []
    for config in danh_sach_cau_hinh(21):
        rows.append({'config_id': config['config_id'], 'n_folds': 25,
                     'pr_auc_trapezoid_mean': .3 if config['config_id'] == 'lda_1d' else
                         .25 if config['config_id'] == 'pca_k13' else .6 if config['config_id'] == 'always_negative' else .2,
                     'pr_auc_trapezoid_std': .01, 'average_precision_mean': .2,
                     'average_precision_std': .01, 'f1_mean': .2, 'f1_std': .01})
    return pd.DataFrame(rows)


class FinalEvaluationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        cls.csv, cls.split, _, _, _ = tao_fixture(cls.root/'fixture')
        cls.summary = summary_fixture()
        cls.base = cls.root/'base'
        cls.lock, cls.hashed = write_lock(cls.base, cls.csv, cls.split, cls.summary, {},
                                         'synthetic_fixture_not_stroke', progress=None)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.case = tempfile.TemporaryDirectory()
        self.addCleanup(self.case.cleanup)
        self.folder = Path(self.case.name)/'locked'
        shutil.copytree(self.base, self.folder)

    def test_selection_is_keyed_and_control_endpoint_cannot_win(self):
        configs, policy = select_configurations(self.summary.sample(frac=1, random_state=7))
        self.assertEqual(policy['primary_config_id'], 'lda_1d')
        self.assertEqual(policy['pca_comparator_config_id'], 'pca_k13')
        self.assertEqual([c['config_id'] for c in configs], ['always_negative', 'weighted_lr_full', 'pca_k13', 'lda_1d'])
        tied = self.summary.copy()
        tied.loc[tied.config_id == 'pca_k12', 'pr_auc_trapezoid_mean'] = .25
        self.assertEqual(select_configurations(tied)[1]['pca_comparator_config_id'], 'pca_k12')

    def test_selection_rejects_missing_duplicate_wrong_count_or_nan(self):
        bad_count = self.summary.copy(); bad_count.loc[0, 'n_folds'] = 24
        bad_value = self.summary.copy(); bad_value.loc[0, 'f1_mean'] = np.nan
        for frame in (self.summary.iloc[:-1], pd.concat([self.summary, self.summary.iloc[:1]]), bad_count, bad_value):
            with self.assertRaises(ValueError):
                select_configurations(frame)

    def test_prepare_does_not_fit_transform_or_tune_on_holdout(self):
        heldout = set(self.lock['test_indices_reserved'])
        seen = set()
        original_fit, original_transform = BoTienXuLy.fit, BoTienXuLy.transform
        def wrapped(original):
            def call(obj, frame):
                self.assertFalse(set(frame.index) & heldout)
                seen.update(frame.index)
                return original(obj, frame)
            return call
        with patch.object(BoTienXuLy, 'fit', wrapped(original_fit)), \
             patch.object(BoTienXuLy, 'transform', wrapped(original_transform)):
            lock, _ = write_lock(Path(self.case.name)/'fresh', self.csv, self.split, self.summary,
                                  {}, 'synthetic_fixture_not_stroke', progress=None)
        self.assertEqual(seen, set(lock['development_indices']))
        self.assertEqual(lock['n_test_used_at_lock'], 0)
        for fold in lock['fit']['inner_splits']:
            self.assertFalse(set(fold['train_indices']+fold['validation_indices']) & heldout)
            self.assertFalse(set(fold['train_indices']) & set(fold['validation_indices']))

    def test_changing_holdout_features_and_labels_leaves_fitted_state_identical(self):
        csv, split = Path(self.case.name)/'changed.csv', Path(self.case.name)/'changed_split.json'
        table = pd.read_csv(self.csv)
        ix = self.lock['test_indices_reserved']
        table.loc[ix, 'age'] = 1e6
        table.loc[ix, 'bmi'] = 1e5
        table.loc[ix, 'stroke'] = 1-table.loc[ix, 'stroke']
        table.to_csv(csv, index=False)
        partition = json.loads(self.split.read_bytes())
        partition['source_sha256'] = digest(csv.read_bytes())
        split.write_text(json.dumps(partition), encoding='utf-8')
        changed, _ = write_lock(Path(self.case.name)/'changed', csv, split, self.summary, {},
                                'synthetic_fixture_not_stroke', progress=None)
        self.assertEqual(changed['model_state_hash'], self.lock['model_state_hash'])
        self.assertEqual(changed['fit'], self.lock['fit'])

    def test_evaluation_needs_explicit_matching_reviewed_hash(self):
        with patch('experiments.danh_gia_cuoi.nap_du_lieu', side_effect=AssertionError('no test access')):
            for value in (None, 'wrong', '0'*64):
                with self.assertRaises(ValueError):
                    evaluate(self.folder, value)
        self.assertFalse((self.folder/'evaluation_started.json').exists())

    def test_frozen_evaluate_has_no_fit_and_completed_rerun_only_verifies(self):
        before = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        with ExitStack() as stack:
            for cls in (BoTienXuLy, LogisticNumpy, PCANumpy, LDANumpy, PAVACalibrator):
                stack.enter_context(patch.object(cls, 'fit', side_effect=AssertionError('final stage must never fit')))
            stack.enter_context(patch('experiments.danh_gia_cuoi.fit_baseline', side_effect=AssertionError('no fit')))
            report = evaluate(self.folder, self.hashed)
            self.assertEqual(report['n_test_used'], 96)
            self.assertEqual(report['data_scope'], 'synthetic_fixture_not_stroke')
            self.assertTrue(report['fitted_state_unchanged'])
            self.assertEqual(len(report['metrics']), 4)
            with patch('experiments.danh_gia_cuoi.evaluation_table', side_effect=AssertionError('no new prediction')), \
                 patch('experiments.danh_gia_cuoi.joblib.load', side_effect=AssertionError('no reload needed')):
                cached = evaluate(self.folder, self.hashed)
                self.assertEqual(cached, report)
        for name, raw in before.items():
            self.assertEqual((self.folder/name).read_bytes(), raw)

    def test_lock_or_model_tamper_rejected_before_deserialization(self):
        model = self.folder/'model.joblib'
        model.write_bytes(b'not a model')
        with patch('experiments.danh_gia_cuoi.joblib.load', side_effect=AssertionError('must reject first')):
            with self.assertRaisesRegex(ValueError, 'Model hash'):
                verified_lock(self.folder, self.hashed, load_model=True)
        shutil.copyfile(self.base/'model.joblib', model)
        (self.folder/'lock.json').write_bytes((self.folder/'lock.json').read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError, 'Lock hash'):
            verified_lock(self.folder)

    def test_changed_code_versions_or_input_refused(self):
        for function in ('code_hashes', 'versions'):
            with patch('experiments.danh_gia_cuoi.'+function, return_value={}):
                with self.assertRaises(ValueError):
                    verified_lock(self.folder)
        fake = Path(self.case.name)/'fake.csv'; fake.write_bytes(b'changed')
        with patch('experiments.danh_gia_cuoi.source_file', return_value=fake):
            with self.assertRaisesRegex(ValueError, 'input changed'):
                verified_lock(self.folder)

    def test_failed_started_evaluation_does_not_automatically_retry(self):
        with patch('experiments.danh_gia_cuoi.evaluation_table', side_effect=RuntimeError('fixture failure')):
            with self.assertRaises(RuntimeError):
                evaluate(self.folder, self.hashed)
        self.assertTrue((self.folder/'evaluation_started.json').exists())
        with self.assertRaisesRegex(ValueError, 'already started'):
            evaluate(self.folder, self.hashed)

    def test_stored_predictions_or_json_metric_tamper_is_detected(self):
        evaluate(self.folder, self.hashed)
        path = self.folder/'evaluation.json'
        original = path.read_bytes()
        report = json.loads(original)
        report['metrics'][1]['recall'] = .999
        path.write_text(json.dumps(report), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'report differs'):
            verify_evaluation(self.folder, self.hashed)
        path.write_bytes(original)
        predictions = self.folder/'predictions.csv'
        predictions.write_bytes(predictions.read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError, 'artifact changed'):
            verify_evaluation(self.folder, self.hashed)


if __name__ == '__main__':
    unittest.main()
