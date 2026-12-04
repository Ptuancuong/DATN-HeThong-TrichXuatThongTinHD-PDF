"""M1b — anchor + regex trên text layer, không học, không cần mẫu riêng cho từng người bán.

Ý tưởng: hóa đơn TT78 in nhãn trường gần như cố định ("Ký hiệu", "Số", "Mã số thuế", "Địa chỉ", "Tổng tiền
thanh toán"...), kèm tên tiếng Anh trong ngoặc. Mỗi trường có danh sách anchor (cụ thể → chung); giá trị lấy ngay
sau anchor rồi chuẩn hóa qua `src/normalize.py`. Vị trí anchor "người mua" chia text thành khối người bán / người mua.

Phạm vi: trường header + 3 tổng tiền + tổng hợp thuế khi HĐ chỉ có một thuế suất. **Không trích dòng hàng**
(bảng hàng do M1a template / M2 LLM đảm nhận) — độ đo dòng hàng của M1b vì vậy bằng 0.

Luật chỉ được viết/chỉnh dựa trên HĐ thuộc `split == "dev"` (xem PROGRESS.md, nhật ký quyết định 17/10).
"""
from __future__ import annotations

import re

from src.methods.base import Document
from src.normalize import clean_text, normalize_tax_code, normalize_tax_rate, parse_amount, parse_date
from src.schema import Invoice, TaxBreakdown
from src.validation.rules import is_valid_tax_code

I = re.IGNORECASE
# Phần tiếng Anh sau nhãn: "(Serial No.)", nhiều cặp ngoặc, hoặc "/Address". Không vượt qua xuống dòng.
PAREN = r"(?:[ \t]*\([^)\n]{0,60}\)|[ \t]*/[ \t]*[A-Za-z'’ .]{2,30}(?=[ \t]*[:：(]))*"
SEP = PAREN + r"[ \t]*[:：][ \t]*"

# MST có thể bị tách từng chữ số trong text layer: "0 3 1 1 6 0 9 3 5 5 - 0 0 4"
MST = r"(\d(?:[ ]?\d){11}|\d(?:[ ]?\d){9}(?:[ ]?-[ ]?\d(?:[ ]?\d){2})?)(?![\d])"
MST_ANCHOR = re.compile(r"(?:Mã\s*số\s*thuế|\bMST\b|Tax\s*code|Tax\s*ID|Mã\s*số\s*doanh\s*nghiệp)[^\d\n]{0,50}?" + MST, I)
BUYER_ANCHOR = re.compile(
    r"người\s*mua|\bBuyer\b|Customer|đơn\s*v[iị]\s*mua|Khách\s*hàng|\bGuest\b|Purchaser|Công\s*ty\s*/\s*Company"
    r"|Tên\s*đơn\s*v[iị](?!\s*bán)", I
)
PROVIDER_HINT = re.compile(r"cung\s*cấp|giải\s*pháp|phát\s*hành\s*bởi|website|hotline|tra\s*cứu|Tổng\s*cục", I)

