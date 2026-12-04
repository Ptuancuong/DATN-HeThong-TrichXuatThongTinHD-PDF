"""Heuristic mô tả tài liệu: loại tài liệu, nền tảng HĐĐT phát hành, MST người bán (ước lượng).

Chỉ dùng cho thống kê dữ liệu và chia tập train/test theo người bán — không phải phương
pháp trích xuất được đánh giá.
"""
from __future__ import annotations

import re

from src.config import BUYER_TAX_CODE
from src.normalize import normalize_tax_code
from src.validation.rules import is_valid_tax_code

# Domain tra cứu -> nền tảng HĐĐT. Thứ tự là độ ưu tiên khi một hóa đơn chứa nhiều domain.
PLATFORM_DOMAINS: list[tuple[str, str]] = [
    ("meinvoice.vn", "misa"),
    ("misa.vn", "misa"),
    ("misa.com.vn", "misa"),
    ("ehoadon.vn", "bkav"),
    ("bkav.com", "bkav"),
    ("einvoice.vn", "thaison"),
    ("easyinvoice.vn", "easyinvoice"),
    ("easyinvoice.com.vn", "easyinvoice"),
    ("viettel.vn", "viettel"),
    ("vnpt-invoice.com.vn", "vnpt"),
    ("minvoice.com.vn", "minvoice"),
    ("minvoice.vn", "minvoice"),
    ("hilo.com.vn", "hilo"),
    ("fast.com.vn", "fast"),
    ("ts24.com.vn", "ts24"),
    ("vninvoice.vn", "vninvoice"),
    ("smartsign.com.vn", "smartsign"),
    ("ipos.vn", "ipos"),
    ("vacom.vn", "vacom"),
    ("newinvoice.com.vn", "newinvoice"),
    ("xuathoadon.vn", "xuathoadon"),
    ("einvoice.com.vn", "einvoice.com.vn"),
    ("sbo.com.vn", "sbo"),
]
PLATFORM_KEYWORDS: list[tuple[str, str]] = [
    ("thái sơn", "thaison"),
    ("misa", "misa"),
    ("bkav", "bkav"),
    ("vnpt", "vnpt"),
    ("m-invoice", "minvoice"),
    ("easyinvoice", "easyinvoice"),
    ("viettel", "viettel"),
]
_IGNORED_DOMAINS = re.compile(r"gdt\.gov\.vn|gmail|yahoo|outlook|hotmail")
_DOMAIN = re.compile(r"(?:https?://)?((?:[a-z0-9-]+\.)+(?:com\.vn|vn|com|net|org))\b")


def _domain_matches(domain: str, key: str) -> bool:
    return domain == key or domain.endswith("." + key)


def _site_name(domain: str) -> str:
    labels = domain.split(".")
    keep = 3 if domain.endswith(".com.vn") else 2
    return ".".join(labels[-keep:])


def detect_platform(text: str) -> str:
    """Nền tảng phát hành HĐĐT; doanh nghiệp tự host cổng tra cứu trả về "self:<site>"."""
    low = text.lower()
    domains = [d for d in _DOMAIN.findall(low) if not _IGNORED_DOMAINS.search(d)]
    for key, platform in PLATFORM_DOMAINS:
        if any(_domain_matches(d, key) for d in domains):
            return platform
    for keyword, platform in PLATFORM_KEYWORDS:
        if keyword in low:
            return platform
    return f"self:{_site_name(domains[0])}" if domains else "unknown"


def classify_doc(text: str, encrypted: bool = False) -> str:
    """invoice | scanned | encrypted | minutes | error_notice | shipping_label | other."""
    if encrypted:
        return "encrypted"
    compact = re.sub(r"\s", "", text.lower()).replace("hoá", "hóa")
    if len(compact) < 50:
        return "scanned"
    if "biênbản" in compact[:300]:
        return "minutes"  # biên bản thay thế/điều chỉnh hóa đơn
    if "sai sót" in text.lower() and "thôngbáo" in compact:
        return "error_notice"  # Mẫu 04/SS-HĐĐT và thông báo phản hồi của cơ quan thuế
    if "vậnđơn" in compact:
        return "shipping_label"
    if "hóađơn" in compact and any(
        k in compact for k in ("giátrịgiatăng", "vatinvoice", "bánhàng", "tổngcộng", "tổngtiền", "thanhtoán")
    ):
        return "invoice"
    return "other"


_PROVIDER_LINE = re.compile(r"phần mềm|giải pháp|cung cấp|khởi tạo|xuất bởi|phát hành bởi|hotline|www\.|https?:", re.I)
_TAX_LABEL = re.compile(r"mã số thuế|\bmst\b|tax\s*code|mã số doanh nghiệp", re.I)
_TAX_IN_LINE = re.compile(r"(?<!\d)(\d(?: ?\d){9}(?: ?- ?\d(?: ?\d){2})?|\d{12})(?!\d)")


def tax_code_candidates(text: str) -> list[str]:
    """MST hợp lệ (đúng checksum) theo thứ tự đọc: cạnh nhãn "Mã số thuế"/"MST",
    hoặc đứng riêng một dòng (layout tách nhãn và giá trị). Bỏ dòng footer nhà cung cấp."""
    lines = text.splitlines()
    found: list[str] = []
    for i, line in enumerate(lines):
        if _PROVIDER_LINE.search(line):
            continue
        raw: list[str] = []
        if _TAX_LABEL.search(line):
            after = line[_TAX_LABEL.search(line).end():]
            raw = _TAX_IN_LINE.findall(after)
            if not raw and i + 1 < len(lines):
                raw = [lines[i + 1]]
        elif normalize_tax_code(line):
            raw = [line]
        for r in raw:
            mst = normalize_tax_code(r)
            if mst and is_valid_tax_code(mst) and mst not in found:
                found.append(mst)
    return found


def guess_seller_tax_code(text: str) -> str | None:
    candidates = [m for m in tax_code_candidates(text) if m.split("-")[0] != BUYER_TAX_CODE]
    ten_digit = [m for m in candidates if len(m.split("-")[0]) == 10]
    first = (ten_digit or candidates or [None])[0]
    # Phần đầu trang thường in MST trụ sở chính; nếu có MST chi nhánh của cùng công ty thì chi nhánh mới là người bán
    branch = next((m for m in candidates if first and m.startswith(first + "-")), None)
    return branch or first
