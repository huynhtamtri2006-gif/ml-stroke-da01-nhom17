"""Đóng băng 5 x 5 fold trong development; không fit hoặc đánh giá mô hình."""

import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import sklearn
from sklearn.model_selection import StratifiedKFold

from data.chia_du_lieu import FILE_CHIA
from data.nap import DUONG_DAN_CSV, nap_du_lieu
from data.thu_tien_xu_ly import kiem_tra_ban_chia
from experiments.cau_hinh import SEEDS_CV, SO_FOLD

ROOT = Path(__file__).resolve().parents[1]
FILE_CV = ROOT / "data" / "splits" / "cv_5x5.json"
FILE_TOM_TAT = ROOT / "results" / "validation" / "cv_5x5_summary.csv"
QUY_TAC_TRAIN = "development_indices_ordered_complement_of_evaluation_indices"


def _doc_nguon(duong_dan, file_chia):
    duong_dan, file_chia = Path(duong_dan), Path(file_chia)
    raw, split = duong_dan.read_bytes(), file_chia.read_bytes()
    _, y = nap_du_lieu(duong_dan)
    if duong_dan.read_bytes() != raw or file_chia.read_bytes() != split:
        raise ValueError("Nguồn thay đổi trong lúc đọc.")
    holdout = json.loads(split.decode("utf-8"))
    sha = hashlib.sha256(raw).hexdigest()
    kiem_tra_ban_chia(holdout, len(y), sha)
    return y.to_numpy(), holdout, sha, hashlib.sha256(split).hexdigest()