SERIES = re.compile(r"Ký\s*hiệu" + r"[^:\n]{0,40}?[:：]\s*([0-9A-Z/]{5,12})", I)
TT78_SERIES = re.compile(r"\b([1-6])?([CK]\d{2}[A-Z]{3})\b")
TEMPLATE = re.compile(r"Mẫu\s*số" + SEP + r"([0-9A-Z/]{1,12})", I)
NUMBER = re.compile(r"(?<![A-Za-zÀ-ỹ])(?<!Mẫu )(?<!Mã )(?<!Mẫu)Số\s*(?:HĐ|hóa\s*đơn)?" + PAREN + r"\s*[:：]\s*(\d{1,8})\b", I)
NUMBER_EN = re.compile(r"(?:Invoice\s*)?No\.?\)?\s*[:：]\s*(\d{1,8})\b", I)
DATE_ANCHOR = re.compile(r"(?<!ký )(?<!Ký )(?<!thanh toán )\bNgày(?!\s*thanh\s*toán)(?!\s*ký)", I)
CQT = re.compile(r"(?:Mã\s*(?:của\s*)?(?:CQT|cơ\s*quan\s*thuế)|MCQT)[^:\n]{0,40}?[:：]\s*([0-9A-Z][0-9A-Z-]{15,})", I)
PAYMENT = re.compile(r"(?:Hình\s*thức\s*thanh\s*toán|HTTT|Hình\s*thức\s*TT|Payment\s*method)" + SEP + r"([^\n]*)", I)
ADDRESS = re.compile(r"Đ[iị]a\s*ch[iỉ]" + SEP + r"([^\n]*)", I)
SELLER_NAME = re.compile(
    r"(?:Tên\s*đơn\s*vị\s*bán(?:\s*hàng)?|Đơn\s*vị\s*bán(?:\s*hàng)?|Tên\s*người\s*bán|Người\s*bán(?:\s*hàng)?"
    r"|Tên\s*công\s*ty|Seller|Company'?s?\s*name)" + SEP + r"([^\n]+)",
    I,
)
BUYER_NAME = re.compile(
    r"(?:Tên\s*đơn\s*v[iị](?:\s*mua(?:\s*hàng)?)?|Đơn\s*v[iị](?:\s*mua(?:\s*hàng)?)?|Tên\s*công\s*ty|Tên\s*khách\s*hàng"
    r"|(?<!Họ )Tên\s*người\s*mua(?:\s*hàng)?|Công\s*ty|Company'?s?\s*name|Co\.\s*name|CusName)" + SEP + r"([^\n]+)",
    I,
)
ORG_WORDS = re.compile(
    r"CÔNG\s*TY|CHI\s*NHÁNH|TẬP\s*ĐOÀN|NGÂN\s*HÀNG|HỘ\s*KINH\s*DOANH|CỬA\s*HÀNG|KHÁCH\s*SẠN|NHÀ\s*HÀNG|TRUNG\s*TÂM"
    r"|HỢP\s*TÁC\s*XÃ|DOANH\s*NGHIỆP|BỆNH\s*VIỆN|TRƯỜNG",
    I,
)
# Nhãn trường khác hay dính vào cuối giá trị trong text layer ("Hà NộiMã số thuế(Tax code): ...")
TRAILING_LABEL = re.compile(
    r"\s*(?:Mã\s*số\s*thuế|MST\b|Điện\s*thoại|Đ\.?T\b|Tel\b|Email|E-mail|Fax|Website|Số\s*tài\s*khoản|STK\b|Ngân\s*hàng"
    r"|Hình\s*thức\s*thanh\s*toán|Thời\s*hạn|Đồng\s*tiền|Mã\s*(?:đơn\s*vị|quan\s*hệ|CQT|khách)|Ký\s*hiệu|Số\s*\(|Hotline"
    r"|Căn\s*cước|CCCD|Số\s*hộ\s*chiếu|Ghi\s*chú|Số\s*tham\s*chiếu|Loại\s*tiền|www\.|https?:|Thành\s*tiền|HÓA\s*ĐƠN|HOÁ\s*ĐƠN"
    r"|Ký\s*bởi|Mã\s*tra\s*cứu).*$",
    I,
)
CONT_STOP = re.compile(
    r"[:：]|^(?:Điện\s*thoại|Tel|Email|Fax|Website|Hotline|STK|Số\s*tài\s*khoản|Mã\s*số|MST|HÓA\s*ĐƠN|HOÁ\s*ĐƠN|\(|STT)", I
)

AMOUNT = re.compile(r"(?<![\w.,])-?\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?(?![\d])|(?<![\w.,])-?\d+(?:[.,]\d{1,2})?(?![\d%])")
AMOUNT_LINE = re.compile(r"^[\s\d.,()%-]+$")
RATE_PREFIX = re.compile(r"[^\d\n]{0,15}?\d{1,2}\s*%")

TOTAL_ANCHORS = {
    "total_payment": (
        r"tổng\s*(?:cộng\s*)?(?:số\s*)?tiền\s*(?:phải\s*)?thanh\s*toán", r"tổng\s*cộng\s*thanh\s*toán",
        r"tổng\s*cộng\s*(?:phải\s*)?thanh\s*toán", r"tổng\s*thanh\s*toán", r"thành\s*tiền\s*có\s*thuế", r"total\s*payment", r"grand\s*total", r"tổng\s*cộng\s*tiền(?!\s*(?:hàng|thuế|chiết))",
        r"total\s*amount(?:\s*with\s*VAT|\s*including)",
    ),
    "total_before_tax": (
        r"tổng\s*tiền\s*trước\s*thuế", r"cộng\s*tiền\s*hàng", r"(?:cộng|tổng)\s*(?:cộng\s*)?tiền\s*(?:hàng\s*)?chưa\s*(?:có\s*)?thuế",
        r"tổng\s*(?:cộng\s*)?tiền\s*hàng", r"thành\s*tiền\s*(?:trước|chưa)\s*(?:có\s*)?thuế", r"total\s*(?:amount\s*)?(?:excl|before|without)",
    ),
    "total_tax": (
        r"(?:tổng|cộng)\s*(?:cộng\s*)?tiền\s*thuế(?:\s*GTGT)?", r"tiền\s*thuế\s*GTGT", r"thuế\s*GTGT\s*\(VAT\s*amount",
        r"VAT\s*amount", r"tiền\s*thuế",
    ),
    "total_discount": (r"(?:tổng|cộng)\s*(?:cộng\s*)?tiền\s*chiết\s*khấu", r"chiết\s*khấu\s*thương\s*mại", r"tiền\s*chiết\s*khấu"),
}  # fmt: skip
WORDS_LINE = re.compile(r"bằng\s*chữ|in\s*words|viết\s*bằng", I)
RATE = re.compile(r"(?<![\d.,])(0|5|8|10)\s*%|\b(KCT|KKKNT)\b")


