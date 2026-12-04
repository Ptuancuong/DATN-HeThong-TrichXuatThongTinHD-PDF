"""Báo cáo giai đoạn 2: sàng lọc mô hình, quét tham số (tuning không cập nhật trọng số), thang tối ưu base → tuned — chỉ trên dev.

Đọc dự đoán đã lưu (không gọi model):
  - Sàng lọc: thư mục `gd2_llm_<model>_k0` → chấm trên **tập HĐ chung** mà mọi model đã chạy.
  - Quét: `gd2_llm_qwen3_4b_instruct_2507_q4_k_m_k{0,1,2,4}` (số ví dụ few-shot), `..._q8_0_k0` (lượng tử)
    → chấm trên tập HĐ chung của từng nhóm.
  - Thang tối ưu M2: `m2_4b_zs_promptv2` (base) → + sửa ký hiệu (áp `repair_series` lên dự đoán đã lưu) → `m2_4b_zs` (prompt v3)
    → `m2_4b_fs` (prompt v3 + 2 ví dụ) — cùng tập dev, loại 2 HĐ ví dụ.
VRAM lấy từ `reports/gd2_vram.csv` (notebook Kaggle ghi từ `/api/ps` sau mỗi lượt), nếu có.

Chạy:  python -m src.eval.gd2
Đầu ra: reports/gd2.md, reports/gd2_*.csv, reports/figures/gd2_*.png
"""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from src import config  # noqa: E402
from src.eval import metrics  # noqa: E402
from src.eval.compare import PRED_DIR, load_runs, shot_ids  # noqa: E402
from src.methods.parse import repair_series  # noqa: E402

FIG_DIR = config.REPORTS_DIR / "figures"
INK, INK_2, GRID, BLUE, ORANGE = "#0b0b0b", "#52514e", "#e5e4e0", "#2a78d6", "#eb6834"
Q4 = "gd2_llm_qwen3_4b_instruct_2507_q4_k_m"
KEYS = [("doc_critical_acc", "HĐ đúng trường QT"), ("header_field_acc", "Trường header"), ("items_row_f1", "Dòng hàng row-F1"),
        ("items_cell_f1", "Dòng hàng cell-F1"), ("valid_rate", "Qua ràng buộc"), ("hallucination_rate", "Ảo giác")]  # fmt: skip


def _dirs(prefix: str) -> list[str]:
    return sorted(p.name for p in PRED_DIR.glob(prefix + "*") if p.is_dir())


def score(methods: list[str], gts: dict, texts: dict, transform=None, common: bool = True) -> pd.DataFrame:
    """Chấm các phương pháp trên dev; `common`: chỉ HĐ mà mọi phương pháp đều có dự đoán (so sánh công bằng)."""
    dev = set(metrics.load_splits().query("split == 'dev'").doc_id)
    preds = {m: metrics.load_dir(PRED_DIR / m) for m in methods}
    runs = {m: load_runs(PRED_DIR / m) for m in methods}
    shots = set().union(*(shot_ids(r) for r in runs.values())) if runs else set()
    ids_of = {m: {d for d in preds[m] if d in gts and d in dev and d not in shots} for m in methods}
    if not ids_of:
        return pd.DataFrame()
    shared = set.intersection(*ids_of.values()) if common else None
    rows = []
    for m in methods:
        ids = sorted(shared if common else ids_of[m])
        if not ids:
            continue
        p = {d: (transform(preds[m][d]) if transform else preds[m][d]) for d in ids}
        res = metrics.evaluate(p, {d: gts[d] for d in ids}, texts)
        summ = res.summary()
        rt_path = PRED_DIR / m / "_runtime.csv"
        rt = pd.read_csv(rt_path) if rt_path.exists() else pd.DataFrame(columns=["doc_id", "seconds"])
        rt = rt[rt.doc_id.isin(ids)]
        info = runs[m][-1] if runs[m] else {}
        rows.append({
            "method": m, "model": info.get("model"), "params": info.get("parameter_size"), "quant": info.get("quantization"),
            "gpu": ((info.get("hardware") or {}).get("gpu") or "").split(",")[0], "n_docs": len(ids),
            **{k: summ.get(k) for k, _ in KEYS},
            "p50_s": rt.seconds.median() if len(rt) else None,
            "output_tokens": rt["output_tokens"].mean() if "output_tokens" in rt and len(rt) else None,
            "thinking_chars": rt["thinking_chars"].mean() if "thinking_chars" in rt and len(rt) else None,
            "truncated": rt["truncated"].fillna(False).astype(bool).mean() if "truncated" in rt and len(rt) else 0.0,
        })  # fmt: skip
    return pd.DataFrame(rows)


