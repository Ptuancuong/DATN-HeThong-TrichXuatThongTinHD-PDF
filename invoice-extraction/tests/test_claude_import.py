from __future__ import annotations

from datetime import date

from src.labeling.claude_import import build_invoice, import_batch
from src.labeling.store import changed_fields, load_label

# Ví dụ rút từ HĐ thật (KiotViet, số lượng in dạng "1,700")
REC = {
    "doc_id": "df78552134b5",
    "h": {"series": "C26MAH", "number": "260", "issue_date": "30/04/2026", "seller_tax_code": "2 8 0 3 1 1 4 8 3 3",
          "total_before_tax": 1836000, "total_tax": 147480, "total_payment": 1983480},
    "items": [[1, 1, "cá mú", None, 1.7, 580000, 986000, "8 %"], [2, 1, "Pepsi", None, 3, 10000, 30000, "10%"]],
    "tax": [["8%", 1806000, 144480], ["10%", 30000, 3000]],
    "notes": "x",
}


def test_build_invoice_normalizes():
    inv = build_invoice(REC)
    assert inv.issue_date == date(2026, 4, 30)
    assert inv.seller_tax_code == "2803114833"
    assert inv.currency == "VND"
    assert [(i.line_no, i.quantity, i.tax_rate) for i in inv.items] == [(1, 1.7, "8%"), (2, 3.0, "10%")]
    assert inv.tax_breakdown[1].tax_amount == 3000


def test_import_batch_writes_meta_and_reports_issues(tmp_path):
    out = import_batch([REC], label_dir=tmp_path)
    # Σ dòng (1.016.000) ≠ tiền trước thuế vì ví dụ chỉ lấy 2 dòng → phải được báo
    assert out[0][0] == "df78552134b5" and any(i.startswith("items_sum") for i in out[0][1])
    inv, meta = load_label("df78552134b5", tmp_path)
    assert meta["mode"] == "claude_prelabel" and meta["reviewed"] is False and meta["notes"] == "x"
    assert inv.number == "260"


def test_changed_fields():
    a = build_invoice(REC)
    b = a.model_copy(update={"number": "261", "items": a.items[:1]})
    assert changed_fields(a, b) == ["number", "items"]
    assert changed_fields(a, a) == []


def test_review_list_flags_issues_and_notes(tmp_path):
    from src.labeling.claude_import import review_list

    import_batch([REC, {**REC, "doc_id": "ok", "notes": "bình thường"}, {**REC, "doc_id": "note", "notes": "CẦN DUYỆT: x"}], label_dir=tmp_path)
    md = review_list(tmp_path)
    assert "Tổng nhãn nháp: 3" in md
    assert "| df78552134b5 |" in md and "| note |" in md  # có vi phạm items_sum / có ghi chú cần duyệt
