from datetime import date

import pytest

from src.normalize import clean_text, normalize_tax_code, normalize_tax_rate, parse_amount, parse_date


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("1.024.873", 1024873),
        ("16.727", 16727),
        ("82.407,41", 82407.41),
        ("0,116", 0.116),
        ("1,024,873", 1024873),
        ("1,024,873.50", 1024873.5),
        ("1.5", 1.5),
        ("178.000 đ", 178000),
        ("-3.200", -3200),
        ("(3.200)", -3200),
        (40000, 40000),
        ("abc", None),
        (None, None),
    ],
)
def test_parse_amount(raw, expected):
    assert parse_amount(raw) == expected


def test_parse_amount_dot_decimal():
    # Số trong XML dùng dấu chấm thập phân
    assert parse_amount("16.727", decimal_sep=".") == 16.727
    assert parse_amount("952000", decimal_sep=".") == 952000


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("Ngày 20 tháng 01 năm 2022", date(2022, 1, 20)),
        ("Ngày (date) 23tháng (month) 04năm (year) 2025", date(2025, 4, 23)),  # ea9a22378299: số dính chữ
        ("Ngày (date) 11 tháng (month) 07 năm (year) 2026", date(2026, 7, 11)),
        ("NGÀY 05 THÁNG 3 NĂM 2023", date(2023, 3, 5)),
        ("Ký ngày: 28/05/2024", date(2024, 5, 28)),
        ("2026-07-11", date(2026, 7, 11)),
        ("31/02/2024", None),
        ("", None),
    ],
)
def test_parse_date(raw, expected):
    assert parse_date(raw) == expected


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("0102775246", "0102775246"),
        ("0 3 1 0 3 6 2 7 5 4 - 0 0 4", "0310362754-004"),
        ("0104918404002", "0104918404-002"),
        ("0104918404–002", "0104918404-002"),
        ("001234567890", "001234567890"),
        ("MST: 0102775246", None),
        ("12345", None),
    ],
)
def test_normalize_tax_code(raw, expected):
    assert normalize_tax_code(raw) == expected


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("8%", "8%"),
        (" 8 % ", "8%"),
        ("10.0%", "10%"),
        ("8", "8%"),
        ("0%", "0%"),
        ("KCT", "KCT"),
        ("Không chịu thuế", "KCT"),
        ("KKKNT", "KKKNT"),
        ("KHAC:5.26%", "KHAC:5.26%"),
        (None, None),
    ],
)
def test_normalize_tax_rate(raw, expected):
    assert normalize_tax_rate(raw) == expected


def test_clean_text():
    assert clean_text("Mã\xa0số\xa0thuế ") == "Mã số thuế"
    assert clean_text("M\xad26\xad1IWCA") == "M-26-1IWCA"
    assert clean_text("Hoá đơn") == "Hoá đơn"  # NFD -> NFC
    assert clean_text("a \n\n\n\n b", keep_newlines=True) == "a\n\nb"
    assert clean_text("   ") is None