def vram_table(v: pd.DataFrame) -> pd.DataFrame:
    """VRAM mỗi model lấy ở **lượt đầu tiên** (notebook chạy sàng lọc zero-shot trước): lượt few-shot sau đó có ngữ cảnh
    dài hơn nên KV cache lớn hơn (vd. Qwen3-4B 3,88 → 4,49 GB) — không đại diện cho cấu hình zero-shot trong bảng.
    Ollama ghi thẻ mặc định là ':latest' (phi4-mini:latest) trong khi lượt chạy ghi 'phi4-mini' → bỏ hậu tố khi ghép."""
    v = v.assign(model=v.model.str.removesuffix(":latest"))
    return v.drop_duplicates("model", keep="first")[["model", "vram_gb", "size_gb"]]


def with_vram(df: pd.DataFrame) -> pd.DataFrame:
    p = config.REPORTS_DIR / "gd2_vram.csv"
    if df.empty or not p.exists():
        return df
    v = vram_table(pd.read_csv(p))
    return df.assign(_m=df.model.fillna("").str.removesuffix(":latest")).merge(
        v.rename(columns={"model": "_m"}), on="_m", how="left").drop(columns="_m")


def _repair(inv):
    t, s = repair_series(inv.template_code, inv.series)
    return inv.model_copy(update={"template_code": t, "series": s})


def ladder(gts, texts) -> pd.DataFrame:
    """Thang tối ưu M2 4B trên dev (cùng tập HĐ): base → tuned."""
    steps = [("m2_4b_zs_promptv2", None, "Base: zero-shot, prompt v2"),
             ("m2_4b_zs_promptv2", _repair, "+ hậu xử lý ký hiệu"),
             ("m2_4b_zs", None, "+ prompt v3"),
             ("m2_4b_fs", None, "+ few-shot (k=2)")]  # fmt: skip
    have = [s for s in steps if (PRED_DIR / s[0]).exists()]
    if not have:
        return pd.DataFrame()
    dev = set(metrics.load_splits().query("split == 'dev'").doc_id)
    shots = set().union(*(shot_ids(load_runs(PRED_DIR / m)) for m, *_ in have))
    ids = set.intersection(*({d for d in metrics.load_dir(PRED_DIR / m) if d in gts and d in dev} for m, *_ in have)) - shots
    rows = []
    for m, tf, label in have:
        preds = metrics.load_dir(PRED_DIR / m)
        p = {d: (tf(preds[d]) if tf else preds[d]) for d in ids}
        summ = metrics.evaluate(p, {d: gts[d] for d in ids}, texts).summary()
        rows.append({"bước": label, "method": m, "n_docs": len(ids), **{k: summ.get(k) for k, _ in KEYS}})
    return pd.DataFrame(rows)


BENCH = [  # (phương pháp · mô hình, cấu hình, thư mục độ chính xác, thư mục đo tốc độ trên T4 nếu khác)
    ("M1a · mẫu bố cục (9 mẫu YAML)", "mẫu viết tay", "m1a", None),
    ("M1b · anchor + regex", "luật viết tay", "m1b", None),
    ("M2 · Qwen3-4B", "base: zero-shot", "m2_4b_zs", f"{Q4}_k0"),
    ("M2 · Qwen3-4B", "tuned: few-shot k=2", "m2_4b_fs", f"{Q4}_k2"),
    ("M2 · Qwen3-8B", "base: zero-shot", "m2_8b_zs", None),
    ("M2 · Qwen3-8B", "tuned: few-shot k=2", "m2_8b_fs", None),
    ("M4 · M1b + ràng buộc + Qwen3-4B", "kết hợp (few-shot k=2)", "m4", f"{Q4}_k2"),  # tốc độ ≈ M2 4B fs + M1b
]  # fmt: skip


