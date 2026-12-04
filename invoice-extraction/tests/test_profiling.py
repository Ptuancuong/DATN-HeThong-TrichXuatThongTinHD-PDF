import unicodedata

import pandas as pd
import pytest

from src.profiling import (
    dedup_funnel,
    encode_features,
    field_presence,
    parse_legacy_series,
    parse_series,
    platform_group,
    series_info,
    strip_accents,
    text_quality_flags,
)

# Trích từ hóa đơn thật (SBO, 2022)
SBO_TEXT = """CÔNG TY CỔ PHẦN THƯƠNG MẠI VÀ DỊCH VỤ SBO VIỆT NAM
Mã số thuế: 0 1 0 6 8 4 0 8 7 3
HÓA ĐƠN Ký hiệu: 1C22TAS
GIÁ TRỊ GIA TĂNG Số: 526
Ngày 11 tháng 04 năm 2022
Mã của CQT: 00EC8CEB74EB84498A8B38342A8443DE4A
Tên đơn vị : Công ty TNHH tin học Nhất Nam
Địa chỉ : Số 18 ngách 41/82 Vọng, Phường Đồng Tâm, Quận Hai Bà Trưng, Thành phố Hà Nội
Mã số thuế : 0 1 0 2 7 7 5 2 4 6
Hình thức thanh toán : TM/CK Số tài khoản:
STT Tên hàng hóa, dịch vụ ĐVT Số lượng Đơn giá Thành tiền
1 Dịch vụ ăn uống 517.000
Cộng tiền hàng : 517.000
Thuế suất GTGT : 8% Tiền thuế GTGT : 41.360
Tổng cộng tiền thanh toán : 558.360
Số tiền viết bằng chữ : Năm trăm năm mươi tám nghìn ba trăm sáu mươi đồng"""


@pytest.mark.parametrize(
    "text, expected",
    [
        ("HÓA ĐƠN Ký hiệu: 1C22TAS", ("1", "C22TAS")),
        ("KÝ HIỆU/ SERIES: C22TMC", (None, "C22TMC")),
        ("Ký hiệu (Serial): 1C26MBE Số (No.): 00497672", ("1", "C26MBE")),
        ("Ký hiệu (Serial) : UR/22E", (None, None)),  # dạng TT32
        ("Đồng hồ Apple Watch Series 10 GPS", (None, None)),
    ],
)
def test_parse_series(text, expected):
    assert parse_series(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [("Ký hiệu (Serial) : UR/22E", "UR/22E"), ("Ký hiệu: BP/21E", "BP/21E"), ("Ký hiệu: 1C22TAS", None)],
)
def test_parse_legacy_series(text, expected):
    assert parse_legacy_series(text) == expected


@pytest.mark.parametrize(
    "series, expected",
    [
        ("C26MBE", {"series_has_cqt_code": True, "series_year": 2026, "series_kind": "M"}),
        ("K24TDA", {"series_has_cqt_code": False, "series_year": 2024, "series_kind": "T"}),
        (None, {"series_has_cqt_code": None, "series_year": None, "series_kind": None}),
        (float("nan"), {"series_has_cqt_code": None, "series_year": None, "series_kind": None}),
    ],
)
def test_series_info(series, expected):
    assert series_info(series) == expected


def test_text_quality_flags_detects_raw_issues():
    raw = unicodedata.normalize("NFD", "Hóa đơn") + " Mã số thuế: 0 1 0 2 7 7 5 2 4 6 Ha\xadNoi �"
    flags = text_quality_flags(raw)
    assert flags["q_nfd"] and flags["q_spaced_tax_code"] and flags["q_soft_hyphen"] and flags["q_replacement"]
    assert not flags["q_nbsp"] and not flags["q_legacy_font"]


def test_text_quality_flags_clean_text():
    assert not any(text_quality_flags("Hóa đơn giá trị gia tăng, MST 0102775246").values())


