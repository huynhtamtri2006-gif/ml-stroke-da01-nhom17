"""DA01-025 local: toàn chuỗi lưu/nạp/API, dữ liệu tách vai trò và cancel/error."""

import asyncio
from contextlib import ExitStack
from copy import deepcopy
import json
from pathlib import Path
import tempfile
from threading import Event
import unittest
from unittest.mock import patch

import httpx
import joblib
import numpy as np

from app.dau_vao import HoSoDuDoan
from app.main import tao_ung_dung
from data.tien_xu_ly import BoTienXuLy
from experiments.kiem_tra_tich_hop import tao_fixture, fit_fixture
from models.calibration import PAVACalibrator
from models.giam_chieu import PCANumpy, LDANumpy
from models.goi_tich_hop import luu_goi_tich_hop, nap_goi_tich_hop
from models.inference import du_doan_goi
from models.logistic import LogisticNumpy, DungHuanLuyen
from models.luu_mo_hinh import _hash, _json_bytes

PROFILE = dict(gender="Other",age=49.,hypertension=0,heart_disease=0,ever_married="Yes",work_type="Private",
               Residence_type="Urban",avg_glucose_level=112.31,bmi=None,smoking_status="Unknown")


class TichHopTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.csv,self.split,self.X,self.y,self.roles = tao_fixture(self.root)
        self.folder = self.root/"model"
        self.bundle = fit_fixture(self.X,self.y,self.roles)
        self.meta = luu_goi_tich_hop(self.bundle,self.roles,self.folder,self.csv,self.split)
        self.app = tao_ung_dung(self.csv,self.split,thu_muc_mo_hinh=self.folder)
        self.addCleanup(self.app.state.huan_luyen_jobs.close)

    async def request(self,path,app=None,**kwargs):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app or self.app),base_url="http://test") as client:
            return await client.request(kwargs.pop("method","GET"),path,**kwargs)

    async def test_ba_projection_save_load_api_khop_khong_fit_hoac_ghi_nguon(self):
        before = (self.csv.read_bytes(),self.split.read_bytes())
        for projection in ("none","pca","lda"):
            with self.subTest(projection=projection):
                bundle = fit_fixture(self.X,self.y,self.roles,projection)
                folder = self.root/projection
                meta = luu_goi_tich_hop(bundle,self.roles,folder,self.csv,self.split)
                expected = du_doan_goi(bundle,meta,self.X.iloc[self.roles["evaluation"]])
                profile_expected = du_doan_goi(bundle,meta,HoSoDuDoan(**PROFILE).thanh_bang())[0,1]
                with ExitStack() as stack:
                    for cls in (BoTienXuLy,LogisticNumpy,PCANumpy,LDANumpy,PAVACalibrator):
                        stack.enter_context(patch.object(cls,"fit",side_effect=AssertionError("Không được fit khi nạp/inference")))
                    loaded,loaded_meta = nap_goi_tich_hop(folder,self.csv,self.split)
                    np.testing.assert_array_equal(du_doan_goi(loaded,loaded_meta,self.X.iloc[self.roles["evaluation"]]),expected)
                    app = tao_ung_dung(self.csv,self.split,thu_muc_mo_hinh=folder)
                    self.addCleanup(app.state.huan_luyen_jobs.close)
                    snapshot = joblib.hash(app.state.goi_mo_hinh)
                    with patch("app.main.nap_goi",side_effect=AssertionError("Không nạp lại trong request")):
                        response = await self.request("/api/du-doan",app=app,method="POST",json=PROFILE)
                    self.assertEqual(response.status_code,200)
                    result = response.json()
                    self.assertEqual(result["probability_class_1"],profile_expected)
                    self.assertEqual(result["calibration"],"pava")
                    self.assertEqual(result["label"],int(profile_expected>=.5))
                    self.assertIn("tổng hợp",result["warnings"][0])
                    self.assertEqual(snapshot,joblib.hash(app.state.goi_mo_hinh))
        self.assertEqual(before,(self.csv.read_bytes(),self.split.read_bytes()))

    async def test_none_calibration_va_cac_truong_sai_khong_tra_score_gia(self):
        uncalibrated = fit_fixture(self.X,self.y,self.roles,calibrate=False)
        folder = self.root/"uncalibrated"
        luu_goi_tich_hop(uncalibrated,self.roles,folder,self.csv,self.split)
        app = tao_ung_dung(self.csv,self.split,thu_muc_mo_hinh=folder)
        self.addCleanup(app.state.huan_luyen_jobs.close)
        self.assertEqual((await self.request("/api/du-doan",app=app,method="POST",json=PROFILE)).json()["calibration"],"none")
        missing_bmi = {key:value for key,value in PROFILE.items() if key!="bmi"}
        for bad in (missing_bmi,{**PROFILE,"stroke":1},{**PROFILE,"age":-1},{**PROFILE,"hypertension":True},
                    {**PROFILE,"bmi":""},{**PROFILE,"gender":"outside"}):
            response = await self.request("/api/du-doan",method="POST",json=bad)
            self.assertEqual(response.status_code,422)
            self.assertNotIn("probability_class_1",response.json())

    async def test_pava_sai_output_503_va_phuc_hoi_khong_doi_goi(self):
        calibrator = self.app.state.goi_mo_hinh[0]["calibrator"]
        expected = (await self.request("/api/du-doan",method="POST",json=PROFILE)).json()["probability_class_1"]
        for value in (np.array([np.nan]),np.array([1.1]),np.array([[.5,.5]])):
            with patch.object(calibrator,"predict",return_value=value):
                response = await self.request("/api/du-doan",method="POST",json=PROFILE)
            self.assertEqual(response.status_code,503)
            self.assertNotIn("probability_class_1",response.json())
        self.assertEqual((await self.request("/api/du-doan",method="POST",json=PROFILE)).json()["probability_class_1"],expected)

    async def test_sai_hash_va_version_bi_chan_truoc_giai_tuan_tu_hoa(self):
        path = self.folder/"bundle.joblib"
        original = path.read_bytes()
        path.write_bytes(original+b"changed")
        with patch("models.goi_tich_hop.joblib.load") as loader:
            with self.assertRaises(ValueError):
                nap_goi_tich_hop(self.folder,self.csv,self.split)
            loader.assert_not_called()
        path.write_bytes(original)
        manifest_path = self.folder/"manifest.json"
        meta = deepcopy(self.meta)
        meta["versions"]["numpy"]="wrong"
        manifest_path.write_bytes(_json_bytes(meta))
        with patch("models.goi_tich_hop.joblib.load") as loader:
            with self.assertLogs("app.main",level="WARNING"):
                app = tao_ung_dung(self.csv,self.split,thu_muc_mo_hinh=self.folder)
            self.addCleanup(app.state.huan_luyen_jobs.close)
            loader.assert_not_called()
        self.assertFalse((await self.request("/api/mo-hinh",app=app)).json()["ready"])
        response = await self.request("/api/du-doan",app=app,method="POST",json=PROFILE)
        self.assertEqual(response.status_code,503)
        self.assertNotIn("probability_class_1",response.json())

    async def test_chan_model_calibration_overlap_va_test_lot_du_da_cap_nhat_hash(self):
        for mode in ("overlap","test"):
            roles = deepcopy(self.roles)
            roles["calibration"][0] = (roles["model_fit"][0] if mode=="overlap"
                                        else json.loads(self.split.read_bytes())["test_indices"][0])
            raw = _json_bytes(roles)
            (self.folder/"roles.json").write_bytes(raw)
            meta = deepcopy(self.meta)
            meta["roles_sha256"]=_hash(raw)
            (self.folder/"manifest.json").write_bytes(_json_bytes(meta))
            with patch("models.goi_tich_hop.joblib.load") as loader:
                with self.assertRaisesRegex(ValueError,"chồng lấn|test cuối"):
                    nap_goi_tich_hop(self.folder,self.csv,self.split)
                loader.assert_not_called()

    async def test_dung_worker_khong_doi_pava_goi_va_api_van_du_doan(self):
        manager = self.app.state.huan_luyen_jobs
        entered,release = Event(),Event()
        def runner(*args,**kwargs):
            entered.set()
            while not release.wait(.01):
                if kwargs["should_stop"]():
                    raise DungHuanLuyen("Test cancel tích hợp")
            raise AssertionError("Worker phải được dừng trước khi fit")
        manager.runner=runner
        snapshot=joblib.hash(self.app.state.goi_mo_hinh)
        file_before=(self.folder/"bundle.joblib").read_bytes()
        try:
            response=await self.request("/api/huan-luyen",method="POST",json={})
            self.assertEqual(response.status_code,202)
            job=response.json()["job_id"]
            self.assertTrue(await asyncio.to_thread(entered.wait,2.))
            prediction=await asyncio.wait_for(self.request("/api/du-doan",method="POST",json=PROFILE),2.)
            self.assertEqual(prediction.status_code,200)
            self.assertEqual((await self.request("/api/huan-luyen",method="POST",json={})).status_code,409)
            self.assertEqual((await self.request(f"/api/huan-luyen/{job}/dung",method="POST")).status_code,200)
            final=await asyncio.to_thread(manager.wait,job,3.)
            self.assertEqual(final["status"],"cancelled")
            self.assertIsNone(final["result"])
        finally:
            manager.close()
            release.set()
        self.assertEqual(joblib.hash(self.app.state.goi_mo_hinh),snapshot)
        self.assertEqual((self.folder/"bundle.joblib").read_bytes(),file_before)

    async def test_worker_loi_timeout_khong_thay_goi_du_doan(self):
        manager=self.app.state.huan_luyen_jobs
        snapshot=joblib.hash(self.app.state.goi_mo_hinh)
        for exc,status in ((TimeoutError("time budget"),"timed_out"),(ValueError("bad artifact"),"failed")):
            def runner(*args,**kwargs):
                raise exc
            manager.runner=runner
            with ExitStack() as stack:
                if status=="failed":
                    stack.enter_context(self.assertLogs("app.tac_vu_huan_luyen",level="ERROR"))
                response=await self.request("/api/huan-luyen",method="POST",json={})
                final=await asyncio.to_thread(manager.wait,response.json()["job_id"],3.)
            self.assertEqual(final["status"],status)
            self.assertIsNone(final["result"])
            self.assertEqual((await self.request("/api/du-doan",method="POST",json=PROFILE)).status_code,200)
            self.assertEqual(joblib.hash(self.app.state.goi_mo_hinh),snapshot)

    async def test_fit_dung_roles_va_evaluation_khong_thay_model_calibrator(self):
        observed=[]
        original_bo,original_pava=BoTienXuLy.fit,PAVACalibrator.fit
        def bo_spy(bo,X):
            observed.append(("model_fit",X.index.tolist()))
            return original_bo(bo,X)
        def pava_spy(calibrator,p,y,*args,**kwargs):
            observed.append(("calibration_labels",np.asarray(y).copy()))
            return original_pava(calibrator,p,y,*args,**kwargs)
        with patch.object(BoTienXuLy,"fit",bo_spy),patch.object(PAVACalibrator,"fit",pava_spy):
            first=fit_fixture(self.X,self.y,self.roles)
        self.assertEqual(observed[0],("model_fit",self.roles["model_fit"]))
        np.testing.assert_array_equal(observed[1][1],self.y.iloc[self.roles["calibration"]])
        X,y=self.X.copy(),self.y.copy()
        unrelated=self.roles["evaluation"]+self.roles["threshold_validation"]+json.loads(self.split.read_bytes())["test_indices"]
        X.loc[unrelated,["age","avg_glucose_level","bmi"]]=999.
        y.loc[unrelated]=1-y.loc[unrelated]
        second=fit_fixture(X,y,self.roles)
        self.assertEqual(joblib.hash(first),joblib.hash(second))


class TienXuLyGocTest(unittest.TestCase):
    def test_man_nguong_goi_transform_lop_goc_khong_tu_copy_one_hot_scaling(self):
        from app.du_lieu_nguong import KET_QUA,doc_nguong,chieu_diem
        from data.nap import DUONG_DAN_CSV
        from data.chia_du_lieu import FILE_CHIA
        calls=[]
        transform=BoTienXuLy.transform
        def spy(bo,X):
            calls.append(len(X))
            return transform(bo,X)
        with patch.object(BoTienXuLy,"transform",spy),patch.object(BoTienXuLy,"fit",side_effect=AssertionError("Không fit khi đọc/chiếu")):
            meta,p,points=doc_nguong(KET_QUA,DUONG_DAN_CSV,FILE_CHIA)
            chieu_diem(p,HoSoDuDoan(**PROFILE).thanh_bang())
        self.assertIn(818,calls)
        self.assertIn(1,calls)
        self.assertEqual(len(points),818)
        self.assertEqual(meta["metrics_at_0_5"]["tp"],31)


if __name__=="__main__":
    unittest.main()
