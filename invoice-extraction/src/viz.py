"""Biểu đồ trực quan hóa dữ liệu và sơ đồ luồng xử lý (hình cho báo cáo / Chương 3).

Chạy sau build_manifest và profiling:  python -m src.viz
Đầu ra: reports/figures/*.png (200 dpi, nền trắng để in)
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

from src import config  # noqa: E402
from src.profiling import FIELD_LABELS, QUALITY_LABELS, dedup_funnel  # noqa: E402

FIG_DIR = config.REPORTS_DIR / "figures"

# Bảng màu tham chiếu (dataviz skill): một màu nhấn, chữ/lưới dùng tông xám
INK = "#0b0b0b"
INK_2 = "#52514e"
INK_3 = "#8a8983"
GRID = "#e5e4e0"
BLUE = "#2a78d6"
CATEGORICAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]  # thứ tự cố định, đã kiểm CVD cho cặp kề nhau
BLUES = ["#f4f8fe", "#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]

plt.rcParams.update(
    {
        "font.family": ["Segoe UI", "DejaVu Sans"],
        "font.size": 10,
        "axes.edgecolor": GRID,
        "axes.labelcolor": INK_2,
        "axes.titlecolor": INK,
        "axes.titlesize": 12,
        "axes.titleweight": "semibold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": INK_2,
        "ytick.color": INK_2,
        "figure.facecolor": "white",
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
    }
)


def _save(fig: plt.Figure, name: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{name}.png")
    plt.close(fig)


def _hbar(ax: plt.Axes, labels: list[str], values: list[float], fmt: str = "{:,.0f}", color: str = BLUE) -> None:
    """Thanh ngang, giá trị ghi ở đầu thanh, nhãn trên cùng là phần tử đầu danh sách."""
    y = range(len(labels))[::-1]
    ax.barh(list(y), values, height=0.6, color=color, zorder=2)
    ax.set_yticks(list(y), labels)
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", length=0)
    vmax = max(values) if values else 1
    for yi, v in zip(y, values):
        ax.text(v + vmax * 0.01, yi, fmt.format(v), va="center", fontsize=9, color=INK)
    ax.set_xlim(0, vmax * 1.12)


def fig_funnel(manifest: pd.DataFrame) -> None:
    f = dedup_funnel(manifest)
    unique = manifest[manifest.dup_of.isna()]
    dropped = unique[unique.doc_type != "invoice"].doc_type.value_counts()
    fig, ax = plt.subplots(figsize=(7.5, 2.8))
    _hbar(ax, list(f["bước"]), list(f["số tài liệu"]))
    ax.set_title("Phễu làm sạch: từ file PDF gốc tới hóa đơn dùng được")
    ax.set_xlabel("số tài liệu")
    note = "Bị loại ở bước cuối: " + ", ".join(f"{k} {v}" for k, v in dropped.items())
    fig.text(0.0, -0.1, note, fontsize=8.5, color=INK_2)
    _save(fig, "01_funnel")


def fig_year_pages_chars(inv: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.2), gridspec_kw={"width_ratios": [1.3, 0.8, 1.5]})
    years = inv.year_folder.astype(int).value_counts().sort_index()
    axes[0].bar(years.index.astype(str), years.values, width=0.6, color=BLUE, zorder=2)
    for x, v in zip(years.index.astype(str), years.values):
        axes[0].text(x, v + 2, str(v), ha="center", fontsize=9, color=INK)
    axes[0].set_title("Số hóa đơn theo năm")
    pages = inv.n_pages.astype(int).value_counts().sort_index()
    axes[1].bar(pages.index.astype(str), pages.values, width=0.6, color=BLUE, zorder=2)
    for x, v in zip(pages.index.astype(str), pages.values):
        axes[1].text(x, v + 4, f"{v / len(inv):.0%}", ha="center", fontsize=9, color=INK)
    axes[1].set_title("Số trang / hóa đơn")
    axes[2].hist(inv.n_chars, bins=30, color=BLUE, zorder=2, edgecolor="white", linewidth=1)
    med = inv.n_chars.median()
    axes[2].axvline(med, color=INK_2, linewidth=1, zorder=3)
    axes[2].text(med, axes[2].get_ylim()[1] * 0.92, f"  trung vị {med:,.0f}", fontsize=9, color=INK_2)
    axes[2].set_title("Độ dài text layer (ký tự)")
    for ax in axes[:2]:
        ax.grid(axis="x", visible=False)
    fig.tight_layout()
    _save(fig, "02_year_pages_chars")


def fig_platform(inv: pd.DataFrame, top: int = 12) -> None:
    per = inv.groupby("platform").agg(n=("doc_id", "size"), sellers=("seller_tax_code_guess", "nunique"))
    per = per.sort_values("n", ascending=False)
    head, tail = per.head(top), per.iloc[top:]
    labels = [f"{p}  ({s} người bán)" for p, s in zip(head.index, head.sellers)]
    labels.append(f"{len(tail)} nền tảng khác  ({int(tail.sellers.sum())} người bán)")
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    _hbar(ax, labels, [*head.n, tail.n.sum()])
    ax.set_title("Số hóa đơn theo nền tảng HĐĐT phát hành")
    ax.set_xlabel("số hóa đơn  (self:… = doanh nghiệp tự vận hành cổng tra cứu)")
    _save(fig, "03_platform")


def fig_seller_pareto(inv: pd.DataFrame) -> None:
    counts = inv.seller_tax_code_guess.fillna("?").value_counts().values
    cum = counts.cumsum() / counts.sum() * 100
    rank = range(1, len(counts) + 1)
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.4), gridspec_kw={"width_ratios": [1.4, 1]})
    axes[0].plot(rank, cum, color=BLUE, linewidth=2, zorder=2)
    for k in (1, 10):
        axes[0].plot(k, cum[k - 1], "o", color=BLUE, markersize=6, markeredgecolor="white", markeredgewidth=2, zorder=3)
        axes[0].annotate(f"top {k}: {cum[k - 1]:.1f}%", (k, cum[k - 1]), xytext=(10, -14), textcoords="offset points",
                         fontsize=9, color=INK)
    axes[0].set_ylim(0, 102)
    axes[0].set_xlabel("người bán (xếp theo số hóa đơn giảm dần)")
    axes[0].set_ylabel("% hóa đơn tích lũy")
    axes[0].set_title(f"Phân bố đuôi dài: {len(counts)} người bán")
    buckets = pd.cut(pd.Series(counts), [0, 1, 2, 5, 10, 1000], labels=["1", "2", "3–5", "6–10", ">10"])
    vc = buckets.value_counts().sort_index()
    axes[1].bar(vc.index.astype(str), vc.values, width=0.6, color=BLUE, zorder=2)
    for x, v in zip(vc.index.astype(str), vc.values):
        axes[1].text(x, v + 1, str(v), ha="center", fontsize=9, color=INK)
    axes[1].set_xlabel("số hóa đơn của một người bán")
    axes[1].set_title("Số người bán theo số hóa đơn")
    axes[1].grid(axis="x", visible=False)
    fig.tight_layout()
    _save(fig, "04_seller_longtail")


def fig_text_quality(feats: pd.DataFrame) -> None:
    rows = sorted(((QUALITY_LABELS[c], int(feats[c].sum())) for c in QUALITY_LABELS), key=lambda r: -r[1])
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    _hbar(ax, [r[0] for r in rows], [r[1] for r in rows], fmt="{:,.0f} HĐ")
    ax.set_title(f"Lỗi ký tự trong text layer thô ({len(feats)} hóa đơn)")
    ax.set_xlabel("số hóa đơn có lỗi  (đều được xử lý bởi clean_text / normalize_tax_code)")
    _save(fig, "05_text_quality")


def fig_missing(feats: pd.DataFrame) -> None:
    n = len(feats)
    rates = {label: 100 - feats[f"has_{f}"].mean() * 100 for f, label in FIELD_LABELS.items()}
    rows = sorted(rates.items(), key=lambda r: -r[1])
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    _hbar(ax, [r[0] for r in rows], [r[1] for r in rows], fmt="{:.1f}%")
    ax.set_title(f"Tỉ lệ trường không xuất hiện trong text ({n} hóa đơn)")
    ax.set_xlabel("% hóa đơn")
    _save(fig, "06_missing_fields")


def fig_missing_heatmap(feats: pd.DataFrame) -> None:
    fields = [f for f in FIELD_LABELS if (feats[f"has_{f}"] == 0).any()]
    order = feats.platform_group.value_counts().index
    mat = pd.DataFrame(
        {g: [100 - feats.loc[feats.platform_group == g, f"has_{f}"].mean() * 100 for f in fields] for g in order},
        index=[FIELD_LABELS[f] for f in fields],
    )
    mat = mat.loc[mat.max(axis=1).sort_values(ascending=False).index]
    from matplotlib.colors import LinearSegmentedColormap

    cmap = LinearSegmentedColormap.from_list("blues", BLUES)
    fig, ax = plt.subplots(figsize=(9, 5))
    im = ax.imshow(mat.values, cmap=cmap, vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(order)), [f"{g} (n={(feats.platform_group == g).sum()})" for g in order], fontsize=8.5,
                  rotation=35, ha="right", rotation_mode="anchor")
    ax.set_yticks(range(len(mat)), mat.index)
    ax.grid(False)
    ax.tick_params(length=0)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat.values[i, j]
            if v >= 0.5:
                ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=8, color="white" if v > 55 else INK)
    for s in ax.spines.values():
        s.set_visible(False)
    cbar = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    cbar.set_label("% hóa đơn thiếu", color=INK_2)
    cbar.outline.set_visible(False)
    ax.set_title("Thiếu trường theo nền tảng: thiếu tập trung theo mẫu, không ngẫu nhiên")
    _save(fig, "07_missing_by_platform")


def fig_series_kind(feats: pd.DataFrame) -> None:
    kind = feats.series_kind.map({"T": "TT78 – T (đăng ký với CQT)", "M": "TT78 – M (máy tính tiền)"})
    kind = kind.fillna(feats.series_kind.map(lambda k: f"TT78 – {k}" if isinstance(k, str) else None))
    kind = kind.where(feats.series_legacy == 0, "TT32 (ký hiệu cũ, vd. UR/22E)").fillna("không tách được")
    tab = pd.crosstab(feats.year_folder.astype(int), kind)
    cols = [c for c in ["TT78 – T (đăng ký với CQT)", "TT78 – M (máy tính tiền)", "TT32 (ký hiệu cũ, vd. UR/22E)"]
            if c in tab] + [c for c in tab if c not in ("TT78 – T (đăng ký với CQT)", "TT78 – M (máy tính tiền)",
                                                         "TT32 (ký hiệu cũ, vd. UR/22E)")]
    tab = tab[cols]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    bottom = pd.Series(0, index=tab.index)
    for i, c in enumerate(cols):
        # Nhóm "không tách được" dùng xám, không lặp lại màu phân loại
        color = INK_3 if c == "không tách được" else CATEGORICAL[i]
        ax.bar(tab.index.astype(str), tab[c], bottom=bottom, width=0.6, color=color, label=c,
               edgecolor="white", linewidth=2, zorder=2)
        bottom += tab[c]
    ax.legend(frameon=False, fontsize=8.5, loc="upper left", bbox_to_anchor=(1.01, 1))
    ax.set_title("Loại ký hiệu hóa đơn theo năm")
    ax.set_ylabel("số hóa đơn")
    ax.grid(axis="x", visible=False)
    _save(fig, "08_series_kind_by_year")


# ---------------------------------------------------------------- sơ đồ luồng

def _box(ax, x, y, w, h, text, fill="#eef4fc", edge=BLUE, size=9, bold=False):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.008,rounding_size=0.012",
                                facecolor=fill, edgecolor=edge, linewidth=1.2))
    ax.text(x, y, text, ha="center", va="center", fontsize=size, color=INK, weight="semibold" if bold else "normal",
            linespacing=1.35)


def _arrow(ax, p, q, text=None, color=INK_2, dashed=False):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=11, color=color, linewidth=1.1,
                                 linestyle="--" if dashed else "-", shrinkA=0, shrinkB=0))
    if text:
        ax.text((p[0] + q[0]) / 2 + 0.01, (p[1] + q[1]) / 2, text, fontsize=8, color=INK_2, va="center")


def fig_flowchart(manifest: pd.DataFrame, feats: pd.DataFrame) -> None:
    unique = manifest[manifest.dup_of.isna()]
    n_all, n_unique, n_inv = len(manifest), len(unique), len(feats)
    n_drop = n_unique - n_inv
    n_labels = int(feats.has_xml_label.sum())

    fig, ax = plt.subplots(figsize=(9, 12.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    X, W, H = 0.42, 0.46, 0.052
    OUT_X, OUT_W = 0.84, 0.28
    steps = [
        (f"Dữ liệu gốc: thư mục năm/tháng 2022–2026\n{n_all} PDF (kể cả trong ZIP) + XML TT78", "", None),
        ("1. Giải nén ZIP, quét đệ quy PDF / XML", "build_manifest", "data/extracted/"),
        ("2. Đọc PDF bằng PyMuPDF\ntext layer (theo thứ tự đọc) + bbox + metadata", "pdf_text", None),
        (f"3. Loại trùng: MD5 file → trùng nội dung (ghép XML)\n{n_all} → {n_unique} tài liệu", "build_manifest",
         "manifest.csv\n(cột dup_of)"),
        (f"4. Phân loại tài liệu\nhóa đơn / scan / mã hóa / thông báo sai sót / biên bản", "doc_info", None),
        ("5. Làm sạch text: NFC, bỏ soft hyphen & ký tự vô hình,\ngộp khoảng trắng, ngắt trang \\f", "normalize",
         "text/<doc_id>.txt"),
        ("6. Nhận diện nền tảng HĐĐT + MST người bán\n(MST tách chữ số, checksum MST)", "doc_info", None),
        (f"7. Ghép PDF ↔ XML TT78 → nhãn JSON (schema Invoice)\nkiểm tra ràng buộc kế toán — {n_labels} HĐ có nhãn",
         "xml_tt78 · rules", "labels/xml/*.json"),
        ("8. Hồ sơ dữ liệu: lỗi ký tự, trường thiếu,\nmã hóa biến phân loại (one-hot)", "profiling",
         "doc_features.csv\npreprocessing.md"),
        ("9. Thống kê mô tả + trực quan hóa", "eda · viz", "eda.md\nfigures/*.png"),
        ("10. Chia tập theo người bán\ndev / test_seen / test_unseen", "(tuần 3)", "data/splits/"),
        ("11. Trích xuất: M1 rule · M2 LLM · M4 hybrid\n"
         "→ Invoice JSON → chuẩn hóa → đánh giá", "(tuần 4–8)", "reports/"),
    ]
    top, bottom = 0.965, 0.05
    ys = [top - i * (top - bottom) / (len(steps) - 1) for i in range(len(steps))]
    for i, ((text, module, out), y) in enumerate(zip(steps, ys)):
        planned = module.startswith("(")
        fill = "#f5f5f3" if planned else ("#ffffff" if i == 0 else "#eef4fc")
        edge = INK_3 if planned or i == 0 else BLUE
        _box(ax, X, y, W, H, text, fill=fill, edge=edge, size=8.6, bold=i == 0)
        if module:
            ax.text(X - W / 2 - 0.015, y, module, ha="right", va="center",
                    fontsize=7.8, color=INK_3, style="italic")
        if out and i != len(steps) - 1:
            _box(ax, OUT_X, y, OUT_W * 0.62, H * 0.82, out, fill="#fff7ec", edge="#eb6834", size=7.8)
            _arrow(ax, (X + W / 2, y), (OUT_X - OUT_W * 0.31, y), color="#eb6834", dashed=True)
        if i:
            _arrow(ax, (X, ys[i - 1] - H / 2), (X, y + H / 2), dashed=planned)
    # nhánh loại bỏ ở bước ④
    y4 = ys[4]
    _box(ax, OUT_X, y4, OUT_W * 0.62, H * 0.95,
         f"Loại {n_drop} tài liệu\nkhông phải hóa đơn\n→ còn {n_inv} hóa đơn", fill="#fdeeee", edge="#e34948", size=7.8)
    _arrow(ax, (X + W / 2, y4), (OUT_X - OUT_W * 0.31, y4), color="#e34948")
    # chú thích
    ax.text(0.0, 0.003, "Khung xanh: đã làm   ·   khung xám, mũi tên đứt: kế hoạch   ·   khung cam: file đầu ra "
            "(data/processed/, reports/)   ·   chữ nghiêng: module trong src/", fontsize=7.5, color=INK_2)
    ax.set_title("Sơ đồ luồng xử lý dữ liệu", fontsize=13)
    _save(fig, "00_flowchart")


def main() -> None:
    manifest = pd.read_csv(config.PROCESSED_DIR / "manifest.csv")
    feats = pd.read_csv(config.PROCESSED_DIR / "doc_features.csv")
    inv = manifest[manifest.dup_of.isna() & (manifest.doc_type == "invoice")]
    fig_flowchart(manifest, feats)
    fig_funnel(manifest)
    fig_year_pages_chars(inv)
    fig_platform(inv)
    fig_seller_pareto(inv)
    fig_text_quality(feats)
    fig_missing(feats)
    fig_missing_heatmap(feats)
    fig_series_kind(feats)
    print(f"Đã ghi {len(list(FIG_DIR.glob('*.png')))} hình vào {FIG_DIR}")


if __name__ == "__main__":
    main()
