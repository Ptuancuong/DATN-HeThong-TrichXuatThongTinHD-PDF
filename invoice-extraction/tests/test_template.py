"""Test M1a (`src/methods/template_based/`): gom dòng, lấy giá trị sau nhãn, cắt cột bảng, tổng tiền, nhận diện mẫu."""
from __future__ import annotations

import re
from datetime import date

import pytest

from src import config
from src.ingest.pdf_text import Word
from src.methods.template_based.engine import (
    Template,
    _columns,
    _rows,
    after_label,
    extract_with,
    group_lines,
    load_templates,
)


def W(text: str, x0: float, y: float, width: float | None = None, page: int = 0) -> Word:
    """Từ giả: cao 8 pt, rộng ~4,5 pt mỗi ký tự."""
    return Word(page, x0, y, x0 + (width or 4.5 * len(text)), y + 8, text, 0, 0)


def _line(*words: Word):
    return group_lines(list(words))[0]


def test_group_lines_merges_small_vertical_offsets_and_sorts_by_x():
    lines = group_lines([W("1C25MTV", 473, 20), W("Ký", 418, 18), W("hiệu:", 433, 18), W("Số:", 418, 40)])
    assert [ln.text for ln in lines] == ["Ký hiệu: 1C25MTV", "Số:"]


@pytest.mark.parametrize(
    "words, label, expected",
    [
        # nhãn dính giá trị trong cùng một từ (MISA: "Đơn vị bán hàng:CÔNG TY …")
        ([W("Đơn", 32, 30), W("vị", 52, 30), W("bán", 63, 30), W("hàng:CÔNG", 80, 30), W("TY", 130, 30)],
         r"Đơn vị bán hàng[^:]*:", "CÔNG TY"),
        # giá trị ở cột kế bên, cách nhãn > khoảng trống thường (Viettel: "Số:" … "1035")
        ([W("Số:", 418, 33, 14), W("1035", 473, 34)], r"\bSố\s*:", "1035"),
        # dừng ở khoảng trống lớn: không lấy sang nhãn cột khác
        ([W("Điện", 31, 85), W("thoại:", 52, 85), W("CCCD", 260, 85), W("người", 285, 85)], r"Điện thoại:", ""),
    ],
)
def test_after_label(words, label, expected):
    ln = _line(*words)
    assert after_label(ln, re.search(label, ln.text)).strip(" :") == expected


def test_columns_and_rows_cut_by_header_gaps():
    # tiêu đề: STT | Tên hàng | ĐVT | Số lượng | Đơn giá | Thành tiền (vị trí giống MISA 0b7f78310fb9)
    head = [W("STT", 39, 286, 17), W("Tên", 90, 286), W("hàng", 105, 286), W("ĐVT", 215, 286), W("Số", 254, 286),
            W("lượng", 266, 286), W("Đơn", 304, 286), W("giá", 320, 286), W("Thành", 362, 286), W("tiền", 387, 286)]
    cols = _columns(head, {"line_no": "^STT", "name": "Tên hàng", "unit": "ĐVT", "quantity": "Số lượng",
                           "unit_price": "Đơn giá", "amount": "Thành tiền"})  # fmt: skip
    assert [c[0] for c in cols] == ["line_no", "name", "unit", "quantity", "unit_price", "amount"]
    rows = group_lines([
        # tên hàng in sát trái, chữ đầu lấn vào vùng tâm cột STT → vẫn phải thuộc tên hàng
        W("1", 45, 310, 5), W("Ổ", 67, 310, 6), W("cứng", 75, 310), W("Chiếc", 211, 310), W("1,00", 278, 310),
        W("827.272,72", 312, 310), W("827.273", 388, 310),
        W("NVMe", 67, 318), W("M.2", 92, 318),  # dòng tràn của tên hàng 1
        W("2", 45, 335, 5), W("RAM", 67, 335), W("Chiếc", 211, 335), W("4,00", 278, 335), W("2.600.000", 312, 335),
        W("10.400.000", 384, 335),
    ])  # fmt: skip
    items = _rows(rows, cols, ",")
    assert [(it.line_no, it.name, it.unit, it.quantity, it.amount) for it in items] == [
        (1, "Ổ cứng NVMe M.2", "Chiếc", 1.0, 827273.0),
        (2, "RAM", "Chiếc", 4.0, 10400000.0),
    ]
    assert items[0].unit_price == 827272.72


SPEC = {
    "match": {"platform": "misa", "producer": "HiQPdf", "require": ["Tổng hợp"]},
    "buyer_anchor": "người mua",
    "fields": {
        "series": {"label": "Ký hiệu[^:]*:"},
        "number": {"label": r"(?<!Mẫu )\bSố\s*:", "value": r"^\d{1,8}$"},
        "issue_date": {"line": "Ngày.*tháng.*năm"},
        "seller_tax_code": {"label": "Mã số thuế[^:]*:", "zone": "seller", "value": r"[\d -]{10,}"},
        "buyer_tax_code": {"label": "Mã số thuế[^:]*:", "zone": "buyer", "value": r"[\d -]{10,}"},
    },
    "totals": [
        {"label": "Tổng cộng tiền thanh toán", "fields": ["total_before_tax", "total_tax", "total_payment"],
         "align": "right"},
    ],
}  # fmt: skip


def _words(*lines: tuple[float, str]) -> list[Word]:
    out = []
    for y, text in lines:
        x = 30.0
        for t in text.split():
            out.append(W(t, x, y))
            x += 4.5 * len(t) + 3
    return out


def test_extract_with_header_zones_and_right_aligned_totals():
    words = _words(
        (20, "Mẫu số: 1"),
        (40, "Ký hiệu: 1C24MMH Số: 00003005"),
        (60, "Ngày 04 tháng 09 năm 2024"),
        (80, "Mã số thuế: 0 4 0 2 0 9 4 1 8 1"),
        (100, "Họ tên người mua hàng:"),
        (120, "Mã số thuế: 0102775246"),
        # thừa một số (cột chiết khấu) → lấy 3 số cuối
        (200, "Tổng cộng tiền thanh toán 1.752.000 1.752.000 140.160 1.892.160"),
    )
    inv = extract_with(Template("t", SPEC), words)
    assert (inv.template_code, inv.series, inv.number) == ("1", "C24MMH", "00003005")  # số HĐ giữ số 0 đầu như in
    assert inv.issue_date == date(2024, 9, 4)
    assert (inv.seller_tax_code, inv.buyer_tax_code) == ("0402094181", config.BUYER_TAX_CODE)
    assert (inv.total_before_tax, inv.total_tax, inv.total_payment) == (1752000, 140160, 1892160)


def test_template_match_rules():
    t = Template("t", SPEC)
    assert t.matches("misa", "HiQPdf 11.1", "… Tổng hợp …")
    assert not t.matches("misa", "Stimulsoft Reports", "… Tổng hợp …")  # khác phần mềm tạo PDF
    assert not t.matches("misa", "HiQPdf 11.1", "… Cộng tiền hàng …")  # thiếu cụm chữ bắt buộc
    assert not t.matches("bkav", "HiQPdf 11.1", "… Tổng hợp …")


def test_bundled_templates_load_with_unique_names():
    names = [t.name for t in load_templates()]
    assert len(names) >= 8 and len(set(names)) == len(names)
