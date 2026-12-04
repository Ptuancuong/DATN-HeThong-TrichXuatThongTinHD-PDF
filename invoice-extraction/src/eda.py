"""Thống kê mô tả bộ dữ liệu từ manifest → reports/eda.md (số liệu cho Chương 3).

Chạy sau build_manifest:  python -m src.eda
"""
from __future__ import annotations

import pandas as pd

from src import config


def md_table(df: pd.DataFrame) -> str:
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join("" if pd.isna(v) else str(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines)


def counts(series: pd.Series, name: str, top: int | None = None) -> pd.DataFrame:
    vc = series.value_counts(dropna=False)
    if top:
        vc = vc.head(top)
    out = vc.rename_axis(name).reset_index(name="số lượng")
    out["tỉ lệ"] = (out["số lượng"] / len(series) * 100).round(1).astype(str) + "%"
    return out


def build_report(manifest: pd.DataFrame) -> str:
    unique = manifest[manifest.dup_of.isna()]
    inv = unique[unique.doc_type == "invoice"].copy()
    inv["seller"] = inv.seller_tax_code_guess.fillna("(không xác định)")

    per_seller = inv.groupby("seller").agg(n=("doc_id", "size"), platform=("platform", "first"))
    per_seller = per_seller.sort_values("n", ascending=False)
    per_platform = inv.groupby("platform").agg(n=("doc_id", "size"), sellers=("seller", "nunique"))
    per_platform = per_platform.sort_values("n", ascending=False).reset_index()
    per_platform.columns = ["nền tảng", "số hóa đơn", "số người bán"]
    top10_share = per_seller.n.head(10).sum() / len(inv) * 100

    labeled = inv[inv.has_xml_label]
    sections = [
        "# Thống kê bộ dữ liệu hóa đơn đầu vào",
        f"- Tổng số file PDF (kể cả trong ZIP): **{len(manifest)}**",
        f"- Sau khi loại trùng (md5 + trùng nội dung qua XML): **{len(unique)}**",
        f"- Hóa đơn hợp lệ để thực nghiệm: **{len(inv)}**",
        "",
        "## Loại tài liệu (đã loại trùng)",
        md_table(counts(unique.doc_type, "loại")),
        "",
        "## Hóa đơn theo năm",
        md_table(counts(inv.year_folder.astype("Int64"), "năm").sort_values("năm")),
        "",
        "## Số trang",
        md_table(counts(inv.n_pages.astype("Int64"), "số trang").sort_values("số trang")),
        "",
        "## Nền tảng HĐĐT phát hành",
        "`self:<site>` = doanh nghiệp tự vận hành cổng tra cứu (layout riêng).",
        "",
        md_table(per_platform),
        "",
        "## Người bán (MST ước lượng bằng heuristic)",
        f"- Số người bán khác nhau: **{inv.seller.nunique()}**",
        f"- Người bán chỉ có 1 hóa đơn: **{int((per_seller.n == 1).sum())}**",
        f"- Top 10 người bán chiếm **{top10_share:.1f}%** số hóa đơn (phân bố đuôi dài)",
        "",
        md_table(per_seller.head(10).reset_index().rename(columns={"seller": "MST", "n": "số hóa đơn", "platform": "nền tảng"})),
        "",
        "## Phần mềm sinh PDF (producer)",
        md_table(counts(inv.producer.fillna("(trống)").str.slice(0, 40), "producer", top=12)),
        "",
        "## Nhãn sẵn có từ XML TT78",
        f"- Hóa đơn có XML ghép được: **{len(labeled)}** / {len(inv)} "
        f"(thuộc {labeled.seller.nunique()} người bán)",
    ]
    return "\n".join(sections) + "\n"


def main() -> None:
    manifest = pd.read_csv(config.PROCESSED_DIR / "manifest.csv")
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out = config.REPORTS_DIR / "eda.md"
    out.write_text(build_report(manifest), encoding="utf-8")
    print(f"Đã ghi {out}")


if __name__ == "__main__":
    main()