class AnchorRegex:
    name = "m1b"

    def extract(self, doc: Document) -> Invoice:
        return extract_text(doc.text)


# ---------------------------------------------------------------- tiện ích

def _lines(text: str) -> list[str]:
    return [ln for ln in (clean_text(x) for x in text.split("\n")) if ln]


def _clean_value(v: str | None) -> str | None:
    if v is None:
        return None
    v = TRAILING_LABEL.sub("", v)
    v = re.sub(r"\s*\(\s*\)\s*", " ", v)
    return clean_text(v.strip(" :-,;")) or None


def _decimal_sep(text: str) -> str:
    """Dấu thập phân của tài liệu: '.' nếu số dùng dấu phẩy ngăn nghìn ("1,024,873"), ngược lại ','."""
    vn = len(re.findall(r"\d\.\d{3}(?!\d)", text))
    en = len(re.findall(r"\d,\d{3}(?!\d)", text))
    return "." if en > vn else ","


def _amounts(s: str, sep: str) -> list[float]:
    return [x for x in (parse_amount(m, decimal_sep=sep) for m in AMOUNT.findall(s)) if x is not None]


# ---------------------------------------------------------------- từng nhóm trường

def find_series(text: str) -> tuple[str | None, str | None]:
    """(template_code, series). TT78: "1C22TYA" → ("1", "C22TYA"); TT32: mẫu số "01GTKT0/001" + ký hiệu "HT/22E"."""
    template = None
    m = TEMPLATE.search(text)
    if m and re.fullmatch(r"\d|\d{2}[A-Z]{4}\d/\d{3}", m[1]):
        template = m[1]
    for m in SERIES.finditer(text):
        v = m[1]
        t78 = TT78_SERIES.fullmatch(v)
        if t78:
            return t78[1] or template, t78[2]
        if re.fullmatch(r"[A-Z]{2}/\d{2}[A-Z]", v):
            return template, v
    m = TT78_SERIES.search(text)
    if m:
        return m[1] or template, m[2]
    return template, None


def find_number(text: str) -> str | None:
    for pat in (NUMBER, NUMBER_EN):
        m = pat.search(text)
        if m:
            return m[1]
    return None


def find_date(text: str):
    for m in DATE_ANCHOR.finditer(text):
        d = parse_date(text[m.start() : m.start() + 90])
        if d:
            return d
    for ln in _lines(text)[:40]:
        d = parse_date(ln)
        if d:
            return d
    return None


def find_tax_codes(text: str, buyer_start: int) -> tuple[str | None, str | None]:
    """(MST người bán, MST người mua): MST đầu tiên có anchor trước/sau vị trí khối người mua."""
    found = []
    for m in MST_ANCHOR.finditer(text):
        mst = normalize_tax_code(m[1])
        if not mst:
            continue
        line = text[text.rfind("\n", 0, m.start()) + 1 : text.find("\n", m.end())]
        found.append((m.start(), mst, bool(PROVIDER_HINT.search(line))))
    sellers = [(p, t) for p, t, prov in found if p < buyer_start and not prov]
    buyers = [(p, t) for p, t, prov in found if p >= buyer_start and not prov]
    seller = next((t for _, t in sellers if is_valid_tax_code(t)), sellers[0][1] if sellers else None)
    buyer = buyers[0][1] if buyers else None
    if seller is None:  # không có khối người bán rõ ràng: MST hợp lệ đầu tiên khác người mua
        seller = next((t for _, t, prov in found if not prov and t != buyer and is_valid_tax_code(t)), None)
    return seller, buyer


