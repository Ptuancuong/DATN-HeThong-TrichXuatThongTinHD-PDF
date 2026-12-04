"""M1b: các đoạn text lấy từ HĐ thuộc tập dev (không lấy từ tập test)."""
from __future__ import annotations

from datetime import date

import pytest

from src.methods.anchor_regex.extractor import extract_text, find_series, find_totals

MISA = """HÓA ĐƠN GIÁ TRỊ GIA TĂNG Ký hiệu (Serial): 1C22TYA
(VAT INVOICE) Số(No.): 00002195

Ngày (Date) 13 tháng (month) 04 năm (year) 2022

Mã CQT (Code): 003402DE93EB8A4173A5C5C1B6D6656288

CÔNG TY TNHH HAI DI LAO VIET NAM HOLDINGS

Mã số thuế(Tax code): 0108392659

Địa chỉ(Address): Phòng A10, tầng 29, Toà Đông, 29-01 Lotte Center Hà Nội, Số 54 Liễu Giai, Phường Cống Vị, Quận Ba Đình, Thành phố Hà Nội,

Việt Nam

Điện thoại (Tel): 0919 309 046 Email: hoadondientuhaidilao@gmail.com

Họ tên người mua hàng (Buyer):

Tên đơn vị(Company's name): CÔNG TY TNHH TIN HỌC NHẤT NAM

Mã số thuế(Tax code): 0102775246

Địa chỉ(Address): Số 18, ngách 41/82, phố Vọng, Phường Đồng Tâm, Quận Hai Bà Trưng, Thành phố Hà Nội

Hình thức thanh toán (Payment method): TM/CK

1 Thịt bò cao cấp (Nửa) Phần 1,00 90.000 90.000

Cộng tiền hàng (Total amount excl. VAT): 780.000

Thuế suất GTGT (VAT rate): 8 % Tiền thuế GTGT (VAT amount): 62.400

Tổng tiền thanh toán (Total amount): 842.400

Số tiền viết bằng chữ(Total amount in words): Tám trăm bốn mươi hai nghìn bốn trăm đồng chẵn.
"""


def test_misa_full_header():
    inv = extract_text(MISA)
    assert (inv.template_code, inv.series, inv.number) == ("1", "C22TYA", "00002195")
    assert inv.issue_date == date(2022, 4, 13)
    assert inv.tax_authority_code == "003402DE93EB8A4173A5C5C1B6D6656288"
    assert inv.seller_name == "CÔNG TY TNHH HAI DI LAO VIET NAM HOLDINGS"  # không có nhãn, dòng chữ hoa trên MST
    assert inv.seller_tax_code == "0108392659" and inv.buyer_tax_code == "0102775246"
    assert inv.seller_address.endswith("Thành phố Hà Nội, Việt Nam")  # nối dòng "Việt Nam"
    assert inv.buyer_name == "CÔNG TY TNHH TIN HỌC NHẤT NAM"
    assert inv.payment_method == "TM/CK"
    assert (inv.total_before_tax, inv.total_tax, inv.total_payment) == (780000, 62400, 842400)
    assert [(t.tax_rate, t.taxable_amount, t.tax_amount) for t in inv.tax_breakdown] == [("8%", 780000, 62400)]
    assert inv.items == []


def test_spaced_tax_code_form_number_and_split_address():
    # 004469bdc313: "Mẫu số (Form): 1" không được hiểu là số HĐ; địa chỉ bị nhãn chen giữa
    text = """HOÁ ĐƠN GIÁ TRỊ GIA TĂNG Mẫu số (Form): 1
(VAT INVOICE) Ký hiệu (Serial No): C24TTO
Số (No): 00000030
Ngày (Date) 07 tháng (month) 10 năm (year) 2024
Đơn vị bán hàng (Seller): CÔNG TY TNHH THANH ỐC
Mã số thuế (Tax code): 0 1 1 0 7 6 5 1 7 8
Họ tên người mua (Customer Name):
Tên người mua (Buyer's name ): CÔNG TY TNHH TIN HỌC NHẤT NAM
Mã số thuế (Tax code): 0102775246
Số 18, ngách 41/82, phố Vọng, Phường Đồng Tâm, Quận Hai Bà Trưng, Thành phố
Địa chỉ (Address):
Hà Nội
Hình thức thanh toán (Payment Method): Tiền mặt/Chuyển khoản
"""
    inv = extract_text(text)
    assert (inv.template_code, inv.series, inv.number) == ("1", "C24TTO", "00000030")
    assert inv.seller_tax_code == "0110765178" and inv.seller_name == "CÔNG TY TNHH THANH ỐC"
    assert inv.buyer_name == "CÔNG TY TNHH TIN HỌC NHẤT NAM"
    assert inv.buyer_address.endswith("Thành phố Hà Nội")
    assert inv.payment_method == "Tiền mặt/Chuyển khoản"


