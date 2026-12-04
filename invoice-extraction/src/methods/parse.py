"""Chuyển JSON do model sinh ra thành `Invoice` (dùng chung cho M2, M4).

Model nhỏ hay trả kiểu lệch ("780.000" thay vì 780000, "13/04/2022", "8 %", MST có khoảng trắng). Mọi giá trị đi qua
`src/normalize.py`; giá trị không đọc được → null (không đoán). Dòng hàng/dòng thuế lỗi kiểu bị bỏ riêng dòng đó,
không làm hỏng cả hóa đơn.
"""
from __future__ import annotations

import json
import re

from pydantic import ValidationError

from src.normalize import clean_text, normalize_tax_code, normalize_tax_rate, parse_amount, parse_date
from src.schema import Invoice, LineItem, TaxBreakdown

AMOUNT_KEYS = {"total_before_tax", "total_tax", "total_discount", "total_payment"}
TEXT_KEYS = {
    "template_code", "series", "number", "tax_authority_code", "seller_name", "seller_address",
    "buyer_name", "buyer_address", "payment_method", "currency",
}  # fmt: skip


def _amount(v) -> float | None:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v)
    # Model hay trả chuỗi kiểu EN "842,400" — với VND, dấu phẩy + đúng 3 chữ số là ngăn nghìn, không phải thập phân
    en = re.search(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?(?!\d)", s) and not re.search(r"\.\d{3}(?!\d)", s)
    return parse_amount(s, decimal_sep="." if en else ",")


def _text(v) -> str | None:
    if v is None or isinstance(v, (dict, list)):
        return None
    t = clean_text(str(v))
    return None if t is None or t.lower() in {"null", "none", "n/a", "-"} else t


def _int(v) -> int | None:
    try:
        return int(float(v)) if v is not None and str(v).strip() != "" else None
    except (TypeError, ValueError):
        return None


def _rate(v) -> str | None:
    if v is None:
        return None
    if isinstance(v, (int, float)) and 0 < v < 1:  # 0.08 → 8%
        v = v * 100
    return normalize_tax_rate(v if isinstance(v, str) else f"{v:g}%")


def extract_json(content: str) -> dict:
    """Lấy object JSON từ phản hồi (kể cả khi model bọc trong ```json ... ``` hoặc thêm chữ)."""
    try:
        d = json.loads(content)
        return d if isinstance(d, dict) else {}
    except json.JSONDecodeError:
        pass
    m = re.search(r"\{.*\}", content, re.S)
    if m:
        try:
            d = json.loads(m[0])
            return d if isinstance(d, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


TT78_SERIES = re.compile(r"([1-6])?([CK]\d{2}[A-Z]{3})")


def repair_series(template: str | None, series: str | None) -> tuple[str | None, str | None]:
    """Hậu xử lý đầu ra model (không phải chuẩn hóa khi chấm): model nhỏ hay trả series kèm chữ số mẫu số
    ("1K26TUL") hoặc dính chữ phía sau ("K24TDAKHÊ"). Ký hiệu TT78 = C/K + 2 số năm + 3 chữ cái."""
    if not series:
        return template, series
    s = re.sub(r"\s", "", series.upper())
    m = TT78_SERIES.match(s)
    if not m or "/" in s:  # mẫu cũ TT32 ("AA/22E") giữ nguyên
        return template, series
    return (template or m[1]), m[2]


def invoice_from_dict(d: dict) -> Invoice:
    h: dict = {}
    for k in TEXT_KEYS:
        h[k] = _text(d.get(k))
    h["template_code"], h["series"] = repair_series(h["template_code"], h["series"])
    for k in AMOUNT_KEYS:
        h[k] = _amount(d.get(k))
    for k in ("seller_tax_code", "buyer_tax_code"):
        h[k] = normalize_tax_code(str(d[k])) if d.get(k) not in (None, "") else None
    h["issue_date"] = parse_date(str(d["issue_date"])) if d.get("issue_date") else None
    items, taxes = [], []
    for r in d.get("items") or []:
        if not isinstance(r, dict):
            continue
        try:
            items.append(LineItem(
                line_no=_int(r.get("line_no")), kind=_int(r.get("kind")), name=_text(r.get("name")),
                unit=_text(r.get("unit")), quantity=_amount(r.get("quantity")), unit_price=_amount(r.get("unit_price")),
                amount=_amount(r.get("amount")), tax_rate=_rate(r.get("tax_rate")),
            ))  # fmt: skip
        except ValidationError:
            continue
    for r in d.get("tax_breakdown") or []:
        if not isinstance(r, dict):
            continue
        taxes.append(TaxBreakdown(
            tax_rate=_rate(r.get("tax_rate")), taxable_amount=_amount(r.get("taxable_amount")),
            tax_amount=_amount(r.get("tax_amount")),
        ))  # fmt: skip
    return Invoice(**h, items=items, tax_breakdown=taxes)


def invoice_from_content(content: str) -> Invoice:
    return invoice_from_dict(extract_json(content))