def _value_with_continuation(text: str, m: re.Match) -> str | None:
    """Giá trị sau anchor + tối đa 2 dòng nối tiếp không có nhãn (địa chỉ xuống dòng).

    Nếu sau nhãn không có gì (text layer đặt nhãn giữa hai nửa địa chỉ, vd. "Thành phố / Địa chỉ (Address): / Hà Nội"
    trên ba dòng), lấy dòng ngay trước nhãn + dòng ngay sau.
    """
    v = clean_text(TRAILING_LABEL.sub("", m[1])) or ""
    after = [x for x in (clean_text(y) for y in text[m.end() :].split("\n")[1:5]) if x]  # bỏ dòng trống (MISA)
    if not v:
        before = clean_text(text[: text.rfind("\n", 0, m.start())].rsplit("\n", 1)[-1]) or ""
        nxt = after[0] if after else ""
        parts = [x for x in (before, nxt) if x and not CONT_STOP.search(x)]
        return _clean_value(" ".join(parts)) if parts else None
    for nxt in after[:2]:
        if not nxt or CONT_STOP.search(nxt) or len(nxt) > 90 or _is_upper(nxt) and not _is_upper(v):
            break
        v = f"{v} {nxt}"
        if not nxt.rstrip().endswith((",", "-")):
            break
    return _clean_value(v)


def _is_upper(ln: str) -> bool:
    letters = [c for c in ln if c.isalpha()]
    return bool(letters) and sum(c.isupper() for c in letters) / len(letters) > 0.8


def _name_line(ln: str) -> bool:
    """Dòng có thể là một phần tên đơn vị: chữ hoa, không có nhãn trường, không phải tiêu đề HĐ."""
    return ":" not in ln and "HÓA ĐƠN" not in ln.upper() and _is_upper(ln) and len(ln) < 120


def find_seller_name(text: str, buyer_start: int, seller_mst_pos: int | None) -> str | None:
    head = text[:buyer_start]
    m = SELLER_NAME.search(head)
    if m and _clean_value(m[1]):
        v = m[1]
        nxt = clean_text(text[m.end() :].split("\n")[1] if "\n" in text[m.end() :] else "")
        if _is_upper(v) and nxt and _name_line(nxt) and not ORG_WORDS.match(nxt) and len(nxt) < 60:
            v = f"{v} {nxt}"  # tên dài xuống dòng
        return _clean_value(v)
    # Không có nhãn: các dòng chữ hoa ngay trên dòng MST người bán, dừng ở dòng bắt đầu bằng từ chỉ tổ chức
    end = text.rfind("\n", 0, seller_mst_pos) if seller_mst_pos is not None else buyer_start
    lines = [x for x in (clean_text(y) for y in text[: max(end, 0)].split("\n")) if x]
    picked: list[str] = []
    for ln in reversed(lines[-6:]):
        if _name_line(ln):
            picked.insert(0, ln)
            if ORG_WORDS.match(ln):
                break
        elif picked:
            break
    name = " ".join(picked)
    return _clean_value(name) if ORG_WORDS.search(name) else None


def find_buyer_name(text: str, buyer_start: int) -> str | None:
    for m in BUYER_NAME.finditer(text, buyer_start):
        v = _clean_value(m[1])
        if v:
            return v
    return None


def find_address(text: str, start: int, end: int | None = None) -> str | None:
    m = ADDRESS.search(text, start, end if end is not None else len(text))
    return _value_with_continuation(text, m) if m else None


def find_payment(text: str) -> str | None:
    m = PAYMENT.search(text)
    return _clean_value(m[1]) if m else None


def find_tax_authority_code(text: str) -> str | None:
    m = CQT.search(text)
    return m[1] if m else None


def _anchor_values(lines: list[str], pat: re.Pattern, sep: str, skip_rate: bool, look_back: bool) -> list[float] | None:
    """Số tiền gắn với lần xuất hiện CUỐI của anchor: cùng dòng (sau anchor, trước phần "bằng chữ"),
    hoặc dòng chỉ gồm số trong 3 dòng kế tiếp / dòng ngay trước (nếu `look_back`)."""
    hit = None
    for i, ln in enumerate(lines):
        m = pat.search(ln)
        if not m:
            continue
        tail = ln[m.end() :]
        w = WORDS_LINE.search(tail)
        tail = tail[: w.start()] if w else tail
        if skip_rate and RATE_PREFIX.match(tail):
            continue  # dòng theo từng thuế suất ("Tổng tiền thuế GTGT 10%: 32.000")
        vals = _amounts(tail, sep)
        if not vals:
            for nxt in lines[i + 1 : i + 4]:
                if nxt and AMOUNT_LINE.match(nxt):
                    vals = _amounts(nxt, sep)
                    break
        if not vals and look_back and i and AMOUNT_LINE.match(lines[i - 1] or "x"):
            vals = _amounts(lines[i - 1], sep)
        if vals:
            hit = vals
    return hit


