"""Test M4 (`src/methods/hybrid/`): định tuyến theo ràng buộc, hợp nhất luật + LLM, dòng hàng luôn từ LLM."""
from __future__ import annotations

from datetime import date

import pytest

from src import config
from src.methods.base import Document
from src.methods.hybrid import Hybrid, merge, route_issues
from src.schema import Invoice, LineItem, TaxBreakdown

# MST thật có checksum đúng (người mua cố định và một người bán trong dữ liệu)
SELLER = "0100109106"


def _inv(**kw) -> Invoice:
    base = dict(series="C26TAA", number="123", issue_date=date(2026, 1, 5), seller_tax_code=SELLER,
                buyer_tax_code=config.BUYER_TAX_CODE, total_before_tax=1_000_000, total_tax=80_000,
                total_payment=1_080_000)  # fmt: skip
    base.update(kw)
    return Invoice(**base)


class _Fixed:
    """Phương pháp giả trả về một Invoice cố định."""

    def __init__(self, inv: Invoice, name: str = "fake"):
        self.inv, self.name, self.calls = inv, name, 0

    def extract(self, doc):
        self.calls += 1
        return self.inv.model_copy(deep=True)


DOC = Document("x", config.PROJECT_DIR / "x.pdf")
LLM_ITEMS = [LineItem(line_no=1, kind=1, name="Giấy A4", quantity=10, unit_price=100_000, amount=1_000_000, tax_rate="8%")]


def test_route_issues_clean_invoice_passes():
    assert route_issues(_inv()) == []


@pytest.mark.parametrize(
    "kw, code",
    [
        ({"number": None}, "missing"),
        ({"total_payment": 1_090_000}, "total_sum"),
        ({"seller_tax_code": "0100109107"}, "tax_code_checksum"),  # sai chữ số kiểm tra
        ({"buyer_tax_code": "0100109106"}, "buyer_mismatch"),
    ],
)
def test_route_issues_flags(kw, code):
    assert code in {i.code for i in route_issues(_inv(**kw))}


def test_merge_replaces_whole_total_triple_and_fills_blanks():
    rule = _inv(total_payment=1_090_000, seller_name=None)
    llm = _inv(total_before_tax=1_010_000, total_tax=80_800, total_payment=1_090_800, seller_name="CÔNG TY A",
               number="999", items=LLM_ITEMS)  # fmt: skip
    out = merge(rule, llm, route_issues(rule))
    # bộ ba tổng tiền thay cả bộ (giữ a + b = c), tên trống được lấp
    assert (out.total_before_tax, out.total_tax, out.total_payment) == (1_010_000, 80_800, 1_090_800)
    assert out.seller_name == "CÔNG TY A"
    # trường không bị nêu và luật đã có giá trị → giữ của luật
    assert out.number == "123"
    assert out.items == LLM_ITEMS


def test_hybrid_rule_path_keeps_rule_header_but_takes_llm_items():
    rule = _Fixed(_inv(tax_breakdown=[TaxBreakdown(tax_rate="8%", taxable_amount=1_000_000, tax_amount=80_000)]))
    llm = _Fixed(_inv(number="999", items=LLM_ITEMS, tax_breakdown=[]))
    out = Hybrid(llm, rule=rule).extract(DOC)
    assert out.number == "123"  # header của luật
    assert out.items == LLM_ITEMS  # dòng hàng luôn từ LLM
    assert len(out.tax_breakdown) == 1  # luật có bảng thuế hợp lệ → giữ
    assert llm.calls == 1


def test_hybrid_llm_path_and_full_fallback():
    m = Hybrid(_Fixed(_inv(items=LLM_ITEMS)), rule=_Fixed(_inv(series=None)))
    out = m.extract(DOC)
    assert m.last_stats["route"] == "llm" and "missing" in m.last_stats["issues"]
    assert out.series == "C26TAA" and out.items == LLM_ITEMS

    # LLM để trống ngày và MST người mua → bản hợp nhất giữ ngày sai + MST người mua sai của luật (2 vi phạm),
    # còn LLM nguyên vẹn chỉ thiếu ngày (1 vi phạm) → dùng nguyên bản LLM
    bad_rule = _inv(issue_date=date(2019, 1, 1), buyer_tax_code=SELLER)
    llm_inv = _inv(issue_date=None, buyer_tax_code=None, items=LLM_ITEMS)
    m = Hybrid(_Fixed(llm_inv), rule=_Fixed(bad_rule))
    out = m.extract(DOC)
    assert m.last_stats["route"] == "llm_full"
    assert out.issue_date is None and out.buyer_tax_code is None
