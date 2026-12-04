"""Chạy một phương pháp trên một/nhiều tập, ghi dự đoán + thời gian, rồi chấm điểm.

Chạy:  python -m src.methods.run --method m1b --split dev [--allow-draft] [--limit N] [--resume]
Phương pháp: xem METHODS (m1b, m2_4b_zs, m2_4b_fs, m2_8b_zs, ...).
Đầu ra:
  data/predictions/<method>/<doc_id>.json   dự đoán (Invoice)
  data/predictions/<method>/_runtime.csv    doc_id, seconds, error (+ token, num_ctx với LLM)
  data/predictions/<method>/_run.json       danh sách lượt chạy: model, lượng tử hóa, phần cứng, few-shot, thời điểm
  reports/eval_<method>_<splits>.md         bảng độ đo (src/eval/metrics.py)
Quy tắc: chỉ chạy --split dev khi đang phát triển; tập test chạy một lần sau khi chốt luật/prompt.
HĐ dùng làm few-shot bị loại khỏi phần chấm điểm.
"""
from __future__ import annotations

import argparse
import json
import platform
import subprocess
import time
import traceback
from datetime import datetime

import pandas as pd

from src import config
from src.eval import metrics
from src.methods.base import Method, load_documents

PRED_DIR = config.DATA_DIR / "predictions"

QWEN_4B = "qwen3:4b-instruct-2507-q4_K_M"
QWEN_8B = "qwen3:8b"  # chưa có bản instruct 2507 cỡ 8B → bản hybrid, tắt suy nghĩ bằng think=false + "/no_think"
METHODS = {
    "m1a": lambda: _template(),
    "m1b": lambda: _anchor(),
    "m2_4b_zs": lambda: _llm(QWEN_4B, 0, "m2_4b_zs"),
    "m2_4b_fs": lambda: _llm(QWEN_4B, 2, "m2_4b_fs"),
    "m2_8b_zs": lambda: _llm(QWEN_8B, 0, "m2_8b_zs", no_think=True),
    "m2_8b_fs": lambda: _llm(QWEN_8B, 2, "m2_8b_fs", no_think=True),
    # M4: M1b + ràng buộc + M2 (4B few-shot, cấu hình chính). `m4` đọc dự đoán M2 đã lưu (không cần GPU); `m4_live` gọi Ollama.
    "m4": lambda: _hybrid(cached=True),
    "m4_live": lambda: _hybrid(cached=False),
}


def _hybrid(cached: bool):
    from src.methods.hybrid import CachedLLM, Hybrid

    llm = CachedLLM("m2_4b_fs") if cached else _llm(QWEN_4B, 2, "m2_4b_fs")
    return Hybrid(llm, name="m4" if cached else "m4_live")


def _template():
    from src.methods.template_based import TemplateBased

    return TemplateBased()


def _anchor():
    from src.methods.anchor_regex import AnchorRegex

    return AnchorRegex()


def _llm(model: str, shots: int, name: str, no_think: bool = False):
    from src.methods.llm_text import LLMText

    return LLMText(model, shots=shots, name=name, no_think=no_think)


def custom_name(model: str, shots: int) -> str:
    """Tên thư mục cho lượt sàng lọc/quét: 'gd2_llm_' + model (ký tự lạ → '_') + k."""
    import re

    tag = re.sub(r"[^a-z0-9.]+", "_", model.lower()).strip("_")
    return f"gd2_llm_{tag}_k{shots}"


def custom_method(model: str, shots: int = 0, name: str | None = None):
    """Phương pháp dựng từ model bất kỳ (cùng prompt v3, schema, parse) — dùng cho sàng lọc mô hình và quét tham số trên dev.
    Model qwen3 bản lai (không 'instruct') được thêm công tắc /no_think như M2 8B."""
    name = name or custom_name(model, shots)
    from src.methods.llm_text import LLMText

    hybrid_qwen3 = model.startswith("qwen3:") and "instruct" not in model
    return LLMText(model, shots=shots, name=name, no_think=hybrid_qwen3)


def get_method(name: str) -> Method:
    if name not in METHODS:
        raise ValueError(f"Chưa có phương pháp {name}; có: {', '.join(METHODS)}")
    return METHODS[name]()


def hardware() -> dict:
    gpu = None
    try:
        gpu = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip() or None  # fmt: skip
    except (OSError, subprocess.SubprocessError):
        pass
    return {"cpu": platform.processor(), "os": platform.platform(), "gpu": gpu}


def load_runs(out_dir) -> list[dict]:
    """Các lượt chạy của một phương pháp (`_run.json` là danh sách; bản cũ là một object)."""
    p = out_dir / "_run.json"
    if not p.exists():
        return []
    d = json.loads(p.read_text(encoding="utf-8"))
    return d if isinstance(d, list) else [d]


def record_run(out_dir, info: dict) -> None:
    """Thêm một lượt chạy (không ghi đè): dev chạy ở laptop, test chạy trên Kaggle vẫn giữ đủ phần cứng từng lượt.
    Mỗi dòng `_runtime.csv` có `run_started` để biết HĐ đó chạy ở lượt nào."""
    runs = [r for r in load_runs(out_dir) if r.get("started") != info.get("started")] + [info]
    (out_dir / "_run.json").write_text(json.dumps(runs, ensure_ascii=False, indent=2), encoding="utf-8")