def _best_triple(lines: list[str], sep: str) -> tuple[float, float, float] | None:
    """Dòng có ba số cuối a + b = c (trước thuế, thuế, thanh toán); chọn c lớn nhất (dòng hàng cũng thỏa nhưng nhỏ hơn)."""
    best = None
    for ln in lines:
        if WORDS_LINE.search(ln):
            continue
        vals = _amounts(re.sub(r"\d{1,2}\s*%", " ", ln), sep)
        if len(vals) < 3:
            continue
        a, b, c = vals[-3:]
        # thuế ≤ 11% tiền trước thuế (thuế suất cao nhất 10%) — loại ngày tháng, số lượng, (0, tổng, tổng)
        plausible = c >= 1000 and a > 0 and 0 <= b <= 0.11 * a + 1 and abs(a + b - c) <= 1
        if plausible and (best is None or c > best[2]):
            best = (a, b, c)
    return best


def find_totals(text: str) -> dict[str, float | None]:
    """Ba tổng tiền + chiết khấu: anchor → bộ ba a + b = c → suy ra bằng phép cộng/trừ."""
    sep = _decimal_sep(text)
    lines = [clean_text(x) or "" for x in text.split("\n")]

    def first_hit(fname: str, skip_rate: bool, look_back: bool = False) -> list[float] | None:
        for a in TOTAL_ANCHORS[fname]:
            vals = _anchor_values(lines, re.compile(a, I), sep, skip_rate, look_back)
            if vals:
                return vals
        return None

    pay_v = first_hit("total_payment", skip_rate=False, look_back=True)
    before_v = first_hit("total_before_tax", skip_rate=True)
    tax_v = first_hit("total_tax", skip_rate=True)
    disc_v = first_hit("total_discount", skip_rate=False)
    pay = pay_v[-1] if pay_v else None
    before = before_v[0] if before_v else None
    pay = pay if pay is None or pay >= 100 else None  # số lặt vặt (STT, số lượng) bắt nhầm sau anchor
    before = before if before is None or before >= 100 else None
    tax = tax_v[-1] if tax_v else (before_v[1] if before_v and len(before_v) == 2 else None)

    triple = _best_triple(lines, sep)
    if triple and (pay is None or abs(triple[2] - pay) <= 1):
        pay = triple[2]
        if before is None or tax is None or abs(before + tax - pay) > 2:
            before, tax = triple[0], triple[1]
    if before is None and pay is not None and tax is not None:
        before = pay - tax
    elif tax is None and pay is not None and before is not None and pay >= before:
        tax = pay - before
    elif pay is None and before is not None and tax is not None:
        pay = before + tax
    disc = disc_v[-1] if disc_v else None
    return {"total_before_tax": before, "total_tax": tax, "total_discount": disc or None, "total_payment": pay}


def find_tax_breakdown(text: str, before: float | None, tax: float | None) -> list[TaxBreakdown]:
    """Chỉ khi HĐ có đúng một thuế suất: một dòng (thuế suất, tiền trước thuế, tiền thuế)."""
    rates = {normalize_tax_rate(m[1] or m[2]) for m in RATE.finditer(text)}
    if len(rates) != 1 or before is None:
        return []
    return [TaxBreakdown(tax_rate=rates.pop(), taxable_amount=before, tax_amount=tax)]


# ---------------------------------------------------------------- ghép lại

def extract_text(text: str) -> Invoice:
    first = text.split("\f")[0]
    bm = BUYER_ANCHOR.search(first)
    buyer_start = bm.start() if bm else len(first)
    template, series = find_series(first)
    seller_tax, buyer_tax = find_tax_codes(first, buyer_start)
    seller_pos = next((m.start() for m in MST_ANCHOR.finditer(first) if normalize_tax_code(m[1]) == seller_tax), None)
    seller_name = find_seller_name(first, buyer_start, seller_pos)
    seller_addr = find_address(first, 0, buyer_start)
    totals = find_totals(text)
    return Invoice(
        template_code=template,
        series=series,
        number=find_number(first),
        issue_date=find_date(first),
        tax_authority_code=find_tax_authority_code(first),
        seller_name=seller_name,
        seller_tax_code=seller_tax,
        seller_address=seller_addr,
        buyer_name=find_buyer_name(first, buyer_start),
        buyer_tax_code=buyer_tax,
        buyer_address=find_address(first, buyer_start),
        payment_method=find_payment(first),
        currency="USD" if re.search(r"(?:Đồng\s*tiền|Loại\s*tiền|Currency)[^\n]{0,30}USD", text, I) else "VND",
        **totals,
        tax_breakdown=find_tax_breakdown(text, totals["total_before_tax"], totals["total_tax"]),
        items=[],
    )
