"""DA01-028: aggregation, paired deltas and provenance rejection checks."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from analysis.tong_hop_ket_qua import (Sources, aggregate, compare_tables,
                                       calibration_deltas, calibration_audit, CAL_METRICS)


def paired_fixture():
    rows = []
    for c in range(22):
        for f in range(25):
            for method in ('none', 'pava'):
                rows.append({'config_id': f'c{c}', 'k': c+1, 'fold_id': f,
                             'calibration': method, 'n_model_fit': 1962, 'n_calibration': 654,
                             'n_threshold_validation': 654, 'n_evaluation': 818,
                             'evaluation_positive': 40,
                             **{m: .2+f*.001+(f*.0001 if method == 'pava' else 0) for m in CAL_METRICS}})
    return pd.DataFrame(rows)


class ResultsReportTest(unittest.TestCase):
    def test_aggregate_hand_sample_std_and_count(self):
        result = aggregate(pd.DataFrame({'id': ['a']*3, 'x': [1., 2., 3.]}), ['id'], ['x']).iloc[0]
        self.assertEqual(result.x_mean, 2.)
        self.assertEqual(result.x_std, 1.)
        self.assertEqual(result.x_count, 3)

    def test_deltas_pair_by_fold_and_std_of_difference(self):
        table = paired_fixture().sample(frac=1, random_state=7)
        result = calibration_deltas(table)
        self.assertEqual(len(result), 22)
        self.assertTrue(np.allclose(result.brier_mean, .0012))
        self.assertTrue(np.allclose(result.brier_std, np.arange(25).std(ddof=1)*.0001))
        self.assertTrue(result.brier_count.eq(25).all())

    def test_deltas_reject_missing_duplicate_and_population_change(self):
        good = paired_fixture()
        bad_count = good.copy()
        bad_count.loc[1, 'n_evaluation'] = 817
        bad_method = good.copy()
        bad_method.loc[1, 'calibration'] = 'other'
        for bad in (good.iloc[:-1], pd.concat([good, good.iloc[:1]]), bad_count, bad_method):
            with self.subTest(rows=len(bad)), self.assertRaises(ValueError):
                calibration_deltas(bad)

    def test_compare_rejects_altered_missing_extra_duplicate_and_accepts_reorder(self):
        good = pd.DataFrame({'id': ['a', 'b'], 'value': [.12, .25]})
        compare_tables(good.iloc[::-1], good, ['id'])
        changed = good.copy()
        changed.loc[0, 'value'] += .001
        for bad in (changed, good.iloc[:1], pd.concat([good, good.iloc[:1]]), good.assign(extra=1)):
            with self.assertRaises(ValueError):
                compare_tables(bad, good, ['id'])

    def test_sources_detect_change_before_and_after_reread(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'source.csv'
            path.write_bytes(b'x\n1\n')
            src = Sources()
            src.read(path)
            src.unchanged()
            path.write_bytes(b'x\n2\n')
            with self.assertRaises(ValueError):
                src.unchanged()
            with self.assertRaises(ValueError):
                src.read(path)

    def test_calibration_audit_refuses_bad_signature_before_reading_scores_or_fit(self):
        # Real small identity/inputs; replace only status bytes in the read-only adapter.
        import json
        original = Sources.read
        def changed(src, path):
            raw = original(src, path)
            if Path(path).name == 'status.json':
                state = json.loads(raw)
                state['identity_sha256'] = 'tampered'
                return json.dumps(state).encode()
            return raw
        with patch.object(Sources, 'read', changed), \
             patch('models.logistic.LogisticNumpy.fit', side_effect=AssertionError('must not fit')), \
             patch('analysis.tong_hop_ket_qua.validate_checkpoint', side_effect=AssertionError('must reject first')):
            with self.assertRaisesRegex(ValueError, 'identity'):
                calibration_audit(Sources(), progress=None)


if __name__ == '__main__':
    unittest.main()