def run(method: Method, doc_ids: list[str], resume: bool = False) -> pd.DataFrame:
    out_dir = PRED_DIR / method.name
    out_dir.mkdir(parents=True, exist_ok=True)
    rt_path = out_dir / "_runtime.csv"
    old = pd.read_csv(rt_path) if resume and rt_path.exists() else pd.DataFrame(columns=["doc_id"])
    done = set(old.doc_id) & {p.stem for p in out_dir.glob("*.json") if not p.name.startswith("_")} if resume else set()
    info = method.run_info() if hasattr(method, "run_info") else {}
    started = datetime.now().isoformat(timespec="seconds")
    record_run(out_dir, {"method": method.name, **info, "hardware": hardware(), "started": started,
                         "n_docs": len(doc_ids)})  # fmt: skip

    rows = [r for r in old.to_dict("records") if r["doc_id"] in done]
    todo = [d for d in load_documents(doc_ids) if d.doc_id not in done]
    for k, doc in enumerate(todo, 1):
        t0, err = time.perf_counter(), None
        try:
            inv = method.extract(doc)
            (out_dir / f"{doc.doc_id}.json").write_text(inv.model_dump_json(indent=2), encoding="utf-8")
        except Exception:  # noqa: BLE001 — một HĐ lỗi không được dừng cả lượt chạy
            err = traceback.format_exc(limit=2)
            (out_dir / f"{doc.doc_id}.json").unlink(missing_ok=True)
        rows.append({"doc_id": doc.doc_id, "seconds": round(time.perf_counter() - t0, 4), "error": err,
                     "run_started": started, **getattr(method, "last_stats", {})})  # fmt: skip
        if k % 10 == 0 or k == len(todo):
            pd.DataFrame(rows).to_csv(rt_path, index=False, encoding="utf-8-sig")  # lưu dần: dừng giữa chừng vẫn resume được
            print(f"  {k}/{len(todo)}", flush=True)
    rt = pd.DataFrame(rows)
    rt.to_csv(rt_path, index=False, encoding="utf-8-sig")
    return rt


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", choices=list(METHODS), help="phương pháp đã đăng ký; hoặc dùng --model cho sàng lọc/quét")
    ap.add_argument("--model", help="model Ollama bất kỳ (sàng lọc / quét tham số, chỉ dùng trên dev)")
    ap.add_argument("--shots", type=int, default=0, help="số ví dụ few-shot khi dùng --model")
    ap.add_argument("--name", help="tên thư mục dự đoán khi dùng --model (mặc định sinh từ model + tham số)")
    ap.add_argument("--split", nargs="+", default=["dev"])
    ap.add_argument("--allow-draft", action="store_true", help="chấm bằng nháp Claude cho HĐ chưa duyệt")
    ap.add_argument("--limit", type=int, help="chỉ chạy N HĐ đầu có nhãn (thử nhanh khi phát triển)")
    ap.add_argument("--resume", action="store_true", help="bỏ qua HĐ đã có dự đoán")
    args = ap.parse_args()

    if args.model:
        method = custom_method(args.model, args.shots, args.name)
    elif args.method:
        method = get_method(args.method)
    else:
        ap.error("cần --method hoặc --model")
    splits = metrics.load_splits()
    gts, source = metrics.load_ground_truth(args.allow_draft)
    ids = list(splits[splits.split.isin(args.split)].doc_id)
    shot_ids = set(getattr(method, "_shots", None) and [d for *_, d in method._shots] or [])
    if args.limit:
        ids = [d for d in ids if d in gts and d not in shot_ids][: args.limit]
    rt = run(method, ids, args.resume)
    rt = rt[rt.doc_id.isin(ids)]  # _runtime.csv cộng dồn mọi tập; chỉ thống kê các HĐ của lượt này
    print(f"{method.name}: {len(rt)} HĐ, lỗi {rt.error.notna().sum()}, p50 {rt.seconds.median():.2f} s, "
          f"p95 {rt.seconds.quantile(0.95):.2f} s")  # fmt: skip

    split_of = splits.set_index("doc_id").split
    run_ids = set(ids)
    groups = {s: [d for d in gts if split_of.get(d) == s and d in run_ids and d not in shot_ids] for s in args.split}
    eval_ids = [d for g in groups.values() for d in g]
    preds = metrics.load_dir(PRED_DIR / method.name)
    res = metrics.evaluate(preds, {d: gts[d] for d in eval_ids}, metrics.load_texts(eval_ids))
    n_draft = sum(source[d] == "claude" for d in eval_ids)
    note = f"Phương pháp `{method.name}`, {len(eval_ids)} HĐ có nhãn." + (
        f" Loại {len(shot_ids)} HĐ few-shot khỏi phần chấm." if shot_ids else ""
    ) + (f" **{n_draft} nhãn nháp chưa duyệt — chỉ để phát triển, không đưa vào báo cáo.**" if n_draft else "")
    name = f"{method.name}_{'_'.join(args.split)}" + (f"_n{args.limit}" if args.limit else "")
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (config.REPORTS_DIR / f"eval_{name}.md").write_text(metrics.build_report(name, res, groups, note), encoding="utf-8")
    res.fields.to_csv(config.REPORTS_DIR / f"eval_{name}_fields.csv", index=False, encoding="utf-8-sig")
    print(metrics.summary_table(res, groups).to_string(index=False))
    print(metrics.field_table_md(res).to_string(index=False))


if __name__ == "__main__":
    main()
