"""DA01-027: real saved inference, bounded coordinates, provenance and recovery."""

import asyncio
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from html.parser import HTMLParser
from unittest.mock import patch

import httpx
import numpy as np
from threadpoolctl import threadpool_limits

from app.main import tao_ung_dung, STATIC
from models.ung_dung import prepare, load, predict, IDS
from models.logistic import LogisticNumpy
from models.giam_chieu import PCANumpy, LDANumpy
from models.calibration import PAVACalibrator
from data.tien_xu_ly import BoTienXuLy
from experiments.kiem_tra_tich_hop import tao_fixture
from analysis.tong_hop_ung_dung import OUTPUT, ROOT

PROFILE = dict(gender="Other", age=49, hypertension=0, heart_disease=0,
               ever_married="Yes", work_type="Private", Residence_type="Urban",
               avg_glucose_level=112.31, bmi=None, smoking_status="Unknown")


class CompleteScreensTest(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        cls.csv, cls.split, _, _, _ = tao_fixture(cls.root)
        cls.folder = cls.root/"models"
        with threadpool_limits(limits=1):
            prepare(cls.csv, cls.split, cls.folder, cls.root/"model_demo.json")

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.app = tao_ung_dung(self.csv, self.split, thu_muc_so_mo_hinh=self.folder)
        self.addCleanup(self.app.state.huan_luyen_jobs.close)

    def client(self, app=None):
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app or self.app), base_url="http://test")

    def real_app(self):
        app = tao_ung_dung()
        self.addCleanup(app.state.huan_luyen_jobs.close)
        return app

    async def test_six_screens_navigation_and_local_assets_without_cdn(self):
        routes={"/","/du-doan","/huan-luyen","/giam-chieu","/so-sanh","/nguong-canh-bao"}
        class Page(HTMLParser):
            def __init__(self):
                super().__init__();self.ids=[];self.assets=[];self.current=[];self.links=[]
            def handle_starttag(self,tag,attrs):
                a=dict(attrs)
                if "id" in a:self.ids.append(a["id"])
                if tag=="script" and a.get("src"):self.assets.append(a["src"])
                if tag=="link" and a.get("rel")=="stylesheet":self.assets.append(a["href"])
                if tag=="a" and a.get("href") in routes:self.links.append(a["href"])
                if tag=="a" and a.get("aria-current")=="page":self.current.append(a["href"])
        async with self.client() as client:
            for route in routes:
                response=await client.get(route)
                self.assertEqual(response.status_code,200)
                page=Page();page.feed(response.text)
                self.assertEqual(page.current,[route])
                self.assertEqual(set(page.links),routes)
                self.assertEqual(len(page.ids),len(set(page.ids)))
                for asset in page.assets:
                    self.assertTrue(asset.startswith("/static/"))
                    self.assertEqual((await client.get(asset)).status_code,200,asset)

    async def test_five_saved_models_both_probabilities_same_input_no_fit_or_load_in_request(self):
        before = (self.folder/"bundle.joblib").read_bytes()
        collection, _ = self.app.state.bo_mo_hinh
        with ExitStack() as stack:
            for cls in (BoTienXuLy, LogisticNumpy, PCANumpy, LDANumpy, PAVACalibrator):
                stack.enter_context(patch.object(cls,"fit",side_effect=AssertionError("HTTP must not fit")))
            stack.enter_context(patch("joblib.load",side_effect=AssertionError("HTTP must not load")))
            async with self.client() as client:
                info = (await client.get("/api/doi-chieu-mo-hinh")).json()
                self.assertTrue(info["ready"])
                self.assertEqual(len(info["models"]), 5)
                for bmi in (None, 25.):
                    profile = {**PROFILE,"bmi":bmi}
                    response = await client.post("/api/doi-chieu-mo-hinh",json={"profile":profile,"model_ids":list(IDS)})
                    self.assertEqual(response.status_code,200,response.text)
                    rows = response.json()["rows"]
                    self.assertEqual([r["model_id"] for r in rows],list(IDS))
                    from app.dau_vao import HoSoDuDoan
                    direct = predict(collection,HoSoDuDoan(**profile).thanh_bang(),IDS)
                    for row in rows:
                        self.assertEqual(row["probability_class_1"],float(direct[row["model_id"]][0]))
                        self.assertAlmostEqual(row["probability_class_0"]+row["probability_class_1"],1.)
                        self.assertGreaterEqual(row["elapsed_ms"],0.)
                    self.assertEqual(rows[0]["probability_class_1"],0.)
                    self.assertLess(abs(rows[1]["probability_class_1"]-rows[2]["probability_class_1"]),1e-3)
                source=await client.get("/api/doi-chieu-mo-hinh/nguon")
                self.assertEqual(source.json()["n_test_used"],0)
        self.assertEqual(before,(self.folder/"bundle.joblib").read_bytes())

    async def test_invalid_selection_profile_missing_and_broken_output(self):
        async with self.client() as client:
            for ids in ([],["unknown"],[IDS[0],IDS[0]]):
                self.assertEqual((await client.post("/api/doi-chieu-mo-hinh",json={"profile":PROFILE,"model_ids":ids})).status_code,422)
            for profile in ({**PROFILE,"stroke":1},{**PROFILE,"age":-1},{**PROFILE,"bmi":True}):
                self.assertEqual((await client.post("/api/doi-chieu-mo-hinh",json={"profile":profile,"model_ids":[IDS[1]]})).status_code,422)
            model=self.app.state.bo_mo_hinh[0]["models"][IDS[1]]["model"]
            with patch.object(model,"predict_proba",return_value=np.array([[np.nan,np.nan]])):
                response=await client.post("/api/doi-chieu-mo-hinh",json={"profile":PROFILE,"model_ids":[IDS[1]]})
                self.assertEqual(response.status_code,503)
                self.assertNotIn("rows",response.json())
            self.app.state.bo_mo_hinh=None
            self.assertFalse((await client.get("/api/doi-chieu-mo-hinh")).json()["ready"])
            self.assertEqual((await client.post("/api/doi-chieu-mo-hinh",json={"profile":PROFILE,"model_ids":[IDS[1]]})).status_code,503)

    async def test_source_roles_and_hash_checked_before_deserialization(self):
        bad=self.root/"bad-models"
        if bad.exists():
            raise AssertionError("Test directory already exists.")
        shutil.copytree(self.folder,bad)
        manifest=bad/"manifest.json"
        meta=json.loads(manifest.read_bytes())
        heldout=json.loads(self.split.read_bytes())["test_indices"][0]
        meta["train_indices"][0]=heldout
        manifest.write_text(json.dumps(meta),encoding="utf-8")
        with patch("models.ung_dung.joblib.load",side_effect=AssertionError("Do not deserialize")):
            with self.assertRaises(ValueError):
                load(bad,self.csv,self.split)
        meta=json.loads((self.folder/"manifest.json").read_bytes())
        manifest.write_text(json.dumps(meta),encoding="utf-8")
        (bad/"bundle.joblib").write_bytes(b"bad data")
        with patch("models.ung_dung.joblib.load",side_effect=AssertionError("Do not deserialize")):
            with self.assertRaises(ValueError):
                load(bad,self.csv,self.split)

    async def test_research_cost_filter_matches_saved_rows_no_fit_and_artifact_whitelist(self):
        report=json.loads((OUTPUT/"report.json").read_bytes())
        with patch.object(LogisticNumpy,"fit",side_effect=AssertionError("No fit")):
            async with self.client(self.real_app()) as client:
                for ratio in (5,20,100):
                    response=await client.get(f"/api/nghien-cuu?ratio={ratio}")
                    self.assertEqual(response.status_code,200,response.text)
                    p=response.json()
                    self.assertEqual(p["costs"],[r for r in report["costs"] if r["cost_ratio_fn_fp"]==ratio])
                    self.assertEqual(len(p["costs"]),44)
                    self.assertEqual(p["n_folds"],25)
                    self.assertEqual(p["n_test_used"],0)
                    self.assertEqual(len(p["cv_curves"]),20)
                    self.assertNotIn("predictions",p)
                self.assertEqual((await client.get("/api/nghien-cuu?ratio=101")).status_code,422)
                for name in ("bundle.joblib","r01_f01.csv","secret.txt"):
                    self.assertEqual((await client.get("/api/nghien-cuu/tep/"+name)).status_code,404)
                image=await client.get("/api/nghien-cuu/tep/reliability.png")
                self.assertEqual(image.status_code,200)
                self.assertEqual(image.content,(OUTPUT/"reliability.png").read_bytes())

    async def test_research_missing_changed_report_or_source_then_recovery(self):
        folder=self.root/"research-copy"
        shutil.copytree(OUTPUT,folder)
        app=self.real_app()
        app.state.nguon_nghien_cuu=(folder,*app.state.nguon_nghien_cuu[1:])
        original=(folder/"report.json").read_bytes()
        (folder/"report.json").write_bytes(original+b" ")
        async with self.client(app) as client:
            self.assertEqual((await client.get("/api/nghien-cuu")).status_code,503)
            (folder/"report.json").write_bytes(original)
            self.assertEqual((await client.get("/api/nghien-cuu")).status_code,200)
            fake=self.root/"changed.csv"
            fake.write_bytes(b"changed source")
            with patch.dict("app.api.nghien_cuu.SOURCES",{"costs":fake}):
                self.assertEqual((await client.get("/api/nghien-cuu")).status_code,503)
            (folder/"reliability.png").write_bytes(b"broken image")
            self.assertEqual((await client.get("/api/nghien-cuu/tep/reliability.png")).status_code,503)
        async with self.client() as client:
            self.assertEqual((await client.get("/api/nghien-cuu")).status_code,503)

    async def test_pca_coordinates_bounded_exact_saved_rows_and_no_test(self):
        app=tao_ung_dung()
        self.addCleanup(app.state.huan_luyen_jobs.close)
        heldout=set(json.loads((ROOT/"data/splits/holdout_80_20.json").read_bytes())["test_indices"])
        async with self.client(app) as client:
            for subset,n in (("train",3270),("validation",818)):
                response=await client.get("/api/giam-chieu/diem?subset="+subset)
                self.assertEqual(response.status_code,200,response.text)
                p=response.json()
                self.assertEqual(p["n_shown"],n)
                self.assertLess(len(p["points"]),5000)
                self.assertFalse({r["csv_row_position"] for r in p["points"]}&heldout)
                self.assertTrue(all(np.isfinite([r["PC1"],r["PC2"]]).all() for r in p["points"]))

    async def test_training_class_metrics_and_bounded_real_log(self):
        manager=self.app.state.huan_luyen_jobs
        async with self.client() as client:
            response=await client.post("/api/huan-luyen",json={})
            self.assertEqual(response.status_code,202)
            final=await asyncio.to_thread(manager.wait,response.json()["job_id"],10.)
        self.assertEqual(final["status"],"completed",final["message"])
        self.assertLessEqual(len(final["history"]),100)
        self.assertTrue(final["history"])
        c=final["result"]["validation_confusion_at_0_5"]
        rows=final["result"]["class_metrics"]
        self.assertEqual(rows[0]["support"],c["tn"]+c["fp"])
        self.assertEqual(rows[1]["support"],c["tp"]+c["fn"])
        self.assertAlmostEqual(rows[1]["f1"],2*c["tp"]/(2*c["tp"]+c["fp"]+c["fn"]))
        self.assertEqual(final["result"]["n_test_used"],0)


if __name__ == "__main__":
    unittest.main()
