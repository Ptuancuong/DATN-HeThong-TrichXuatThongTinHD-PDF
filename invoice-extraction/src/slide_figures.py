"""Biểu đồ cho slide báo cáo giai đoạn 2: cùng số liệu với src/viz.py nhưng chữ to, khung rộng để chiếu.

Chạy:  python -m src.slide_figures
Đầu ra: reports/figures/slides/*.png (nền trắng, 200 dpi). Số liệu tính lại từ manifest, doc_features, splits và nhãn
(không chép tay). Sơ đồ quy trình vẽ trực tiếp trên slide nên không có ở đây.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from src import config  # noqa: E402
from src.profiling import FIELD_LABELS, QUALITY_LABELS, dedup_funnel  # noqa: E402
from src.viz import BLUE, GRID, INK, INK_2, INK_3  # noqa: E402

OUT_DIR = config.REPORTS_DIR / "figures" / "slides"
ORANGE = "#eb6834"
FS = 17  # cỡ chữ cơ sở (pt) — ở 200 dpi, hình rộng 9,6 in ≈ 1920 px, chữ ≈ 47 px trên slide 1920 px

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": FS, "axes.edgecolor": GRID, "axes.labelcolor": INK_2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "xtick.color": INK_2, "ytick.color": INK, "xtick.labelsize": FS - 2, "ytick.labelsize": FS,
    "axes.titlesize": FS + 1, "axes.titleweight": "semibold", "axes.titlelocation": "left", "axes.titlecolor": INK,
    "figure.facecolor": "white", "savefig.dpi": 200, "savefig.bbox": "tight",
})  # fmt: skip


def _save(fig, name: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_DIR / f"{name}.png")
    plt.close(fig)


def vi_num(s: str) -> str:
    """Định dạng số kiểu Việt Nam: '1,153' → '1.153', '19.9%' → '19,9%'."""
    return s.replace(",", "\0").replace(".", ",").replace("\0", ".")


def _hbar(ax, labels, values, colors=None, fmt="{:,.0f}"):
    """Thanh ngang, phần tử đầu ở trên cùng, giá trị ghi cuối thanh; bỏ trục x cho gọn."""
    y = list(range(len(labels)))[::-1]
    ax.barh(y, values, height=0.62, color=colors or BLUE, zorder=2)
    ax.set_yticks(y, labels)
    vmax = max(values) or 1
    for yi, v in zip(y, values):
        ax.text(v + vmax * 0.015, yi, vi_num(fmt.format(v)), va="center", fontsize=FS, color=INK, weight="semibold")
    ax.set_xlim(0, vmax * 1.15)
    ax.grid(False)
    ax.tick_params(length=0)
    ax.set_xticks([])
    for s in ("left", "bottom"):
        ax.spines[s].set_visible(False)


def labeled_counts() -> pd.DataFrame:
    """Số HĐ có nhãn chuẩn (XML + đã duyệt), số dòng hàng và số nhóm người bán theo tập."""
    from src.eval.metrics import load_ground_truth, load_splits

    gts, _ = load_ground_truth(allow_draft=False)
    sp = load_splits().set_index("doc_id")
    rows = []
    for s in ("dev", "test_seen", "test_unseen"):
        ids = [d for d in gts if sp.split.get(d) == s]
        rows.append({"split": s, "docs": len(ids), "items": sum(len(gts[d].items) for d in ids),
                     "sellers": sp.loc[ids, "seller_group"].nunique()})  # fmt: skip
    return pd.DataFrame(rows)


def fig_funnel(manifest: pd.DataFrame, n_labeled: int) -> None:
    f = dedup_funnel(manifest)
    labels = ["File PDF gốc (kể cả trong ZIP)", "Bỏ trùng byte (MD5)", "Bỏ trùng nội dung", "Hóa đơn dùng được",
              "Có nhãn → thí nghiệm"]  # fmt: skip
    values = [*f["số tài liệu"], n_labeled]
    fig, ax = plt.subplots(figsize=(9.6, 3.6))
    _hbar(ax, labels, values, colors=[BLUE] * 4 + [ORANGE])
    unique = manifest[manifest.dup_of.isna()]
    dropped = unique[unique.doc_type != "invoice"].doc_type.value_counts()
    names = {"error_notice": "TB sai sót", "scanned": "scan", "encrypted": "mã hóa", "shipping_label": "vận đơn",
             "minutes": "biên bản"}  # fmt: skip
    fig.text(0.0, -0.04, "Loại: " + ", ".join(f"{names.get(k, k)} {v}" for k, v in dropped.items()), fontsize=FS - 3,
             color=INK_2)
    _save(fig, "s01_funnel")


def fig_diversity(inv: pd.DataFrame, top: int = 8) -> None:
    per = inv.groupby("platform").size().sort_values(ascending=False)
    head, rest = per.head(top), per.iloc[top:]
    names = [p.replace("self:", "").replace(".vn", "").replace(".com", "") + (" (tự vận hành)" if p.startswith("self:")
             else "") for p in head.index]  # fmt: skip
    counts = inv.seller_tax_code_guess.fillna("?").value_counts()
    buckets = pd.cut(counts, [0, 1, 2, 5, 10, 1000], labels=["1 HĐ", "2 HĐ", "3–5 HĐ", "6–10 HĐ", "> 10 HĐ"])
    vc = buckets.value_counts().sort_index()
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.4), gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.45})
    _hbar(axes[0], [*names, f"{len(rest)} nền tảng khác"], [*head.values, int(rest.sum())])
    axes[0].set_title(f"{len(per)} nền tảng phát hành HĐĐT (số HĐ)")
    axes[1].bar(vc.index.astype(str), vc.values, width=0.62, color=[ORANGE] + [BLUE] * 4, zorder=2)
    for x, v in zip(vc.index.astype(str), vc.values):
        axes[1].text(x, v + 1, str(v), ha="center", fontsize=FS, color=INK, weight="semibold")
    axes[1].set_title(f"{len(counts)} người bán: số người bán theo số HĐ")
    axes[1].set_ylim(0, vc.max() * 1.18)
    axes[1].grid(False)
    axes[1].set_yticks([])
    axes[1].spines["left"].set_visible(False)
    axes[1].tick_params(axis="x", labelsize=FS - 1, length=0)
    _save(fig, "s02_diversity")


def fig_cleaning(feats: pd.DataFrame, top: int = 6) -> None:
    n = len(feats)
    q = sorted(((QUALITY_LABELS[c], int(feats[c].sum())) for c in QUALITY_LABELS), key=lambda r: -r[1])
    q_nz = [r for r in q if r[1]]
    miss = sorted(((label, 100 - feats[f"has_{f}"].mean() * 100) for f, label in FIELD_LABELS.items()),
                  key=lambda r: -r[1])[:top]  # fmt: skip
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.6), gridspec_kw={"width_ratios": [1, 1.1], "wspace": 0.55})
    _hbar(axes[0], [r[0] for r in q_nz], [r[1] for r in q_nz], fmt="{:,.0f} HĐ")
    axes[0].set_title("Lỗi ký tự trong text layer")
    zero = [r[0] for r in q if not r[1]]
    axes[0].text(0, -0.9, f"{len(zero)} loại lỗi khác: 0 HĐ (kể cả U+FFFD, font TCVN3)", fontsize=FS - 3, color=INK_2,
                 transform=axes[0].get_yaxis_transform())
    _hbar(axes[1], [r[0] for r in miss], [r[1] for r in miss], colors=[ORANGE] + [BLUE] * (top - 1), fmt="{:.1f}%")
    axes[1].set_title(f"Trường không in trên HĐ (% của {n} HĐ)")
    _save(fig, "s03_cleaning")


def fig_splits(lc: pd.DataFrame) -> None:
    names = {"dev": "dev", "test_seen": "seen", "test_unseen": "unseen"}
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2), gridspec_kw={"wspace": 0.35})
    for ax, col, title in zip(axes, ("sellers", "docs", "items"), ("Nhóm người bán", "Hóa đơn có nhãn", "Dòng hàng")):
        ax.bar([names[s] for s in lc.split], lc[col], width=0.62, color=[BLUE, "#6da7ec", ORANGE], zorder=2)
        for x, v in zip([names[s] for s in lc.split], lc[col]):
            ax.text(x, v * 1.02, vi_num(f"{v:,}"), ha="center", va="bottom", fontsize=FS, color=INK, weight="semibold")
        # nhóm người bán ở seen trùng với dev → không cộng tổng
        ax.set_title(title if col == "sellers" else vi_num(f"{title} (tổng {lc[col].sum():,})"))
        ax.set_ylim(0, lc[col].max() * 1.2)
        ax.grid(False)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="x", labelsize=FS, length=0)
    _save(fig, "s04_splits")


CHOSEN_LLM = "qwen3:4b-instruct-2507-q4_K_M"
MODEL_NAMES = {CHOSEN_LLM: "Qwen3-4B", "gemma3:4b": "Gemma 3 4B", "llama3.2:3b": "Llama 3.2 3B", "phi4-mini": "Phi-4-mini",
               "qwen2.5:3b": "Qwen2.5 3B"}  # fmt: skip


def _pct(v: float) -> str:
    return vi_num(f"{v * 100:.1f}%")


def _cost(r, sep: str = " · ") -> str:
    """Dòng phụ dưới tên: tốc độ trung vị và VRAM (T4) — chỉ so được giữa các dòng cùng GPU."""
    p50, vram = getattr(r, "p50_s", None), getattr(r, "vram_gb", None)
    parts = [vi_num(f"{p50:.0f} s/HĐ")] if pd.notna(p50) else []
    if pd.notna(vram):
        parts.append(vi_num(f"{vram:.1f} GB"))
    return sep.join(parts)


def fig_screening(llm: pd.DataFrame) -> None:
    """Sàng lọc LLM: % HĐ đúng toàn bộ trường quan trọng (dev, zero-shot); model được chọn tô cam."""
    fig, ax = plt.subplots(figsize=(12, 5.2))
    df = llm.sort_values("doc_critical_acc", ascending=False)
    labels = [f"{MODEL_NAMES.get(m, m)}  ·  {_cost(r)}" for m, (_, r) in zip(df.model, df.iterrows())]
    _hbar(ax, labels, list(df.doc_critical_acc * 100), colors=[ORANGE if m == CHOSEN_LLM else BLUE for m in df.model],
          fmt="{:.1f}%")  # fmt: skip
    ax.set_xlim(0, 100)
    ax.tick_params(axis="y", labelsize=FS)
    ax.set_title(f"M2 · LLM đọc text ({int(df.n_docs.iloc[0])} HĐ dev)")
    fig.text(0.0, -0.05, "% HĐ đúng cả 7 trường quan trọng · zero-shot, cùng prompt v3 · s/HĐ và VRAM đo trên Kaggle T4",
             fontsize=FS - 3, color=INK_2)  # fmt: skip
    _save(fig, "s05_screening")


def fig_sweeps(k: pd.DataFrame, quant: pd.DataFrame) -> None:
    """Hai quét tham số trên dev (cột = % HĐ đúng toàn bộ); cấu hình đã chốt trước khi chạy test tô cam."""
    panels = [
        (k.sort_values("k"), lambda r: f"k={r.k}", lambda r: r.k == 2, "Số ví dụ few-shot · Qwen3-4B"),
        (quant, lambda r: f"{r.quant.split('_')[0]}\n{_cost(r, chr(10))}", lambda r: r.quant.startswith("Q4"),
         "Lượng tử hóa · Qwen3-4B"),
    ]  # fmt: skip
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.0), gridspec_kw={"wspace": 0.25, "width_ratios": [4, 2.4]})
    for ax, (df, lab, chosen, title) in zip(axes, panels):
        rows = list(df.itertuples(index=False))
        xs = [lab(r) for r in rows]
        vals = [r.doc_critical_acc * 100 for r in rows]
        ax.bar(xs, vals, width=0.62, color=[ORANGE if chosen(r) else BLUE for r in rows], zorder=2)
        for x, v in zip(xs, vals):
            ax.text(x, v + 2, vi_num(f"{v:.1f}"), ha="center", fontsize=FS, color=INK, weight="semibold")
        ax.set_ylim(0, 112)
        ax.set_title(title)
        ax.grid(False)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="x", labelsize=FS - 2, length=0)
    fig.text(0.0, -0.14, "% HĐ dev đúng cả 7 trường quan trọng · cam = cấu hình đã chốt trước khi chạy test · s/HĐ, VRAM: Kaggle T4",
             fontsize=FS - 3, color=INK_2)  # fmt: skip
    _save(fig, "s06_sweeps")


def gd2_figures() -> None:
    """Hình GĐ2 từ CSV do `python -m src.eval.gd2` ghi (không chấm lại); bỏ qua nếu chưa có."""
    p = {n: config.REPORTS_DIR / f"gd2_{n}.csv" for n in ("screening_llm", "sweep_k", "sweep_quant")}
    if not all(f.exists() for f in p.values()):
        print("Chưa có reports/gd2_*.csv — chạy python -m src.eval.gd2 trước")
        return
    d = {n: pd.read_csv(f) for n, f in p.items()}
    fig_screening(d["screening_llm"])
    fig_sweeps(d["sweep_k"], d["sweep_quant"])


def main() -> None:
    gd2_figures()
    manifest = pd.read_csv(config.PROCESSED_DIR / "manifest.csv")
    feats = pd.read_csv(config.PROCESSED_DIR / "doc_features.csv")
    inv = manifest[manifest.dup_of.isna() & (manifest.doc_type == "invoice")]
    lc = labeled_counts()
    fig_funnel(manifest, int(lc.docs.sum()))
    fig_diversity(inv)
    fig_cleaning(feats)
    fig_splits(lc)
    print(lc.to_string(index=False))
    print(f"Đã ghi {len(list(OUT_DIR.glob('*.png')))} hình vào {OUT_DIR}")


if __name__ == "__main__":
    main()