def benchmark(gts, texts) -> pd.DataFrame:
    """Bảng benchmark trên dev: mọi phương pháp, base vs tuned, cùng prompt v3. Độ chính xác lấy từ lượt chính thức; thời gian
    lấy trên Kaggle T4 cho mọi mô hình — lượt dev chính thức của Qwen3-4B chạy trên laptop (hạ xung) nên đo lại tốc độ bằng lượt
    quét trên T4 cùng cấu hình. M1b chạy CPU."""
    rows = []
    for label, cfg, m, speed_dir in BENCH:
        if not (PRED_DIR / m).exists():
            continue
        acc = score([m], gts, texts, common=False)
        if acc.empty:
            continue
        r = acc.iloc[0].to_dict()
        sp = score([speed_dir], gts, texts, common=False).iloc[0] if speed_dir and (PRED_DIR / speed_dir).exists() else r
        rows.append({"phương pháp": label, "cấu hình": cfg, "method": m, "n_docs": r["n_docs"],
                     **{k: r[k] for k, _ in KEYS}, "p50_s": sp["p50_s"],
                     "phần cứng": "CPU" if m in ("m1a", "m1b") else sp["gpu"]})  # fmt: skip
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- biểu đồ

def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=INK_2)


def _short(m: str) -> str:
    return (m or "").replace("-instruct-2507-q4_K_M", "-instruct").replace(":latest", "")


def fig_screening(df: pd.DataFrame, name: str, title: str) -> None:
    if df.empty:
        return
    fig, ax = plt.subplots(figsize=(6.4, 4.0), dpi=200)
    for _, r in df.iterrows():
        chosen = "qwen3" in (r.model or "") and ("4b-instruct" in (r.model or "") or "vl:4b" in (r.model or ""))
        ax.scatter(r.p50_s, r.doc_critical_acc * 100, s=90, color=BLUE if chosen else ORANGE, zorder=3)
        ax.annotate(_short(r.model), (r.p50_s, r.doc_critical_acc * 100), textcoords="offset points", xytext=(7, 4),
                    fontsize=8, color=INK)  # fmt: skip
    ax.set_xlabel("Thời gian / HĐ, trung vị (s) — thấp hơn là tốt", color=INK_2)
    ax.set_ylabel("HĐ đúng toàn bộ trường quan trọng (%)", color=INK_2)
    ax.set_title(title, loc="left", fontsize=11, color=INK)
    _style(ax)
    fig.tight_layout()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{name}.png")
    plt.close(fig)


def fig_line(df: pd.DataFrame, x: str, name: str, title: str, xlabel: str) -> None:
    if df.empty or len(df) < 2:
        return
    df = df.sort_values(x)
    fig, ax = plt.subplots(figsize=(5.6, 3.6), dpi=200)
    ax.plot(df[x], df.doc_critical_acc * 100, "-o", color=BLUE, label="HĐ đúng trường quan trọng")
    ax.plot(df[x], df.items_row_f1 * 100, "-o", color=ORANGE, label="Dòng hàng row-F1")
    for col, c in (("doc_critical_acc", BLUE), ("items_row_f1", ORANGE)):
        for xv, yv in zip(df[x], df[col] * 100):
            ax.annotate(f"{yv:.0f}", (xv, yv), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=8, color=c)
    ax.set_xticks(list(df[x]))
    ax.set_xlabel(xlabel, color=INK_2)
    ax.set_ylabel("%", color=INK_2)
    ax.set_ylim(0, 105)
    ax.set_title(title, loc="left", fontsize=11, color=INK)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    _style(ax)
    fig.tight_layout()
    fig.savefig(FIG_DIR / f"{name}.png")
    plt.close(fig)


def fig_ladder(df: pd.DataFrame) -> None:
    if df.empty:
        return
    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=200)
    xs = range(len(df))
    ax.bar(xs, df.doc_critical_acc * 100, color=[GRID] + [BLUE] * (len(df) - 1), width=0.6)
    for i, v in enumerate(df.doc_critical_acc * 100):
        ax.text(i, v + 1.5, f"{v:.1f}%", ha="center", fontsize=9, color=INK)
    ax.set_xticks(list(xs), [b.replace(": ", ":\n").replace("+ ", "+ ") for b in df["bước"]], fontsize=8)
    ax.set_ylim(0, 105)
    ax.set_ylabel("HĐ đúng toàn bộ trường quan trọng (%)", color=INK_2, fontsize=8)
    ax.set_title(f"M2 Qwen3-4B trên dev ({int(df.n_docs.iloc[0])} HĐ): base → tối ưu", loc="left", fontsize=11, color=INK)
    _style(ax)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "gd2_ladder.png")
    plt.close(fig)


