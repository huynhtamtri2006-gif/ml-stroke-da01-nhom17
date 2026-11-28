"""Tạo chỉ số holdout 80/20; chưa tạo CV, fit tiền xử lý hoặc huấn luyện."""

import hashlib
import json
from pathlib import Path

import numpy as np
import sklearn
from sklearn.model_selection import train_test_split

from data.nap import DUONG_DAN_CSV, nap_du_lieu


SEED = 20262027
TY_LE_TEST = 0.20
FILE_CHIA = Path(__file__).resolve().parent / "splits" / "holdout_80_20.json"


def chia_chi_so(y, seed=SEED):
    """Trả chỉ số VỊ TRÍ dòng (từ 0), không phải giá trị cột id.

    Chỉ dùng nhãn để phân tầng. Cả hai tập giữ thứ tự ngẫu nhiên đã tạo.
    """
    if y.isna().any() or set(y.unique()) != {0, 1}:
        raise ValueError("Cần đủ hai lớp 0/1 và không có nhãn thiếu.")
    vi_tri = np.arange(len(y))
    phat_trien, test = train_test_split(
        vi_tri, test_size=TY_LE_TEST, random_state=seed, stratify=y,
    )
    tap_pt, tap_test = set(phat_trien), set(test)
    if tap_pt & tap_test or tap_pt | tap_test != set(vi_tri):
        raise ValueError("Phép chia bị chồng lấn hoặc thiếu hồ sơ.")
    return phat_trien, test


def tao_manifest(duong_dan=DUONG_DAN_CSV, seed=SEED):
    """Gắn chỉ số chia với đúng nội dung CSV, bao gồm thứ tự dòng."""
    duong_dan = Path(duong_dan)
    noi_dung = duong_dan.read_bytes()
    _, y = nap_du_lieu(duong_dan)
    if duong_dan.read_bytes() != noi_dung:
        raise ValueError("CSV thay đổi trong lúc đọc; không tạo bản chia.")
    phat_trien, test = chia_chi_so(y, seed)
    return {
        "schema_version": 1,
        "source_filename": duong_dan.name,
        "source_sha256": hashlib.sha256(noi_dung).hexdigest(),
        "n_rows": len(y),
        "seed": seed,
        "test_size": TY_LE_TEST,
        "stratify": "stroke",
        "index_kind": "zero_based_csv_row_position_excluding_header",
        "sklearn_version": sklearn.__version__,
        "numpy_version": np.__version__,
        "development_indices": phat_trien.tolist(),
        "test_indices": test.tolist(),
    }


def luu_manifest(manifest, duong_dan=FILE_CHIA):
    """Không ghi đè bản chia khác; chạy lại cùng bản chia không đổi file."""
    duong_dan = Path(duong_dan)
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    if duong_dan.exists():
        cu = json.loads(duong_dan.read_text(encoding="utf-8"))
        if cu != manifest:
            raise ValueError(
                "Bản chia đã tồn tại nhưng khác dữ liệu/cấu hình/phiên bản. "
                "Không ghi đè; cần kiểm tra trước khi thay đổi."
            )
        return False
    with duong_dan.open("x", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return True


if __name__ == "__main__":
    manifest = tao_manifest()
    moi = luu_manifest(manifest)
    print("Seed:", manifest["seed"])
    print("Phát triển:", len(manifest["development_indices"]), "hồ sơ")
    print("Test cuối:", len(manifest["test_indices"]), "hồ sơ")
    print("Kiểm tra: không chồng lấn, không mất hồ sơ.")
    print("SHA-256:", manifest["source_sha256"])
    print("Đã tạo bản chia." if moi else "Bản chia đã có và khớp; giữ nguyên.")
    print("File:", FILE_CHIA)
