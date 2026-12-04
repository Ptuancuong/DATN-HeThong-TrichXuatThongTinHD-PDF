from src.ingest.doc_info import classify_doc, detect_platform, guess_seller_tax_code

MINVOICE_TEXT = """Đơn vị bán hàng (Seller): CÔNG TY CP TẦM NHÌN QUỐC TẾ ALADDIN
Mã số thuế(Tax code): 0107742477
Tên đơn vị(Company's name): CÔNG TY TNHH TIN HỌC NHẤT NAM
Mã số thuế(Tax code): 0102775246
HÓA ĐƠN GIÁ TRỊ GIA TĂNG
Tra cứu hóa đơn tại website: https://tracuuhoadon.minvoice.com.vn/
(Khởi tạo từ Phần mềm M-INVOICE - CÔNG TY TNHH HÓA ĐƠN ĐIỆN TỬ M-INVOICE - MST: 0106026495)
Tổng cộng tiền thanh toán: 1.028.160"""

# Layout tách nhãn và giá trị: giá trị đứng riêng dòng, MST bị tách ký tự
SPLIT_LAYOUT_TEXT = """0 3 1 0 3 6 2 7 5 4 - 0 0 4
02873061212
Công ty TNHH tin học Nhất Nam
0102775246
HÓA ĐƠN GIÁ TRỊ GIA TĂNG
Mã số thuế
(Xuất bởi phần mềm EInvoice, Công ty TNHH Phát triển công nghệ Thái Sơn - MST: 0101300842 - www.einvoice.vn)
Tổng cộng tiền thanh toán:"""


def test_guess_seller_skips_buyer_and_provider():
    assert guess_seller_tax_code(MINVOICE_TEXT) == "0107742477"


def test_guess_seller_split_layout():
    assert guess_seller_tax_code(SPLIT_LAYOUT_TEXT) == "0310362754-004"


def test_guess_seller_prefers_branch_tax_code():
    text = """CÔNG TY TNHH UNIQLO VIỆT NAM
MST (Tax code) : 0315304731
HÓA ĐƠN GIÁ TRỊ GIA TĂNG
Đơn vị bán hàng(Seller) : CHI NHÁNH UNIQLO VINCOM PHẠM NGỌC THẠCH
Mã số thuế(Tax code) : 0 3 1 5 3 0 4 7 3 1 - 0 0 1"""
    assert guess_seller_tax_code(text) == "0315304731-001"


def test_detect_platform():
    assert detect_platform(MINVOICE_TEXT) == "minvoice"
    assert detect_platform(SPLIT_LAYOUT_TEXT) == "thaison"
    # meinvoice.vn chứa chuỗi "einvoice.vn" nhưng là MISA
    assert detect_platform("tra cứu tại www.meinvoice.vn") == "misa"
    assert detect_platform("https://hoadon.winmart.vn") == "self:winmart.vn"
    assert detect_platform("không có gì") == "unknown"


def test_classify_doc():
    assert classify_doc(MINVOICE_TEXT) == "invoice"
    assert classify_doc("") == "scanned"
    assert classify_doc("anything", encrypted=True) == "encrypted"
    assert classify_doc("BIÊN BẢN THAY THẾ HOÁ ĐƠN\n" + "x" * 60) == "minutes"
    assert classify_doc("Mã v ậ n đ ơ n: | T ừ Đ ế n | N ộ i dung hàng " + "x" * 40) == "shipping_label"
