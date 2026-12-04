"""Chuẩn hóa giá trị trích xuất: text, số tiền, ngày, mã số thuế, thuế suất.

Mọi phương pháp (rule-based, LLM, hybrid) và cả ground truth đều đi qua các hàm này
trước khi so sánh, để độ đo phản ánh lỗi trích xuất chứ không phải khác biệt định dạng.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date

_INVISIBLE = dict.fromkeys(map(ord, "​‌‍⁠﻿"), None)
_DASHES = str.maketrans({"\xad": "-", "‐": "-", "‑": "-", "–": "-", "—": "-"})


def clean_text(s: str | None, keep_newlines: bool = False) -> str | None:
    """NFC, bỏ ký tự vô hình, nbsp -> space, soft hyphen/en-dash -> '-', gộp khoảng trắng."""
    if s is None:
        return None
    s = unicodedata.normalize("NFC", s).translate(_INVISIBLE).translate(_DASHES)
    s = s.replace("\xa0", " ")
    if keep_newlines:
        s = re.sub(r"[ \t\r\f\v]+", " ", s)
        s = re.sub(r" *\n *", "\n", s)
        s = re.sub(r"\n{3,}", "\n\n", s)
    else:
        s = re.sub(r"\s+", " ", s)
    s = s.strip()
    return s or None


def parse_amount(s: str | int | float | None, decimal_sep: str = ",") -> float | None:
    """Đọc số theo định dạng VN ("1.024.873", "82.407,41", "0,116") hoặc EN ("1,024,873.5").

    Khi chỉ có một dấu phân cách xuất hiện đúng một lần, nó được hiểu là dấu thập phân
    nếu trùng `decimal_sep`; nếu không trùng thì là dấu nghìn khi theo sau đúng 3 chữ số.
    """
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    t = clean_text(str(s))
    if not t:
        return None
    neg = t.startswith("-") or (t.startswith("(") and t.endswith(")"))
    t = re.sub(r"[^\d.,]", "", t).strip(".,")
    if not any(c.isdigit() for c in t):
        return None
    if "." in t and "," in t:
        dec = "," if t.rfind(",") > t.rfind(".") else "."
        t = t.replace("," if dec == "." else ".", "").replace(dec, ".")
    elif "." in t or "," in t:
        sep = "." if "." in t else ","
        parts = t.split(sep)
        if len(parts) > 2 or (sep != decimal_sep and len(parts[1]) == 3):
            t = "".join(parts)
        else:
            t = parts[0] + "." + parts[1]
    value = float(t)
    return -value if neg else value


_ISO_DATE = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})")
_VI_DATE = re.compile(
    r"ngày\D{0,15}?(\d{1,2})\D{0,20}?tháng\D{0,15}?(\d{1,2})\D{0,20}?năm\D{0,15}?(\d{4})", re.I
)
_NUM_DATE = re.compile(r"(\d{1,2})\s*[/.-]\s*(\d{1,2})\s*[/.-]\s*(\d{4})")


def parse_date(s: str | date | None) -> date | None:
    """Đọc ngày: ISO "2026-07-11", "Ngày 20 tháng 01 năm 2022", "28/05/2024"."""
    if s is None or isinstance(s, date):
        return s
    t = clean_text(s)
    if not t:
        return None
    for pattern, order in ((_ISO_DATE, "ymd"), (_VI_DATE, "dmy"), (_NUM_DATE, "dmy")):
        m = pattern.search(t)
        if not m:
            continue
        a, b, c = map(int, m.groups())
        y, mo, d = (a, b, c) if order == "ymd" else (c, b, a)
        try:
            return date(y, mo, d)
        except ValueError:
            continue
    return None


_TAX_CODE = re.compile(r"(\d{10}|\d{12})(?:-?(\d{3}))?")


def normalize_tax_code(s: str | None) -> str | None:
    """Chuẩn hóa MST về dạng "0102775246" hoặc "0313168515-003" (chi nhánh).

    Chấp nhận MST bị tách ký tự trong text layer, ví dụ "0 3 1 0 3 6 2 7 5 4 - 0 0 4".
    MST 12 số (số định danh cá nhân/hộ kinh doanh) được giữ nguyên.
    """
    t = clean_text(s)
    if not t:
        return None
    t = re.sub(r"[\s.]", "", t)
    m = _TAX_CODE.fullmatch(t)
    if not m:
        return None
    return m[1] + (f"-{m[2]}" if m[2] else "")


def normalize_tax_rate(s: str | float | None) -> str | None:
    """Chuẩn hóa thuế suất về "8%", "10%", "0%", "KCT", "KKKNT" hoặc "KHAC:x%"."""
    if s is None:
        return None
    if isinstance(s, (int, float)):
        s = str(s)
    t = clean_text(s)
    if not t:
        return None
    up = re.sub(r"\s", "", t.upper())
    if up.startswith("KCT") or "KHÔNGCHỊUTHUẾ" in up:
        return "KCT"
    if up.startswith("KKKNT") or "KHÔNGKÊKHAI" in up:
        return "KKKNT"
    m = re.search(r"\d+(?:[.,]\d+)?", up)
    if not m:
        return None
    rate = f"{float(m[0].replace(',', '.')):g}%"
    return f"KHAC:{rate}" if up.startswith("KHAC") else rate


def normalize_name(s: str | None) -> str | None:
    """Dùng khi so sánh tên/địa chỉ: chữ hoa, bỏ dấu câu thừa, gộp khoảng trắng."""
    t = clean_text(s)
    if not t:
        return None
    t = re.sub(r"[\"'`.,;:()\[\]]", " ", t.upper())
    return re.sub(r"\s+", " ", t).strip() or None
