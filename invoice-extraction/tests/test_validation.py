import pytest

from src.schema import Invoice, LineItem, TaxBreakdown
from src.validation.rules import check_invoice, is_valid_tax_code


@pytest.mark.parametrize(
    "mst, valid",
    [
        ("0102775246", True),
        ("0107742477", True),
        ("0100109106", True),
        ("0104918404-002", True),
        ("0102775247", False),
        ("010277524", False),
        (None, False),
    ],
)
def test_tax_code_checksum(mst, valid):
    assert is_valid_tax_code(mst) is valid


def make_invoice(**overrides) -> Invoice:
    data = dict(
        seller_tax_code="0107742477",
        buyer_tax_code="0102775246",
        total_before_tax=952000,
        total_tax=76160,
        total_payment=1028160,
        tax_breakdown=[TaxBreakdown(tax_rate="8%", taxable_amount=952000, tax_amount=76160)],
        items=[
            LineItem(line_no=1, kind=1, quantity=2, unit_price=400000, amount=800000, tax_rate="8%"),
            LineItem(line_no=2, kind=1, quantity=1, unit_price=152000, amount=152000, tax_rate="8%"),
        ],
    )
    data.update(overrides)
    return Invoice(**data)


def codes(inv: Invoice) -> set[str]:
    return {i.code for i in check_invoice(inv, expected_buyer_tax_code="0102775246")}


def test_consistent_invoice_has_no_issue():
    assert codes(make_invoice()) == set()


def test_total_mismatch():
    assert "total_sum" in codes(make_invoice(total_payment=1028000))


def test_items_sum_mismatch():
    assert "items_sum" in codes(make_invoice(total_before_tax=900000, total_payment=976160))


def test_tax_rate_product():
    bad = [TaxBreakdown(tax_rate="10%", taxable_amount=952000, tax_amount=76160)]
    assert "tax_rate_product" in codes(make_invoice(tax_breakdown=bad))


def test_line_product():
    items = [
        LineItem(line_no=1, kind=1, quantity=3, unit_price=400000, amount=800000),
        LineItem(line_no=2, kind=1, quantity=1, unit_price=152000, amount=152000),
    ]
    assert "line_product" in codes(make_invoice(items=items))


def test_trade_discount_line_is_subtracted():
    items = [
        LineItem(line_no=1, kind=1, quantity=1, unit_price=1000000, amount=1000000),
        LineItem(line_no=2, kind=3, name="Chiết khấu", amount=48000),
    ]
    assert "items_sum" not in codes(make_invoice(items=items))


def test_per_line_discount_column_uses_total_discount():
    # HĐ SVN (M-Invoice): chiết khấu in theo cột từng dòng, Σ thành tiền 683.000 − tổng CK 50.000 = 633.000
    items = [LineItem(line_no=1, kind=1, quantity=1, unit_price=683000, amount=683000)]
    inv = make_invoice(items=items, total_before_tax=633000, total_tax=50640, total_payment=683640, total_discount=50000,
                       tax_breakdown=[TaxBreakdown(tax_rate="8%", taxable_amount=633000, tax_amount=50640)])
    assert "items_sum" not in codes(inv)
    assert "items_sum" in codes(inv.model_copy(update={"total_discount": None}))


def test_bad_tax_code_and_buyer():
    found = codes(make_invoice(seller_tax_code="0107742478", buyer_tax_code="0107742477"))
    assert {"tax_code_checksum", "buyer_mismatch"} <= found
