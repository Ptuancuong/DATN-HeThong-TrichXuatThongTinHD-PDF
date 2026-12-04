from datetime import date

from src.ingest.xml_tt78 import is_tt78_invoice, parse_invoice_xml
from src.validation.rules import check_invoice

XML = """<?xml version="1.0" encoding="utf-8"?>
<HDon><DLHDon Id="x"><TTChung><PBan>2.1.0</PBan><THDon>Hóa đơn giá trị gia tăng</THDon>
<KHMSHDon>1</KHMSHDon><KHHDon>C26MTC</KHHDon><SHDon>9721</SHDon><NLap>2026-07-11</NLap>
<DVTTe>VND</DVTTe><HTTToan>TM/CK</HTTToan></TTChung>
<NDHDon><NBan><Ten>CÔNG TY CP TẦM NHÌN QUỐC TẾ ALADDIN</Ten><MST>0107742477</MST><DChi>Hà Nội</DChi></NBan>
<NMua><MST>0102775246</MST><Ten>CÔNG TY TNHH TIN HỌC NHẤT NAM</Ten><DChi>Hà Nội</DChi></NMua>
<DSHHDVu>
<HHDVu><TChat>1</TChat><STT>1</STT><THHDVu>Trà ổi hồng</THHDVu><DVTinh>Ly</DVTinh><SLuong>2</SLuong><DGia>40000</DGia><ThTien>80000</ThTien><TSuat>8%</TSuat></HHDVu>
<HHDVu><TChat>1</TChat><STT>2</STT><THHDVu>Khoai tây chiên</THHDVu><DVTinh>Phần</DVTinh><SLuong>1</SLuong><DGia>59000.5</DGia><ThTien>59000.5</ThTien><TSuat>8%</TSuat></HHDVu>
</DSHHDVu>
<TToan><THTTLTSuat><LTSuat><TSuat>8%</TSuat><ThTien>139000.5</ThTien><TThue>11120</TThue></LTSuat></THTTLTSuat>
<TgTCThue>139000.5</TgTCThue><TgTThue>11120</TgTThue><TTCKTMai>0</TTCKTMai><TgTTTBSo>150120.5</TgTTTBSo></TToan>
</NDHDon></DLHDon><MCCQT>M1-26-1IWCA-00000445039</MCCQT></HDon>"""


def test_parse_header_and_totals():
    inv = parse_invoice_xml(XML.encode("utf-8"))
    assert (inv.template_code, inv.series, inv.number) == ("1", "C26MTC", "9721")
    assert inv.issue_date == date(2026, 7, 11)
    assert inv.seller_tax_code == "0107742477"
    assert inv.buyer_name == "CÔNG TY TNHH TIN HỌC NHẤT NAM"
    assert inv.tax_authority_code == "M1-26-1IWCA-00000445039"
    assert (inv.total_before_tax, inv.total_tax, inv.total_payment) == (139000.5, 11120, 150120.5)
    assert inv.tax_breakdown[0].tax_rate == "8%"


def test_parse_items_keeps_dot_decimal():
    inv = parse_invoice_xml(XML.encode("utf-8"))
    assert [it.name for it in inv.items] == ["Trà ổi hồng", "Khoai tây chiên"]
    assert inv.items[1].unit_price == 59000.5
    assert check_invoice(inv) == []


def test_namespaced_xml():
    namespaced = XML.replace("<HDon>", '<HDon xmlns="http://example.org/hddt">', 1)
    assert is_tt78_invoice(namespaced.encode("utf-8"))
    assert parse_invoice_xml(namespaced.encode("utf-8")).number == "9721"


def test_rejects_other_xml():
    assert not is_tt78_invoice(b"<TBao><DLTBao/></TBao>")
    assert not is_tt78_invoice(b"not xml")
