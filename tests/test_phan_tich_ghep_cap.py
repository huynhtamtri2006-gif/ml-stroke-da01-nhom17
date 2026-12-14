"""DA01-022: hand calculations, keyed pairing, strict input/audit checks."""

import math
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from analysis.phan_tich_ghep_cap import (holm,test_difference,paired_analysis,audited_table,
                                        REFERENCE,SOURCE,historical_code_match,digest)
from models.logistic import LogisticNumpy


def fixture():
    ids=[REFERENCE,"pca_k02","lda_1d"]
    folds=[f"r{r:02d}_f{f:02d}" for r in range(1,6) for f in range(1,6)]
    rows=[]
    for j,config in enumerate(ids):
        for i,fold in enumerate(folds):
            value=.2+j*.01+.001*math.sin(i)
            rows.append({"config_id":config,"fold_id":fold,"repeat":i//5+1,"fold":i%5+1,
                         "seed":20262027+i//5,"n_train":320,"n_evaluation":80,
                         "train_positive":16,"evaluation_positive":4,"n_features_model":21 if j==0 else 2 if j==1 else 1,
                         "projection":"full" if j==0 else "pca" if j==1 else "lda",
                         "threshold":.5,"n_test_used":0,"pr_auc_trapezoid":value,
                         "average_precision":value+.01,"f1":value+.02,"precision":value-.05,"recall":value+.2})
    return pd.DataFrame(rows),ids,folds


class PairedAnalysisTest(unittest.TestCase):
    def test_windows_line_endings_are_recorded_but_code_edit_is_rejected(self):
        raw=b"print(1)\n"
        self.assertEqual(historical_code_match(raw,digest(raw))["match_kind"],"byte_exact")
        windows=b"print(1)\r\n"
        result=historical_code_match(windows,digest(raw))
        self.assertEqual(result["match_kind"],"crlf_to_lf_exact_digest")
        self.assertNotEqual(result["stored_sha256"],result["current_sha256"])
        with self.assertRaises(ValueError):historical_code_match(b"print(2)\r\n",digest(raw))

    def test_holm_hand_calculation_monotonicity_and_permutation(self):
        p=np.array([.01,.04,.03,.9])
        np.testing.assert_allclose(holm(p),[.04,.09,.09,.9])
        np.testing.assert_allclose(holm(p[[2,0,3,1]]),np.array([.04,.09,.09,.9])[[2,0,3,1]])
        np.testing.assert_array_equal(holm([0.,1.,1.]),[0.,1.,1.])
        for bad in ([],[np.nan],[np.inf],[-.1],[1.1],[True],[".1"],[[.1]]):
            with self.assertRaises(ValueError):holm(bad)

    def test_wilcoxon_unique_ranks_hand_normal_tail(self):
        result=test_difference(np.arange(1,26)*.001)
        mean=25*26/4
        variance=25*26*51/24
        self.assertEqual(result["statistic"],0.)
        self.assertAlmostEqual(result["p_raw"],math.erfc(mean/math.sqrt(2*variance)),places=13)
        self.assertEqual(result["n_positive"],25)
        reverse=test_difference(-np.arange(1,26)*.001)
        self.assertEqual(result["p_raw"],reverse["p_raw"])
        self.assertAlmostEqual(result["mean_difference"],-reverse["mean_difference"])

    def test_pratt_zero_and_tied_rank_hand_normal_tail(self):
        # 25 tied positive differences -> equal rank13, z=sqrt(25)=5.
        all_tied=test_difference(np.full(25,.01))
        self.assertAlmostEqual(all_tied["p_raw"],math.erfc(5/math.sqrt(2)),places=13)
        # Pratt: 20 zero ranks dropped; 5 nonzero tied at rank23 -> z=sqrt(5).
        zeros=test_difference(np.r_[np.zeros(20),np.full(5,.01)])
        self.assertEqual(zeros["n_nonzero"],5)
        self.assertEqual(zeros["n_zero"],20)
        self.assertTrue(zeros["normal_approximation_few_nonzero"])
        self.assertAlmostEqual(zeros["p_raw"],math.erfc(math.sqrt(5/2)),places=13)

    def test_degenerate_and_roundoff_do_not_call_scipy_or_prove_equivalence(self):
        with patch("analysis.phan_tich_ghep_cap.wilcoxon",side_effect=AssertionError("Must not run on all zero differences")):
            for d in (np.zeros(25),np.full(25,1e-14)):
                result=test_difference(d)
                self.assertIsNone(result["statistic"])
                self.assertFalse(result["test_performed"])
                self.assertEqual(result["p_raw"],1.)
                self.assertEqual(result["n_zero"],25)
        for bad in (np.zeros(24),np.zeros((25,1)),[np.nan]*25,[np.inf]*25,["0"]*25):
            with self.assertRaises(ValueError):test_difference(bad)

    def test_pairing_by_fold_id_and_ddof1_not_row_order(self):
        table,ids,folds=fixture()
        summary,tests,pairs=paired_analysis(table,ids,folds)
        shuffled=table.sample(frac=1,random_state=17).reset_index(drop=True)
        s2,t2,p2=paired_analysis(shuffled,ids,folds)
        # Aggregate mean/std can differ by tiny floating roundoff under row shuffling.
        pd.testing.assert_frame_equal(summary,s2,check_exact=False,atol=1e-14,rtol=1e-14)
        pd.testing.assert_frame_equal(tests,t2)
        pd.testing.assert_frame_equal(pairs,p2)
        self.assertTrue((tests.family_size==4).all())
        ref=summary[summary.config_id==REFERENCE].iloc[0]
        self.assertAlmostEqual(ref.pr_auc_trapezoid_std,np.std(table[table.config_id==REFERENCE].pr_auc_trapezoid,ddof=1))
        self.assertTrue(np.allclose(tests.mean_difference,[.01,.01,.02,.02]))
        self.assertTrue(np.allclose(tests.p_holm,holm(tests.p_raw)))

    def test_missing_duplicate_bad_cohort_seed_metric_or_test_used_rejected(self):
        table,ids,folds=fixture()
        broken=[table.iloc[1:].copy(),pd.concat([table,table.iloc[[0]]],ignore_index=True)]
        for key,value in (("seed",1),("n_evaluation",81),("evaluation_positive",5),("pr_auc_trapezoid",np.nan),("n_test_used",1),("threshold",.4)):
            bad=table.copy();bad.loc[25,key]=value;broken.append(bad)
        mixed=table.copy();mixed["evaluation_cohort"]="all";mixed.loc[25,"evaluation_cohort"]="observed";broken.append(mixed)
        for bad in broken:
            with self.assertRaises(ValueError):paired_analysis(bad,ids,folds)

    def test_saved_cv_audit_rejects_tampered_first_prediction_without_training(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            (folder/"folds").mkdir()
            for name in ("identity.json","run.json"):
                shutil.copyfile(SOURCE/name,folder/name)
            for name in ("r01_f01.json","r01_f01.csv"):
                shutil.copyfile(SOURCE/"folds"/name,folder/"folds"/name)
            (folder/"folds/r01_f01.csv").write_bytes((folder/"folds/r01_f01.csv").read_bytes()+b"\n")
            with patch.object(LogisticNumpy,"fit",side_effect=AssertionError("No model fitting")):
                with self.assertRaisesRegex(ValueError,"prediction hash mismatch"):
                    audited_table(folder,progress=None)


if __name__=="__main__":
    unittest.main()