def test_text_quality_flags_legacy_font():
    # Chuỗi TCVN3 hiển thị sai font: gần như không có chữ cái có dấu
    raw = "Hãa ®¬n gi¸ trÞ gia t¨ng. Tªn ®¬n vÞ: C«ng ty TNHH tin häc NhÊt Nam. Sè tµi kho¶n, h×nh thøc thanh to¸n"
    assert text_quality_flags(raw)["q_legacy_font"]


def test_strip_accents():
    assert strip_accents("CÔNG TY TNHH TIN HỌC NHẤT NAM Đồng") == "CONG TY TNHH TIN HOC NHAT NAM Dong"


def test_field_presence_real_invoice():
    p = field_presence(SBO_TEXT)
    assert p["series"] == "C22TAS" and p["template_in_series"]
    has = {k for k, v in p.items() if k.startswith("has_") and v}
    assert has == {
        "has_template_code", "has_series", "has_issue_date", "has_seller_tax_code", "has_buyer_name",
        "has_buyer_tax_code", "has_buyer_address", "has_number", "has_tax_authority_code", "has_payment_method",
        "has_total_before_tax", "has_total_tax", "has_total_payment", "has_tax_rate", "has_items",
        "has_amount_in_words",
    }
    assert not p["buyer_name_unaccented"] and not p["bilingual"]


@pytest.mark.parametrize("label", ["MCCQT: 00AB28E848", "MCQT :M1-24-0MZK5-00100018741", "Mã của Cơ quan thuế: 004AC3"])
def test_field_presence_tax_authority_code_variants(label):
    assert field_presence(label)["has_tax_authority_code"]


def test_field_presence_unaccented_buyer():
    p = field_presence("TÊN KHÁCH HÀNG/ CUSTOMER NAME\nCONG TY TNHH TIN HOC NHAT NAM .")
    assert p["has_buyer_name"] and p["buyer_name_unaccented"] and p["bilingual"]


def test_field_presence_missing_before_tax():
    # Mẫu Hilo: chỉ in tiền theo từng thuế suất, không có dòng tiền trước thuế
    text = "Hàng hóa chịu thuế suất 10% 480.000 Tiền thuế 10% 48.000\nTổng cộng phải thanh toán (VND): 642.500"
    p = field_presence(text)
    assert not p["has_total_before_tax"] and p["has_total_tax"] and p["has_total_payment"] and p["has_tax_rate"]


@pytest.mark.parametrize(
    "platform, expected",
    [("misa", "misa"), ("self:winmart.vn", "self"), ("vacom", "other"), (None, "other")],
)
def test_platform_group(platform, expected):
    assert platform_group(platform, {"misa", "bkav"}) == expected


def test_encode_features_one_hot():
    df = pd.DataFrame(
        {
            "platform": ["misa"] * 3 + ["self:winmart.vn", "vacom"],
            "series": ["C22TAA", "K23TBB", None, "C26MBE", "C24TCC"],
            "has_series": [True, True, False, True, True],
        }
    )
    out = encode_features(df, min_platform_count=2)
    assert list(out.platform_group) == ["misa", "misa", "misa", "self", "other"]
    assert out[["plat_misa", "plat_self", "plat_other"]].sum(axis=1).eq(1).all()
    assert list(out.kind_M) == [0, 0, 0, 1, 0]
    assert out.has_series.tolist() == [1, 1, 0, 1, 1]


def test_dedup_funnel():
    manifest = pd.DataFrame(
        {
            "doc_id": ["a", "b", "c", "d", "e"],
            "md5": ["m1", "m1", "m3", "m4", "m5"],
            "dup_of": [None, "a", "a", None, None],  # b trùng byte, c trùng nội dung
            "doc_type": ["invoice", "invoice", "invoice", "invoice", "scanned"],
        }
    )
    assert dedup_funnel(manifest)["số tài liệu"].tolist() == [5, 4, 3, 2]