def _md(df: pd.DataFrame, cols: list[str]) -> str:
    if df.empty:
        return "_Chưa có dự đoán._"
    t = df[[c for c in cols if c in df]].copy()
    for c in t.columns:
        if t[c].dtype.kind == "f":
            t[c] = t[c].map(lambda v: "—" if pd.isna(v) else f"{v:.3f}")
    head = "| " + " | ".join(t.columns) + " |\n|" + "---|" * len(t.columns)
    return head + "\n" + "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in t.itertuples(index=False))


def main() -> None:
    gts, _ = metrics.load_ground_truth(allow_draft=False)
    texts = metrics.load_texts(list(gts))
    show = ["model", "params", "quant", "n_docs", *[k for k, _ in KEYS], "p50_s", "output_tokens", "vram_gb", "gpu"]

    llm = with_vram(score([d for d in _dirs("gd2_llm_") if d.endswith("_k0") and "q8_0" not in d], gts, texts))
    k_sweep = score([f"{Q4}_k{k}" for k in (0, 1, 2, 4) if (PRED_DIR / f"{Q4}_k{k}").exists()], gts, texts)
    if not k_sweep.empty:
        k_sweep["k"] = k_sweep.method.str.extract(r"_k(\d+)$").astype(int)
    quant = with_vram(score([m for m in (f"{Q4}_k0", "gd2_llm_qwen3_4b_instruct_2507_q8_0_k0") if (PRED_DIR / m).exists()], gts, texts))
    lad = ladder(gts, texts)
    bench = benchmark(gts, texts)

    fig_screening(llm, "gd2_screening_llm", "Sàng lọc LLM (dev, zero-shot, prompt v3)")
    fig_line(k_sweep, "k", "gd2_sweep_k", "Số ví dụ few-shot (Qwen3-4B, dev)", "k (số ví dụ trong prompt)")
    fig_ladder(lad)

    for name, df in (("screening_llm", llm), ("sweep_k", k_sweep), ("sweep_quant", quant), ("ladder", lad),
                     ("benchmark", bench)):  # fmt: skip
        if not df.empty:
            df.to_csv(config.REPORTS_DIR / f"gd2_{name}.csv", index=False, encoding="utf-8-sig")
    out = ["# Giai đoạn 2: chọn mô hình và tối ưu (chỉ tập dev)", "",
           "Sinh bởi `python -m src.eval.gd2`. Mọi lượt dùng prompt v3, JSON schema, temperature 0, seed 42; tối ưu **không cập nhật "
           "trọng số**. Mỗi bảng chấm trên tập HĐ dev chung của các cấu hình trong bảng (cột `n_docs`), loại HĐ dùng làm ví dụ few-shot. "
           "Tốc độ chỉ so được giữa các dòng cùng GPU.", "",
           "## 1. Sàng lọc LLM (M2)", "", _md(llm, show), "",
           "## 2. Quét số ví dụ few-shot k (Qwen3-4B)", "", _md(k_sweep, ["k", *show]), "",
           "## 3. Lượng tử hóa (Qwen3-4B, zero-shot)", "", _md(quant, show), "",
           "## 4. Thang tối ưu M2: base → tuned (laptop RTX 3060)", "", _md(lad, ["bước", "n_docs", *[k for k, _ in KEYS]]), "",
           "## 5. Benchmark trên dev: các phương pháp, base vs tuned", "",
           "Độ chính xác từ lượt chính thức (prompt v3; few-shot loại 2 HĐ ví dụ nên `n_docs` 87). Thời gian p50 đo trên Kaggle T4 "
           "(Qwen3-4B: lượt quét cùng cấu hình, vì lượt dev chính thức chạy trên laptop bị hạ xung); M1b chạy CPU.", "",
           _md(bench, ["phương pháp", "cấu hình", "n_docs", *[k for k, _ in KEYS], "p50_s", "phần cứng"]), ""]  # fmt: skip
    (config.REPORTS_DIR / "gd2.md").write_text("\n".join(out), encoding="utf-8")
    print(config.REPORTS_DIR / "gd2.md")
    if not lad.empty:
        print(lad[["bước", "n_docs", "doc_critical_acc", "items_row_f1"]].to_string(index=False))


if __name__ == "__main__":
    main()
