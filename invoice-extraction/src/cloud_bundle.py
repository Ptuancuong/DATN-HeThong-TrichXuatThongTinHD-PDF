"""Đóng gói code + dữ liệu cần cho M2 để chạy trên Kaggle/Colab (GPU T4), rồi nhập kết quả về máy.

GV đã cho phép đưa dữ liệu lên cloud (26/11). Gói chỉ có những gì runner cần: code `src/`, text layer, manifest,
nhãn, chia tập và dự đoán đã có (để `--resume` bỏ qua HĐ đã chạy, `_runtime.csv` cộng dồn).
Không có PDF gốc.

Chạy:
  python -m src.cloud_bundle pack                 → data/cloud/invoice_bundle.zip (tải lên Kaggle dataset, để Private)
  python -m src.cloud_bundle unpack <results.zip> → gộp data/predictions/<method>/ và reports/eval_* từ cloud về máy
Gộp: file dự đoán chép thêm/ghi đè; `_runtime.csv` hợp theo doc_id (giữ lượt chạy mới hơn); `_run.json` hợp các lượt.
"""
from __future__ import annotations

import argparse
import io
import json
import zipfile
from pathlib import Path, PurePosixPath

import pandas as pd

from src import config

BUNDLE = config.DATA_DIR / "cloud" / "invoice_bundle.zip"
PACK_GLOBS = [
    "src/**/*.py",
    "requirements.txt",
    "data/processed/manifest.csv",
    "data/processed/text/*.txt",
    "data/labels/xml/*.json",
    "data/labels/manual/*.json",
    "data/labels/claude/*.json",
    "data/splits/*.csv",
    "data/predictions/**/*",
]
# chỉ nhận về hai nơi này; mọi đường dẫn khác trong file kết quả bị bỏ qua
UNPACK_PREFIXES = ("data/predictions/", "reports/")


def pack_files(root: Path = config.PROJECT_DIR) -> list[Path]:
    files = {p for g in PACK_GLOBS for p in root.glob(g) if p.is_file() and "__pycache__" not in p.parts}
    return sorted(files)


def pack(out: Path = BUNDLE) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    files = pack_files()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, p.relative_to(config.PROJECT_DIR).as_posix())
    print(f"{len(files)} file → {out} ({out.stat().st_size / 1e6:.1f} MB)")
    return out


def _safe_member(name: str) -> str | None:
    """Đường dẫn tương đối hợp lệ trong vùng cho phép (chống '../', đường dẫn tuyệt đối). Bỏ tiền tố thư mục gốc
    nếu file kết quả được nén kèm 'invoice-extraction/'."""
    name = name.replace("\\", "/")
    p = PurePosixPath(name)
    if name.endswith("/") or p.is_absolute() or ".." in p.parts:  # thư mục / đường dẫn thoát ra ngoài
        return None
    s = p.as_posix()
    if s.startswith("invoice-extraction/"):
        s = s[len("invoice-extraction/"):]
    return s if s.startswith(UNPACK_PREFIXES) else None


def merge_runtime(local: pd.DataFrame, remote: pd.DataFrame) -> pd.DataFrame:
    """Hợp theo doc_id; trùng thì giữ dòng có `run_started` mới hơn (thiếu → coi là cũ nhất; bằng nhau → giữ bản máy)."""
    both = pd.concat([local.assign(_src=0), remote.assign(_src=1)], ignore_index=True)
    if "run_started" not in both:
        both["run_started"] = None
    both["_key"] = both.run_started.fillna("")
    both = both.sort_values(["_key", "_src"], ascending=[True, False], kind="stable")
    return both.drop_duplicates("doc_id", keep="last").drop(columns=["_src", "_key"]).sort_index()


def merge_runs(local: list[dict], remote: list[dict]) -> list[dict]:
    seen, out = set(), []
    for r in local + remote:
        if r.get("started") not in seen:
            seen.add(r.get("started"))
            out.append(r)
    return sorted(out, key=lambda r: r.get("started") or "")


def _as_runs(raw: bytes | str | None) -> list[dict]:
    if not raw:
        return []
    d = json.loads(raw)
    return d if isinstance(d, list) else [d]


def unpack(results: Path, root: Path = config.PROJECT_DIR) -> dict[str, int]:
    counts = {"predictions": 0, "reports": 0, "skipped": 0}
    with zipfile.ZipFile(results) as z:
        for info in z.infolist():
            rel = _safe_member(info.filename)
            if rel is None:
                counts["skipped"] += not info.is_dir()
                continue
            dst = root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            data = z.read(info)
            if dst.name == "_runtime.csv" and dst.exists():
                merged = merge_runtime(pd.read_csv(dst), pd.read_csv(io.BytesIO(data)))
                merged.to_csv(dst, index=False, encoding="utf-8-sig")
            elif dst.name == "_run.json" and dst.exists():
                runs = merge_runs(_as_runs(dst.read_text(encoding="utf-8")), _as_runs(data))
                dst.write_text(json.dumps(runs, ensure_ascii=False, indent=2), encoding="utf-8")
            else:
                dst.write_bytes(data)
            counts["predictions" if rel.startswith("data/") else "reports"] += 1
    print(f"Nhập {counts['predictions']} file dự đoán, {counts['reports']} báo cáo; bỏ qua {counts['skipped']} file ngoài vùng.")
    return counts


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pack")
    u = sub.add_parser("unpack")
    u.add_argument("results", type=Path)
    args = ap.parse_args()
    if args.cmd == "pack":
        pack()
    else:
        unpack(args.results)


if __name__ == "__main__":
    main()