def kiem_tra_cv(manifest, holdout, y, source_sha256, holdout_sha256):
    """Kiểm tra và khôi phục train từ phần bù, giữ thứ tự development đã lưu.

    Mỗi bản ghi trả hai danh sách chỉ số vị trí dòng CSV toàn cục. Không lấy
    đặc trưng test cuối, không fit tiền xử lý, không tạo mô hình tại đây.
    """
    y = np.asarray(y)
    kiem_tra_ban_chia(holdout, len(y), source_sha256)
    dev = holdout["development_indices"]
    expected = {
        "schema_version": 1, "source_sha256": source_sha256,
        "holdout_manifest_sha256": holdout_sha256, "n_rows": len(y),
        "index_kind": holdout["index_kind"], "development_indices": dev,
        "n_splits": SO_FOLD, "seeds": list(SEEDS_CV),
        "train_indices_rule": QUY_TAC_TRAIN,
    }
    if any(manifest.get(k) != v for k, v in expected.items()):
        raise ValueError("Bản CV không khớp nguồn hoặc giao thức 5 x 5.")
    records = manifest.get("folds")
    if not isinstance(records, list) or len(records) != SO_FOLD * len(SEEDS_CV):
        raise ValueError("Cần đủ 25 fold.")
    dev_set = set(dev)
    labels = y[dev]
    if set(labels.tolist()) != {0, 1} or min(np.bincount(labels)) < SO_FOLD:
        raise ValueError("Development cần ít nhất năm mẫu mỗi lớp.")
    result = []
    for repeat, seed in enumerate(SEEDS_CV, 1):
        seen = []
        for fold in range(1, SO_FOLD + 1):
            record = records[(repeat - 1) * SO_FOLD + fold - 1]
            identity = {"fold_id": f"r{repeat:02d}_f{fold:02d}",
                        "repeat": repeat, "fold": fold, "seed": seed}
            if not isinstance(record, dict) or any(record.get(k) != v for k, v in identity.items()):
                raise ValueError("Sai thứ tự, mã hoặc seed của fold.")
            evaluation = record.get("evaluation_indices")
            if (not isinstance(evaluation, list)
                    or any(type(i) is not int for i in evaluation)
                    or len(set(evaluation)) != len(evaluation)
                    or not set(evaluation) <= dev_set):
                raise ValueError("Fold có chỉ số trùng, ngoài development hoặc test cuối.")
            if len(evaluation) not in {len(dev) // SO_FOLD, (len(dev) + SO_FOLD - 1) // SO_FOLD}:
                raise ValueError("Sai kích thước evaluation fold.")
            eval_set = set(evaluation)
            train = [i for i in dev if i not in eval_set]
            for label in (0, 1):
                n_class = int(np.sum(labels == label))
                n_eval = int(np.sum(y[evaluation] == label))
                if n_eval not in {n_class // SO_FOLD, (n_class + SO_FOLD - 1) // SO_FOLD}:
                    raise ValueError("Fold không phân tầng theo lớp.")
                if n_eval == 0 or not np.any(y[train] == label):
                    raise ValueError("Train/evaluation thiếu lớp.")
            seen.extend(evaluation)
            result.append({**identity, "train_indices": train,
                           "evaluation_indices": evaluation.copy()})
        if len(seen) != len(dev) or set(seen) != dev_set:
            raise ValueError("Mỗi lần lặp phải đánh giá mỗi mẫu development đúng một lần.")
    return result


def tao_manifest_cv(duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA):
    y, holdout, sha, split_sha = _doc_nguon(duong_dan, file_chia)
    dev = np.asarray(holdout["development_indices"])
    if min(np.bincount(y[dev], minlength=2)) < SO_FOLD:
        raise ValueError("Development cần ít nhất năm mẫu mỗi lớp.")
    folds = []
    for repeat, seed in enumerate(SEEDS_CV, 1):
        splitter = StratifiedKFold(n_splits=SO_FOLD, shuffle=True, random_state=seed)
        for fold, (_, evaluation) in enumerate(splitter.split(dev, y[dev]), 1):
            folds.append({"fold_id": f"r{repeat:02d}_f{fold:02d}",
                          "repeat": repeat, "fold": fold, "seed": seed,
                          "evaluation_indices": dev[evaluation].tolist()})
    manifest = {
        "schema_version": 1, "source_sha256": sha,
        "holdout_manifest_sha256": split_sha, "n_rows": len(y),
        "index_kind": holdout["index_kind"],
        "development_indices": dev.tolist(), "n_splits": SO_FOLD,
        "seeds": list(SEEDS_CV), "train_indices_rule": QUY_TAC_TRAIN,
        "versions": {"numpy": np.__version__, "sklearn": sklearn.__version__},
        "folds": folds,
    }
    kiem_tra_cv(manifest, holdout, y, sha, split_sha)
    return manifest


def luu_manifest_cv(manifest, duong_dan=FILE_CV):
    """Không ghi đè bản chia khác; giữ file y nguyên khi chạy lại cùng bản chia."""
    duong_dan = Path(duong_dan)
    if duong_dan.exists():
        if json.loads(duong_dan.read_text(encoding="utf-8")) != manifest:
            raise ValueError("CV đã tồn tại nhưng khác nguồn/cấu hình/phiên bản; không ghi đè.")
        return False
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    # Mỗi mảng chỉ số và mỗi fold một dòng để diff dễ đọc hơn 100.000 dòng train lặp lại.
    parts = [json.dumps(k) + ": " + json.dumps(v, ensure_ascii=False)
             for k, v in manifest.items() if k != "folds"]
    parts.append('"folds": [\n' + ',\n'.join(
        json.dumps(f, ensure_ascii=False) for f in manifest["folds"]) + '\n]')
    with duong_dan.open("x", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(parts) + "\n}\n")
    return True


def nap_cac_fold(duong_dan=DUONG_DAN_CSV, file_chia=FILE_CHIA, file_cv=FILE_CV):
    y, holdout, sha, split_sha = _doc_nguon(duong_dan, file_chia)
    manifest = json.loads(Path(file_cv).read_text(encoding="utf-8"))
    return kiem_tra_cv(manifest, holdout, y, sha, split_sha)


def tom_tat_fold(folds, y):
    y = np.asarray(y)
    rows = []
    for fold in folds:
        row = {k: fold[k] for k in ("fold_id", "repeat", "fold", "seed")}
        for subset, key in (("train", "train_indices"), ("evaluation", "evaluation_indices")):
            labels = y[fold[key]]
            row.update({f"n_{subset}": len(labels),
                        f"{subset}_negative": int(np.sum(labels == 0)),
                        f"{subset}_positive": int(np.sum(labels == 1))})
        rows.append({**row, "n_test_used": 0})
    return rows


if __name__ == "__main__":
    manifest = tao_manifest_cv()
    luu_manifest_cv(manifest)
    folds = nap_cac_fold()
    _, y = nap_du_lieu()
    rows = tom_tat_fold(folds, y)
    FILE_TOM_TAT.parent.mkdir(parents=True, exist_ok=True)
    with FILE_TOM_TAT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("BỘ CHIA CV; chưa fit tiền xử lý hoặc huấn luyện mô hình.")
    print("Development:", len(manifest["development_indices"]))
    print("Số fold:", len(folds), "= 5 fold x 5 lần lặp")
    print("Seeds:", manifest["seeds"])
    print("Train mỗi fold:", sorted({r["n_train"] for r in rows}))
    print("Evaluation mỗi fold:", sorted({r["n_evaluation"] for r in rows}))
    print("Số mẫu test cuối được dùng: 0")
    print("Chỉ số:", FILE_CV)
    print("Tóm tắt:", FILE_TOM_TAT)
