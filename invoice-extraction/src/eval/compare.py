"""So sánh các phương pháp trên dev / test_seen / test_unseen: độ chính xác, mức suy giảm với người bán mới, tốc độ.

Đọc dự đoán đã có trong `data/predictions/<method>/` (không chạy lại model), chấm bằng nhãn đã duyệt (XML + manual)
qua `src/eval/metrics.py`. HĐ few-shot của từng phương pháp (ghi trong `_run.json`) bị loại khỏi phần chấm.
Tốc độ lấy từ `_runtime.csv`, tách theo phần cứng của từng lượt chạy (`run_started` → `_run.json`), vì dev M2 chạy
trên laptop còn test có thể chạy trên Kaggle — không gộp thời gian của hai phần cứng khác nhau.

Chạy:  python -m src.eval.compare [--methods m1b m2_4b_zs ...]
Đầu ra: reports/compare_methods.md, reports/compare_methods.csv (độ đo), reports/compare_runtime.csv (tốc độ)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from src import config
from src.eval import metrics

PRED_DIR = config.DATA_DIR / "predictions"
SPLITS = ("dev", "test_seen", "test_unseen")
DEFAULT_METHODS = ("m1a", "m1b", "m2_4b_zs", "m2_4b_fs", "m2_8b_zs", "m2_8b_fs", "m4")
METRIC_KEYS = [k for k, _ in metrics.SUMMARY_KEYS if k != "n_docs"]
LABELS = dict(metrics.SUMMARY_KEYS)


def load_runs(method_dir: Path) -> list[dict]:
    p = method_dir / "_run.json"
    if not p.exists():
        return []
    d = json.loads(p.read_text(encoding="utf-8"))
    return d if isinstance(d, list) else [d]


def shot_ids(runs: list[dict]) -> set[str]:
    return {d for r in runs for d in r.get("shots") or []}


def short_gpu(gpu: str | None) -> str:
    """'NVIDIA GeForce RTX 3060 Laptop GPU, 6144 MiB, 621.40' → 'RTX 3060 Laptop GPU'; None → 'CPU/không rõ'."""
    if not gpu:
        return "CPU/không rõ"
    name = gpu.split(",")[0].replace("NVIDIA", "").replace("GeForce", "").replace("Tesla", "")
    return " ".join(name.split())


def runtime_by_hardware(method_dir: Path, runs: list[dict]) -> pd.DataFrame:
    """_runtime.csv + cột `hardware`. Dòng không có `run_started` (bản runner cũ) gán cho lượt chạy sớm nhất trong số
    các lượt **không** có dòng nào mang `run_started` của nó (lượt bản cũ). Không chọn theo giờ đơn thuần: Kaggle ghi giờ
    UTC, laptop ghi giờ UTC+7 nên lượt Kaggle chạy sau vẫn có thể có `started` nhỏ hơn."""
    p = method_dir / "_runtime.csv"
    if not p.exists():
        return pd.DataFrame(columns=["doc_id", "seconds", "hardware"])
    rt = pd.read_csv(p)
    hw = {r.get("started"): short_gpu((r.get("hardware") or {}).get("gpu")) for r in runs}
    started = rt["run_started"] if "run_started" in rt else pd.Series([None] * len(rt))
    tagged = {s for s in started if isinstance(s, str)}
    legacy = [r for r in runs if r.get("started") not in tagged] or runs
    first = short_gpu((sorted(legacy, key=lambda r: r.get("started") or "")[0].get("hardware") or {}).get("gpu")) if runs else "CPU/không rõ"
    rt["hardware"] = [hw.get(s, first) if isinstance(s, str) else first for s in started]
    return rt


def compare(methods: list[str], splits=SPLITS) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    gts, _ = metrics.load_ground_truth(allow_draft=False)
    sp = metrics.load_splits()
    split_of = sp.set_index("doc_id").split
    texts = metrics.load_texts(list(gts))
    acc_rows, rt_rows, field_tabs = [], [], {}
    for m in methods:
        mdir = PRED_DIR / m
        if not mdir.exists():
            continue
        runs = load_runs(mdir)
        shots = shot_ids(runs)
        preds = metrics.load_dir(mdir)
        rt = runtime_by_hardware(mdir, runs)
        for s in splits:
            labeled = [d for d in gts if split_of.get(d) == s and d not in shots]
            have = [d for d in labeled if d in preds]
            if not have:
                continue  # chưa chạy tập này
            res = metrics.evaluate(preds, {d: gts[d] for d in labeled}, texts)
            summ = res.summary()
            acc_rows.append({"method": m, "split": s, "n_docs": len(labeled), "coverage": len(have) / len(labeled),
                             **{k: summ.get(k) for k in METRIC_KEYS}})  # fmt: skip
            field_tabs[(m, s)] = res.field_table().set_index("field")["acc"]
            r = rt[rt.doc_id.isin(labeled)]
            for hwname, g in r.groupby("hardware"):
                rt_rows.append({
                    "method": m, "split": s, "hardware": hwname, "n": len(g),
                    "p50_s": g.seconds.median(), "p95_s": g.seconds.quantile(0.95), "mean_s": g.seconds.mean(),
                    "output_tokens_mean": g["output_tokens"].mean() if "output_tokens" in g else None,
                    "errors": int(g["error"].notna().sum()) if "error" in g else 0,
                })  # fmt: skip
    return pd.DataFrame(acc_rows), pd.DataFrame(rt_rows), field_tabs


def _f(x, nd=3) -> str:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "—"
    return f"{x:.{nd}f}" if isinstance(x, float) else str(x)


def _md(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(_f(v) if not isinstance(v, str) else v for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines)


def generalization(acc: pd.DataFrame, key: str = "doc_critical_acc") -> pd.DataFrame:
    """Mức suy giảm khi sang người bán đã gặp / chưa gặp (RQ2), tính theo điểm phần trăm so với dev."""
    piv = acc.pivot(index="method", columns="split", values=key)
    out = pd.DataFrame(index=piv.index)
    for s in SPLITS:
        out[s] = piv[s] if s in piv else None
    if "dev" in piv:
        for s in ("test_seen", "test_unseen"):
            if s in piv:
                out[f"Δ {s} − dev (điểm %)"] = (piv[s] - piv["dev"]) * 100
    return out.reset_index()


def build_report(acc: pd.DataFrame, rt: pd.DataFrame, field_tabs: dict) -> str:
    out = ["# So sánh phương pháp (dev / test_seen / test_unseen)", "",
           "Sinh bởi `python -m src.eval.compare`. Nhãn: XML + nhãn đã duyệt (không dùng nháp). HĐ few-shot bị loại khỏi phần chấm "
           "của phương pháp dùng nó, nên số HĐ có thể chênh nhau 1–2. `coverage` < 1 nghĩa là phương pháp chưa chạy đủ tập "
           "(HĐ thiếu tính là trống mọi trường).", ""]  # fmt: skip
    if acc.empty:
        return "\n".join(out + ["Chưa có dự đoán."])
    out += ["## 1. HĐ đúng toàn bộ trường quan trọng và mức suy giảm (RQ1, RQ2)", "", _md(generalization(acc)), ""]
    for s in SPLITS:
        a = acc[acc.split == s]
        if a.empty:
            continue
        t = a[["method", "n_docs", "coverage", *METRIC_KEYS]].rename(columns={k: LABELS[k] for k in METRIC_KEYS})
        out += [f"## 2. Độ đo chi tiết — {s}", "", _md(t), ""]
    if not rt.empty:
        t = rt.rename(columns={"hardware": "phần cứng", "n": "số HĐ", "p50_s": "p50 (s)", "p95_s": "p95 (s)",
                               "mean_s": "TB (s)", "output_tokens_mean": "token ra TB", "errors": "lỗi"})  # fmt: skip
        out += ["## 3. Thời gian / HĐ theo phần cứng (RQ3)", "",
                "Không so sánh tốc độ giữa hai phần cứng khác nhau như cùng điều kiện. Laptop: RTX 3060 Laptop 6 GB, bị hạ xung do "
                "nhiệt khi chạy lâu.", "", _md(t), ""]  # fmt: skip
    for s in SPLITS:
        cols = {m: tab for (m, ss), tab in field_tabs.items() if ss == s}
        if cols:
            out += [f"## 4. Độ chính xác theo trường — {s}", "", _md(pd.DataFrame(cols).reset_index()), ""]
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--methods", nargs="+", default=list(DEFAULT_METHODS))
    args = ap.parse_args()
    acc, rt, field_tabs = compare(args.methods)
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (config.REPORTS_DIR / "compare_methods.md").write_text(build_report(acc, rt, field_tabs), encoding="utf-8")
    acc.to_csv(config.REPORTS_DIR / "compare_methods.csv", index=False, encoding="utf-8-sig")
    rt.to_csv(config.REPORTS_DIR / "compare_runtime.csv", index=False, encoding="utf-8-sig")
    if not acc.empty:
        print(generalization(acc).to_string(index=False))
    print(config.REPORTS_DIR / "compare_methods.md")


if __name__ == "__main__":
    main()
