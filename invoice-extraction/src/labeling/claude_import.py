"""Nhập nhãn nháp do Claude gán (đọc text layer/ảnh PDF) vào đúng template `Invoice`.

Claude ghi nhãn theo lô ở dạng gọn (file JSON, mỗi phần tử một hóa đơn):
  {"doc_id": "...", "h": {<trường header của Invoice>}, "items": [[line_no, kind, name, unit, quantity,
   unit_price, amount, tax_rate], ...], "tax": [[tax_rate, taxable_amount, tax_amount], ...],
   "derived": [<trường suy ra>], "notes": "..."}
Module dựng `Invoice` (chuẩn hóa MST/thuế suất/ngày qua `src/normalize.py`), kiểm tra ràng buộc kế toán,
rồi ghi như nhãn tay: <doc_id>.json + <doc_id>.meta.json (annotator = tên model, cần người duyệt).

Nhãn Claude là **nháp**: app gán nhãn nạp nó làm giá trị ban đầu, người duyệt sửa rồi lưu sang labels/manual/.

Chạy:  python -m src.labeling.claude_import <batch.json> [--check]
  --check  gán mù HĐ đã có nhãn XML → data/labels/claude_check/ (đo độ chính xác của Claude)
       python -m src.labeling.claude_import --review   → reports/labeling_review.md (HĐ cần duyệt kỹ)
Đầu ra mặc định: data/labels/claude/
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from src import config
from src.labeling.store import label_issues, save_label
from src.normalize import normalize_tax_code, normalize_tax_rate, parse_date
from src.schema import Invoice, LineItem, TaxBreakdown

CLAUDE_DIR = config.LABELS_DIR / "claude"
CLAUDE_CHECK_DIR = config.LABELS_DIR / "claude_check"
MODEL = "claude-opus-5-5"


def build_invoice(rec: dict) -> Invoice:
    h = dict(rec.get("h", {}))
    for f in ("seller_tax_code", "buyer_tax_code"):
        if h.get(f):
            h[f] = normalize_tax_code(str(h[f]))
    if h.get("issue_date"):
        h["issue_date"] = parse_date(str(h["issue_date"]))
    h.setdefault("currency", "VND")
    items = [
        LineItem(
            line_no=r[0], kind=r[1], name=r[2], unit=r[3], quantity=r[4], unit_price=r[5], amount=r[6],
            tax_rate=normalize_tax_rate(r[7]) if r[7] is not None else None,
        )  # fmt: skip
        for r in rec.get("items", [])
    ]
    taxes = [
        TaxBreakdown(tax_rate=normalize_tax_rate(r[0]) if r[0] is not None else None, taxable_amount=r[1], tax_amount=r[2])
        for r in rec.get("tax", [])
    ]
    return Invoice(**h, items=items, tax_breakdown=taxes)


def import_batch(records: list[dict], label_dir: Path = CLAUDE_DIR) -> list[tuple[str, list[str]]]:
    """Ghi từng hóa đơn; trả về [(doc_id, danh sách vi phạm ràng buộc)] để Claude xem lại."""
    out = []
    for rec in records:
        inv = build_invoice(rec)
        issues = label_issues(inv)
        save_label(
            rec["doc_id"],
            inv,
            {
                "annotator": MODEL,
                "mode": "claude_prelabel",
                "source": "text layer PyMuPDF (+ ảnh trang khi bảng khó đọc)",
                "derived_fields": rec.get("derived", []),
                "issues": [f"{i.code}: {i.message}" for i in issues],
                "notes": rec.get("notes", ""),
                "reviewed": False,
            },
            label_dir=label_dir,
        )
        out.append((rec["doc_id"], [f"{i.code}: {i.message}" for i in issues]))
    return out


def review_list(label_dir: Path = CLAUDE_DIR, skip: set[str] = frozenset()) -> str:
    """Danh sách HĐ nên duyệt kỹ trước: vi phạm ràng buộc hoặc ghi chú 'CẦN DUYỆT' của Claude (markdown).

    `skip`: doc_id đã bị loại khỏi tập (không cần duyệt).
    """
    rows = []
    for p in sorted(label_dir.glob("*.meta.json")):
        meta = json.loads(p.read_text(encoding="utf-8"))
        if meta["doc_id"] in skip:
            continue
        notes = meta.get("notes", "")
        if meta.get("issues") or "CẦN DUYỆT" in notes:
            rows.append(f"| {meta['doc_id']} | {'<br>'.join(meta.get('issues', [])) or '—'} | {notes} |")
    n = sum(1 for p in label_dir.glob("*.json") if not p.name.endswith(".meta.json") and p.stem not in skip)
    return "\n".join([
        "# Nhãn nháp Claude: HĐ cần duyệt kỹ",
        "",
        f"Sinh bởi `python -m src.labeling.claude_import --review`. Tổng nhãn nháp: {n}; cần duyệt kỹ: {len(rows)}.",
        "Các HĐ còn lại vẫn cần người duyệt lướt trong app trước khi lưu sang `labels/manual/`.",
        "",
        "| doc_id | Vi phạm ràng buộc | Ghi chú của Claude |",
        "|---|---|---|",
        *rows,
        "",
    ])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("batch", type=Path, nargs="?")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--review", action="store_true", help="ghi reports/labeling_review.md")
    args = ap.parse_args()
    if args.review:
        out = config.REPORTS_DIR / "labeling_review.md"
        from src.split import INVALID_DOCS

        out.write_text(review_list(skip=set(INVALID_DOCS)), encoding="utf-8")
        print(out)
        return
    records = json.loads(args.batch.read_text(encoding="utf-8"))
    for doc_id, issues in import_batch(records, CLAUDE_CHECK_DIR if args.check else CLAUDE_DIR):
        print(doc_id, "OK" if not issues else "; ".join(issues))


if __name__ == "__main__":
    main()
