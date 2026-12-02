"""Prepare local app models and compact reports before starting Uvicorn."""

from threadpoolctl import threadpool_limits
from models.ung_dung import prepare
from models.luu_mo_hinh import GOI_DEMO, luu_goi, nap_goi
from models.huan_luyen_thu import huan_luyen_thu
from analysis.tong_hop_ung_dung import build


def main():
    with threadpool_limits(limits=1):
        # Existing experimental outputs are read, never silently rerun full CV.
        try:
            nap_goi(GOI_DEMO)
        except (OSError, ValueError, KeyError, TypeError, ImportError, EOFError):
            bo, model, report = huan_luyen_thu()
            luu_goi(bo, model, report)
        from app.du_lieu_nguong import doc_nguong
        from data.nap import DUONG_DAN_CSV
        from data.chia_du_lieu import FILE_CHIA
        from analysis.nguong import KET_QUA, tao_hien_vat
        try:
            doc_nguong(KET_QUA, DUONG_DAN_CSV, FILE_CHIA)
        except (OSError, ValueError, KeyError, TypeError):
            tao_hien_vat()
        prepare()
        build()
        from analysis.kiem_tra_ui import check
        check()
    print("App prepared offline. Start: python -m uvicorn app.main:app --reload")


if __name__ == "__main__":
    main()
