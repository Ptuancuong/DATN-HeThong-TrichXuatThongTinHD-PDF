from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from src import config
from src.labeling.store import (
    ITEM_COLUMNS,
    TAX_COLUMNS,
    fmt_amount,
    form_to_invoice,
    invoice_to_form,
    label_issues,
    load_label,
    prefill,
    save_label,
)
from src.normalize import parse_amount
from src.schema import Invoice

XML_LABELS = sorted((config.LABELS_DIR / "xml").glob("*.json"))


@pytest.mark.parametrize(
    "x, s",
    [
        (500092.0, "500.092"),
        (58333.0, "58.333"),
        (0.0, "0"),
        (82407.41, "82.407,41"),
        (0.116, "0,116"),
        (1.5, "1,5"),
        (-58333.0, "-58.333"),
        (None, ""),
        (float("nan"), ""),
    ],
)
def test_fmt_amount_roundtrip(x, s):
    assert fmt_amount(x) == s
    if s:
        assert parse_amount(s) == x


@pytest.mark.parametrize("path", XML_LABELS, ids=lambda p: p.stem)
def test_form_roundtrip_on_xml_labels(path):
    """Form không được làm méo nhãn thật: Invoice → form → Invoice phải giữ nguyên."""
    inv = Invoice.model_validate_json(path.read_text(encoding="utf-8"))
    back, errors = form_to_invoice(*invoice_to_form(inv))
    assert errors == []
    assert back == inv


def _form(header=None, items=None, taxes=None):
    return (
        header or {},
        pd.DataFrame(items or [], columns=list(ITEM_COLUMNS)),
        pd.DataFrame(taxes or [], columns=list(TAX_COLUMNS)),
    )


def test_form_parses_vietnamese_input():
    inv, errors = form_to_invoice(
        *_form(
            {
                "series": " C26MBE ",
                "issue_date": "Ngày 04 tháng 04 năm 2026",
                "seller_tax_code": "0 1 0 4 9 1 8 4 0 4 - 0 0 2",  # MST tách chữ số như text layer
                "total_payment": "540.100",
                "total_tax": "40.008",
                "total_before_tax": "500.092",
            },
            [{"name": "Bánh  Orion", "quantity": "2", "unit_price": "5.000", "amount": "10.000", "tax_rate": "8 %"}],
            [{"tax_rate": "8%", "taxable_amount": "500.092", "tax_amount": "40.008"}],
        )
    )
    assert errors == []
    assert inv.series == "C26MBE"
    assert inv.issue_date == date(2026, 4, 4)
    assert inv.seller_tax_code == "0104918404-002"
    assert inv.total_payment == 540100.0
    it = inv.items[0]
    assert (it.line_no, it.kind, it.name, it.amount, it.tax_rate) == (1, 1, "Bánh Orion", 10000.0, "8%")
    assert inv.tax_breakdown[0].tax_amount == 40008.0


def test_blank_rows_skipped_and_line_numbers_continue():
    _, items, taxes = _form(
        items=[
            {"line_no": "", "name": "A", "amount": "1"},
            {c: "" for c in ITEM_COLUMNS},
            {"line_no": "", "kind": "4", "name": "Ghi chú"},
            {"line_no": "", "name": "B", "amount": "2"},
        ],
        taxes=[{c: None for c in TAX_COLUMNS}],
    )
    inv, errors = form_to_invoice({}, items, taxes)
    assert errors == []
    assert [(it.line_no, it.kind, it.name) for it in inv.items] == [(1, 1, "A"), (None, 4, "Ghi chú"), (2, 1, "B")]
    assert inv.tax_breakdown == []


@pytest.mark.parametrize(
    "header, items, needle",
    [
        ({"total_payment": "abc"}, None, "total_payment"),
        ({"issue_date": "31/02/2026"}, None, "issue_date"),
        ({"seller_tax_code": "12345"}, None, "seller_tax_code"),
        ({}, [{"name": "A", "kind": "x"}], "tính chất"),
        ({}, [{"name": "A", "tax_rate": "tám"}], "thuế suất"),
    ],
)
def test_input_errors_reported(header, items, needle):
    inv, errors = form_to_invoice(*_form(header, items))
    assert inv is None
    assert any(needle in e for e in errors)


