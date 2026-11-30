"""Màn ngưỡng: nghiệm tay, cùng score/tọa độ, fit chỉ train và lưu inference đúng."""

from contextlib import ExitStack
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from analysis.nguong import tao_hien_vat
from app.du_lieu_nguong import doc_nguong, ket_qua_nguong, chieu_diem
from data.chia_du_lieu import FILE_CHIA
from data.nap import DUONG_DAN_CSV
from data.tien_xu_ly import BoTienXuLy
from models.giam_chieu import PCANumpy, LDANumpy
from models.logistic import LogisticNumpy


class NguongTest(unittest.TestCase):
    def test_nghiem_tay_tie_endpoints_va_auc_khong_doi(self):
        points = pd.DataFrame({"csv_row_position": [2,3,5,7], "y_true": [0,0,1,1], "score": [.1,.4,.35,.8],
                               "PC1": [0.,1.,2.,3.], "PC2": [0.,0.,1.,1.], "LD1": [-1.,0.,1.,2.]})
        meta = {"model_id": "test", "scope": "test", "n_train": 8, "n_validation": 4, "n_test_reserved": 2, "source_sha256": "test"}
        results = [ket_qua_nguong(meta, points, t) for t in (0., .35, .4, .5, 1.)]
        middle = results[2]["metrics"]
        self.assertEqual([middle[k] for k in ("tn","fp","fn","tp")], [1,1,1,1])
        self.assertEqual(middle["f1"], .5)
        self.assertEqual(results[1]["metrics"]["tp"], 2)  # score == threshold phải cảnh báo.
        self.assertEqual(results[0]["n_alerts"], 4)
        self.assertEqual(results[-1]["n_alerts"], 0)
        self.assertEqual(results[-1]["metrics"]["precision"], 0)
        self.assertEqual([r["n_alerts"] for r in results], sorted([r["n_alerts"] for r in results], reverse=True))
        for r in results:
            self.assertEqual(r["points"], results[0]["points"])
            self.assertEqual(r["metrics"]["pr_auc_trapezoid"], results[0]["metrics"]["pr_auc_trapezoid"])
            self.assertEqual(sum(r["metrics"][k] for k in ("tn","fp","fn","tp")), 4)
        for bad in (-.1, 1.1, True, float("nan")):
            with self.assertRaises(ValueError):
                ket_qua_nguong(meta, points, bad)

    def test_fit_chi_train_roundtrip_818_va_doc_lai_khong_fit(self):
        seen, sizes = [], []
        original = BoTienXuLy.fit
        def spy(bo, X):
            seen.append(X.index.tolist())
            return original(bo, X)
        def matrix_spy(cls):
            fit = cls.fit
            def wrapped(model, X, *args, **kw):
                sizes.append((cls.__name__, len(X)))
                return fit(model, X, *args, **kw)
            return wrapped
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            folder = Path(tmp)
            before = [p.read_bytes() for p in (DUONG_DAN_CSV, FILE_CHIA)]
            stack.enter_context(patch.object(BoTienXuLy, "fit", spy))
            for cls in (PCANumpy, LDANumpy, LogisticNumpy):
                stack.enter_context(patch.object(cls, "fit", matrix_spy(cls)))
            report = tao_hien_vat(output=folder)
            self.assertEqual(seen, [report["train_indices"]])
            self.assertEqual(sorted(sizes), sorted([(c.__name__,3270) for c in (PCANumpy, LDANumpy, LogisticNumpy)]))
            self.assertFalse(set(seen[0]) & set(report["validation_indices"]))
            self.assertEqual(report["max_abs_roundtrip_error"], 0.)
            for cls in (BoTienXuLy, PCANumpy, LDANumpy, LogisticNumpy):
                stack.enter_context(patch.object(cls, "fit", side_effect=AssertionError("Không được fit khi đọc")))
            meta, pipeline, points = doc_nguong(folder, DUONG_DAN_CSV, FILE_CHIA)
            self.assertEqual(len(points), 818)
            at_half = ket_qua_nguong(meta, points, .5)
            self.assertEqual([at_half["metrics"][k] for k in ("tn","fp","fn","tp")], [573,205,9,31])
            self.assertEqual(before, [p.read_bytes() for p in (DUONG_DAN_CSV, FILE_CHIA)])

    def test_doi_features_validation_test_khong_doi_pipeline_train(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            original = tao_hien_vat(output=folder/"original")
            raw = pd.read_csv(DUONG_DAN_CSV)
            test = json.loads(FILE_CHIA.read_text(encoding="utf-8"))["test_indices"]
            raw.loc[original["validation_indices"]+test, ["age","bmi"]] = 999.
            csv = folder/"changed.csv"
            raw.to_csv(csv, index=False)
            import hashlib
            split = json.loads(FILE_CHIA.read_text(encoding="utf-8"))
            split["source_sha256"] = hashlib.sha256(csv.read_bytes()).hexdigest()
            split_path = folder/"split.json"
            split_path.write_text(json.dumps(split), encoding="utf-8")
            tao_hien_vat(csv, split_path, folder/"changed")
            self.assertEqual((folder/"original/pipeline.json").read_bytes(), (folder/"changed/pipeline.json").read_bytes())
            self.assertNotEqual((folder/"original/validation.csv").read_bytes(), (folder/"changed/validation.csv").read_bytes())


if __name__ == "__main__":
    unittest.main()