@pytest.mark.parametrize(
    "text, expected",
    [
        # 0b7f78310fb9: dòng "Tổng cộng" của bảng tổng hợp = bộ ba trước thuế / thuế / thanh toán
        ("Tổng hợp Thành tiền trước thuế GTGT Tiền thuế GTGT Cộng tiền thanh toán\nThuế suất 8%: 1.520.833 121.667 1.642.500\n"
         "Tổng cộng: 1.520.833 121.667 1.642.500", (1520833, 121667, 1642500)),
        # 14171990952a: tiền hàng + thuế cùng dòng, tổng thanh toán in ở dòng TRÊN anchor
        ("Cộng tiền hàng hóa, dịch vụ: 174.600 13.968\n188.568\nTổng cộng tiền thanh toán:\n"
         "Tổng tiền chịu thuế 8%: 174.600 Tổng tiền thuế GTGT 8%: 13.968", (174600, 13968, 188568)),
        # 62e2ae906737: bỏ dòng theo từng thuế suất khi lấy tổng thuế
        ("Cộng tiền hàng hóa, dịch vụ: 2.156.000 178.880\n2.334.880\nTổng cộng tiền thanh toán:\n"
         "Tổng tiền chịu thuế 10%: 320.000 Tổng tiền thuế GTGT 10%: 32.000", (2156000, 178880, 2334880)),
        # 6a81f4e3aa83: dòng "CỘNG" không có anchor cụ thể
        ("1 Cước dịch vụ Camera 01 436.364 10% 43.636 480.000\nCỘNG 436.364 43.636 480.000\nTỔNG CỘNG TIỀN THANH TOÁN",
         (436364, 43636, 480000)),
        # 00ef05acd698 (viettel)
        ("Cộng tiền chưa có thuế GTGT (Total amount without VAT): 351.000\nCộng tiền chiết khấu (Total amount discount): 0\n"
         "Tổng tiền trước thuế (Total before tax): 351.000\nCộng tiền thuế (VAT amount): 28.080\n"
         "Tổng tiền thanh toán đã có thuế GTGT (Total amount with VAT): 379.080", (351000, 28080, 379080)),
        # số kiểu EN "382,320" (ea9a22378299)
        ("Cộng tiền hàng (Total): 354,000\nTiền thuế GTGT (VAT amount): 28,320\nTổng cộng tiền thanh toán (Amount total): 382,320",
         (354000, 28320, 382320)),
    ],
)  # fmt: skip
def test_totals(text, expected):
    t = find_totals(text)
    assert (t["total_before_tax"], t["total_tax"], t["total_payment"]) == expected
    assert t["total_discount"] is None


def test_triple_rejects_implausible_rows():
    # ngày "18 19 36" và (0, tổng, tổng) không phải bộ ba tổng tiền
    t = find_totals("Ngày 18 19 36\nHàng hóa 0 53.230.000 53.230.000")
    assert t["total_payment"] is None and t["total_before_tax"] is None


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Ký hiệu (Serial): 1K23TAC", ("1", "K23TAC")),
        ("Mẫu số - Ký hiệu (Serial No.): 1C22TNB", ("1", "C22TNB")),
        ("Mẫu số (Form): 01GTKT0/001\nKý hiệu (Serial): HT/22E", ("01GTKT0/001", "HT/22E")),
    ],
)
def test_series(text, expected):
    assert find_series(text) == expected