def test_prefill_only_fixed_buyer_and_seller_guess():
    inv, fields = prefill("0 1 0 4 9 1 8 4 0 4-002")
    assert inv.buyer_tax_code == config.BUYER_TAX_CODE and inv.buyer_name == config.BUYER_NAME
    assert inv.seller_tax_code == "0104918404-002"
    assert set(fields) == {"buyer_name", "buyer_tax_code", "currency", "seller_tax_code"}
    assert inv.series is None and inv.total_payment is None and inv.items == []
    assert "seller_tax_code" not in prefill(None)[1]


def test_label_issues_flags_inconsistent_totals_and_missing_critical():
    inv = Invoice(seller_tax_code="0104918404-002", total_before_tax=100.0, total_tax=8.0, total_payment=120.0)
    codes = {i.code for i in label_issues(inv)}
    assert "total_sum" in codes
    assert "missing_critical" in codes


@pytest.mark.parametrize("path", XML_LABELS, ids=lambda p: p.stem)
def test_xml_labels_pass_label_checks(path):
    """Nhãn XML (giá trị thật) không được bị công cụ báo lỗi, nếu không người gán sẽ bị báo nhầm."""
    inv = Invoice.model_validate_json(path.read_text(encoding="utf-8"))
    assert [i.message for i in label_issues(inv)] == []


def test_save_and_load_accumulate_time(tmp_path):
    inv, _ = prefill("0104918404-002")
    save_label("abc", inv, {"annotator": "sv", "split": "dev"}, label_dir=tmp_path, seconds=30)
    first = load_label("abc", tmp_path)[1]
    save_label("abc", inv, {"annotator": "sv", "split": "dev"}, label_dir=tmp_path, seconds=12.5)
    back, meta = load_label("abc", tmp_path)
    assert back == inv
    assert meta["seconds_spent"] == 42.5 and meta["n_saves"] == 2
    assert meta["created_at"] == first["created_at"] and meta["annotator"] == "sv"
    assert load_label("missing", tmp_path) is None


@pytest.mark.parametrize(
    "fields, expected",
    [
        (["items.tax_rate", "tax_breakdown", "total_before_tax"], ["items", "tax_breakdown", "total_before_tax"]),
        (["items.tax_rate", "items.amount"], ["items"]),
        (["không_có"], []),
        (None, []),
    ],
)
def test_derived_from_prelabel(fields, expected):
    from src.labeling.store import derived_from_prelabel

    assert derived_from_prelabel(fields) == expected


def test_backfill_derived_only_untouched(tmp_path):
    import json as _json

    from src.labeling.store import backfill_derived

    man, dr = tmp_path / "manual", tmp_path / "claude"
    man.mkdir(), dr.mkdir()
    for d, changed in (("a", []), ("b", ["total_tax"])):
        (man / f"{d}.meta.json").write_text(_json.dumps({"prelabel": "claude", "changed_from_prelabel": changed,
                                                         "derived_fields": []}), encoding="utf-8")  # fmt: skip
        (dr / f"{d}.meta.json").write_text(_json.dumps({"derived_fields": ["items.tax_rate", "total_tax"]}), encoding="utf-8")
    assert backfill_derived(man, dr, stamp="t") == ["a"]
    a = _json.loads((man / "a.meta.json").read_text(encoding="utf-8"))
    assert a["derived_fields"] == ["items", "total_tax"] and a["prelabel_derived_fields"] == ["items.tax_rate", "total_tax"]
    assert _json.loads((man / "b.meta.json").read_text(encoding="utf-8"))["derived_fields"] == []
    assert backfill_derived(man, dr, stamp="t") == []  # chạy lại không đổi gì
