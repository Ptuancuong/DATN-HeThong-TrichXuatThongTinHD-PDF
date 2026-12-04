"""Đọc XML hóa đơn điện tử theo định dạng TT78/2021 (thẻ gốc HDon) thành `Invoice`."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from src.normalize import clean_text, normalize_tax_code, normalize_tax_rate, parse_amount, parse_date
from src.schema import Invoice, LineItem, TaxBreakdown


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _child(el: ET.Element | None, name: str) -> ET.Element | None:
    if el is None:
        return None
    return next((c for c in el if _local(c.tag) == name), None)


def _children(el: ET.Element | None, name: str) -> list[ET.Element]:
    return [] if el is None else [c for c in el if _local(c.tag) == name]


def _text(el: ET.Element | None, *path: str) -> str | None:
    for name in path:
        el = _child(el, name)
    return clean_text(el.text) if el is not None and el.text else None


def _num(el: ET.Element | None, *path: str) -> float | None:
    # Số trong XML luôn dùng dấu chấm thập phân
    return parse_amount(_text(el, *path), decimal_sep=".")


def is_tt78_invoice(xml_bytes: bytes) -> bool:
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return False
    return _local(root.tag) == "HDon" and _child(root, "DLHDon") is not None


def parse_invoice_xml(xml_bytes: bytes) -> Invoice:
    root = ET.fromstring(xml_bytes)
    if _local(root.tag) != "HDon":
        raise ValueError(f"Không phải XML hóa đơn TT78 (thẻ gốc {_local(root.tag)})")
    data = _child(root, "DLHDon")
    general = _child(data, "TTChung")
    content = _child(data, "NDHDon")
    seller, buyer = _child(content, "NBan"), _child(content, "NMua")
    totals = _child(content, "TToan")

    items = [
        LineItem(
            line_no=int(v) if (v := _text(it, "STT")) and v.isdigit() else None,
            kind=int(v) if (v := _text(it, "TChat")) and v.isdigit() else None,
            name=_text(it, "THHDVu"),
            unit=_text(it, "DVTinh"),
            quantity=_num(it, "SLuong"),
            unit_price=_num(it, "DGia"),
            amount=_num(it, "ThTien"),
            tax_rate=normalize_tax_rate(_text(it, "TSuat")),
        )
        for it in _children(_child(content, "DSHHDVu"), "HHDVu")
    ]
    breakdown = [
        TaxBreakdown(
            tax_rate=normalize_tax_rate(_text(row, "TSuat")),
            taxable_amount=_num(row, "ThTien"),
            tax_amount=_num(row, "TThue"),
        )
        for row in _children(_child(totals, "THTTLTSuat"), "LTSuat")
    ]

    return Invoice(
        template_code=_text(general, "KHMSHDon"),
        series=_text(general, "KHHDon"),
        number=_text(general, "SHDon"),
        issue_date=parse_date(_text(general, "NLap")),
        tax_authority_code=_text(root, "MCCQT"),
        seller_name=_text(seller, "Ten"),
        seller_tax_code=normalize_tax_code(_text(seller, "MST")),
        seller_address=_text(seller, "DChi"),
        buyer_name=_text(buyer, "Ten"),
        buyer_tax_code=normalize_tax_code(_text(buyer, "MST")),
        buyer_address=_text(buyer, "DChi"),
        payment_method=_text(general, "HTTToan"),
        currency=_text(general, "DVTTe") or "VND",
        total_before_tax=_num(totals, "TgTCThue"),
        total_tax=_num(totals, "TgTThue"),
        total_discount=_num(totals, "TTCKTMai"),
        total_payment=_num(totals, "TgTTTBSo"),
        tax_breakdown=breakdown,
        items=items,
    )


def parse_invoice_xml_file(path: Path) -> Invoice:
    return parse_invoice_xml(Path(path).read_bytes())
