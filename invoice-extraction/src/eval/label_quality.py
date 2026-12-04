"""Chất lượng nhãn: nháp Claude đúng tới đâu, người duyệt phải sửa bao nhiêu (đưa vào chương Dữ liệu của báo cáo).

Ba phép đo, đều dùng chung độ đo của `src/eval/metrics.py`:
  1. Gán mù: `labels/claude_check/` so với `labels/xml/` (bỏ CHECK_EXCLUDE vì Claude đã xem XML của HĐ đó).
  2. Nháp so với nhãn đã duyệt: `labels/claude/` so với `labels/manual/` trên các HĐ người dùng đã lưu,
     kèm thống kê `changed_from_prelabel` (trường bị sửa) và thời gian duyệt trong `.meta.json`.
  3. Giá trị nháp không tìm thấy trong text layer (thường là trường suy ra) → gợi ý chỗ cần nhìn kỹ khi duyệt.
  4. Thống kê bộ nhãn chuẩn theo tập (dòng hàng, tính chất dòng, số thuế suất) cho chương Dữ liệu.

Chạy:  python -m src.eval.label_quality
Đầu ra: reports/label_quality.md
"""
from __future__ import annotations

import json
from collections import Counter

import pandas as pd

from src import config
from src.eda import md_table
from src.eval.metrics import LABEL_DIRS, evaluate, field_table_md, load_dir, load_splits, load_texts, summary_table
from src.split import INVALID_DOCS

CHECK_DIR = config.LABELS_DIR / "claude_check"
CHECK_EXCLUDE = {"1bb09e65b7c9"}  # Claude đã xem XML của HĐ này trước khi gán mù


def blind_check() -> tuple[str, int]:
    xml = load_dir(LABEL_DIRS["xml"])
    chk = {d: inv for d, inv in load_dir(CHECK_DIR).items() if d not in CHECK_EXCLUDE and d in xml}
    if not chk:
        return "Chưa có HĐ gán mù.", 0
    res = evaluate(chk, {d: xml[d] for d in chk})
    ids = list(chk)
    body = "\n".join([md_table(summary_table(res, {"gán mù vs XML": ids})), "", md_table(field_table_md(res, ids))])
    return body, len(chk)


def review_stats() -> str:
    manual, drafts = load_dir(LABEL_DIRS["manual"]), load_dir(LABEL_DIRS["claude"])
    ids = [d for d in manual if d in drafts]
    if not ids:
        return "Chưa có HĐ nào được duyệt (`data/labels/manual/` trống)."
    splits = load_splits().set_index("doc_id").split
    groups = {"tất cả": ids} | {s: [d for d in ids if splits.get(d) == s] for s in ("test_unseen", "test_seen", "dev")}
    groups = {g: v for g, v in groups.items() if v}
    res = evaluate({d: drafts[d] for d in ids}, {d: manual[d] for d in ids})

    changed, secs, untouched = Counter(), [], 0
    for d in ids:
        meta = json.loads((LABEL_DIRS["manual"] / f"{d}.meta.json").read_text(encoding="utf-8"))
        fields = meta.get("changed_from_prelabel", [])
        changed.update(fields)
        untouched += not fields
        secs.append(meta.get("seconds_spent", 0.0))
    s = pd.Series(secs)
    ch = pd.DataFrame(
        [{"trường": f, "số HĐ bị sửa": n, "tỉ lệ": f"{n / len(ids):.1%}"} for f, n in changed.most_common()]
    )
    lines = [
        f"Đã duyệt **{len(ids)}** HĐ; giữ nguyên nháp (không sửa trường nào): **{untouched}** ({untouched / len(ids):.1%}).",
        f"Thời gian duyệt mỗi HĐ: trung vị {s.median():.0f} s, trung bình {s.mean():.0f} s, tổng {s.sum() / 3600:.1f} giờ.",
        "",
        "### Độ chính xác của nháp (nhãn đã duyệt làm chuẩn)",
        "",
        md_table(summary_table(res, groups)),
        "",
        md_table(field_table_md(res, ids)),
        "",
        "### Trường người duyệt đã sửa (`changed_from_prelabel`)",
        "",
        md_table(ch) if len(ch) else "Không có.",
    ]
    return "\n".join(lines)


def unsupported_drafts() -> pd.DataFrame:
    splits = load_splits()
    wanted = set(splits[splits.label_source == "manual"].doc_id) - set(INVALID_DOCS)
    drafts = {d: inv for d, inv in load_dir(LABEL_DIRS["claude"]).items() if d in wanted}
    res = evaluate(drafts, drafts, load_texts(drafts))
    f = res.fields[res.fields.supported == False]  # noqa: E712 (cột object có None)
    return f[["doc_id", "field", "pred"]].rename(columns={"pred": "giá trị nháp"}).reset_index(drop=True)


KIND_NAMES = {1: "hàng hóa/dịch vụ", 2: "khuyến mại", 3: "chiết khấu", 4: "ghi chú", None: "(trống)"}


def label_stats() -> str:
    """Thống kê bộ nhãn chuẩn (XML + đã duyệt) theo tập: số HĐ, dòng hàng, tính chất dòng, số thuế suất."""
    from src.eval.metrics import load_ground_truth

    gts, source = load_ground_truth(allow_draft=False)
    if not gts:
        return "Chưa có nhãn."
    split_of = load_splits().set_index("doc_id").split
    rows = []
    for d, inv in gts.items():
        rates = [r for r in inv.tax_breakdown if (r.taxable_amount or 0) or (r.tax_amount or 0)]  # bỏ dòng toàn 0 như khi chấm
        rows.append({"doc_id": d, "split": split_of.get(d), "source": source[d], "n_items": len(inv.items),
                     "n_rates": len(rates), "kinds": [it.kind for it in inv.items]})  # fmt: skip
    df = pd.DataFrame(rows)
    by = []
    for name, g in [("tất cả", df), *[(s, df[df.split == s]) for s in ("dev", "test_seen", "test_unseen")]]:
        if g.empty:
            continue
        kinds = Counter(k for ks in g.kinds for k in ks)
        by.append({
            "tập": name, "số HĐ": len(g), "nhãn XML": int((g.source == "xml").sum()), "nhãn duyệt": int((g.source == "manual").sum()),
            "dòng hàng": int(g.n_items.sum()), "dòng/HĐ trung vị": f"{g.n_items.median():.0f}", "dòng/HĐ max": int(g.n_items.max()),
            **{f"dòng {KIND_NAMES[k]}": kinds.get(k, 0) for k in (1, 2, 3, 4)},
            "HĐ 1 thuế suất": int((g.n_rates == 1).sum()), "HĐ ≥ 2 thuế suất": int((g.n_rates >= 2).sum()),
        })  # fmt: skip
    return md_table(pd.DataFrame(by))


def build_report() -> str:
    blind, n_blind = blind_check()
    uns = unsupported_drafts()
    return "\n".join([
        "# Chất lượng nhãn",
        "",
        "Sinh bởi `python -m src.eval.label_quality`. Nháp do Claude (claude-opus-5-5) gán từ text layer PyMuPDF "
        "(+ ảnh trang khi bảng khó đọc); người dùng duyệt trong `app/label_tool.py`. Quy ước so sánh như `src/eval/metrics.py`.",
        "",
        f"## 1. Gán mù trên HĐ có nhãn XML ({n_blind} HĐ)",
        "",
        f"Bỏ {', '.join(sorted(CHECK_EXCLUDE))} (Claude đã xem XML trước khi gán).",
        "",
        blind,
        "",
        "## 2. Nháp so với nhãn đã duyệt",
        "",
        review_stats(),
        "",
        "## 3. Giá trị nháp không tìm thấy trong text layer",
        "",
        f"{len(uns)} giá trị — phần lớn là trường suy ra (tiền trước thuế/thuế không in, vé máy bay, khách sạn mẫu TT32). "
        "Khi duyệt nên đối chiếu kỹ các giá trị này với ảnh.",
        "",
        md_table(uns) if len(uns) else "Không có.",
        "",
        "## 4. Thống kê bộ nhãn chuẩn (XML + đã duyệt)",
        "",
        "Số thuế suất đếm trên bảng tổng hợp thuế sau khi bỏ dòng toàn 0 (như khi chấm).",
        "",
        label_stats(),
        "",
    ])  # fmt: skip


def main() -> None:
    out = config.REPORTS_DIR / "label_quality.md"
    out.write_text(build_report(), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
