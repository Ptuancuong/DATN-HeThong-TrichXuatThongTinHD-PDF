"""M1a: trích xuất theo mẫu ("cắt và gán khung") trên text layer có tọa độ.

Mỗi mẫu (`templates/*.yaml`) mô tả **một bố cục** của một nền tảng HĐĐT:
  - `match`: nhận diện mẫu — nền tảng (`manifest.csv`), phần mềm tạo PDF, cụm chữ bắt buộc / cấm.
  - `fields`: trường header; mỗi trường gắn với **nhãn in sẵn của mẫu** và vùng lấy giá trị:
      `label` (regex) → lấy cụm chữ liền bên phải nhãn trên cùng dòng (dừng ở khoảng trống lớn = sang cột khác);
      `value` (regex) lọc giá trị trong vùng; `zone: seller|buyer` giới hạn theo khối người bán / người mua;
      `line` (regex) → lấy cả dòng; `line_above` (regex) → lấy dòng ngay trên dòng khớp; `wrap` → nối dòng dưới.
  - `table`: bảng hàng hóa — dòng tiêu đề (`header`), tiêu đề cột → trường (`columns`), điểm kết thúc (`end`).
    Biên cột tính từ vị trí x của tiêu đề cột trên chính hóa đơn (vị trí dọc trôi theo độ dài phần đầu).
  - `totals`, `breakdown`, `single_rate`: tổng tiền theo nhãn; số lấy theo thứ tự trái → phải bên phải nhãn.
HĐ không khớp mẫu nào → trả Invoice rỗng (điểm yếu cố hữu của cách làm theo mẫu, cần đo trên người bán mới).
Mẫu chỉ được viết từ tập dev.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from src.ingest.pdf_text import Word
from src.normalize import clean_text, normalize_tax_code, normalize_tax_rate, parse_amount, parse_date
from src.schema import Invoice, LineItem, TaxBreakdown

TEMPLATE_DIR = Path(__file__).parent / "templates"
AMOUNT = re.compile(r"(?<![\d%])-?\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,4})?(?![\d%])|(?<![\d.,%])-?\d+(?:[.,]\d{1,4})?(?![\d.,]*\s*%)")
SERIES = re.compile(r"(?<![A-Za-z0-9])([1-6])?\s*([CK]\d{2}[A-Z]{2,4})(?![A-Za-z0-9])")  # chặn biên: không dính chữ sau
GAP = 14.0  # khoảng trống ngang (pt) coi là sang cột/vùng khác


@dataclass
class Line:
    page: int
    y: float  # tâm dọc
    words: list[Word]

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)

    def after(self, x: float, gap: float = GAP) -> str:
        """Cụm chữ liền mạch bắt đầu từ hoành độ x (dừng ở khoảng trống > gap)."""
        ws = [w for w in self.words if w.x0 >= x - 1]
        out = []
        for w in ws:
            if out and w.x0 - out[-1].x1 > gap:
                break
            out.append(w)
        return " ".join(w.text for w in out)


def group_lines(words: list[Word], tol: float = 4.0) -> list[Line]:
    """Gom từ thành dòng theo trang và tâm dọc (sai lệch ≤ tol pt)."""
    lines: list[Line] = []
    for w in sorted(words, key=lambda w: (w.page, (w.y0 + w.y1) / 2, w.x0)):
        yc = (w.y0 + w.y1) / 2
        if lines and lines[-1].page == w.page and abs(lines[-1].y - yc) <= tol:
            lines[-1].words.append(w)
        else:
            lines.append(Line(w.page, yc, [w]))
    for ln in lines:
        ln.words.sort(key=lambda w: w.x0)
    return lines


def after_label(line: Line, m: re.Match, gap: float = GAP, first_gap: float = 60.0) -> str:
    """Vùng giá trị ngay sau nhãn trên cùng dòng: phần còn lại của từ chứa cuối nhãn (nhãn dính giá trị, vd "hàng:CÔNG")
    rồi các từ kế tiếp cho tới khoảng trống > gap (sang cột khác); từ đầu tiên được phép cách xa hơn (first_gap)."""
    pos = 0
    for k, w in enumerate(line.words):
        start = line.text.find(w.text, pos)
        if start + len(w.text) >= m.end():
            break
        pos = start + len(w.text)
    else:
        return ""
    out = [w.text[m.end() - start:]] if w.text[m.end() - start:].strip(" :") else []
    last = w.x1
    for w2 in line.words[k + 1:]:
        if w2.x0 - last > (gap if out else first_gap):
            break
        out.append(w2.text)
        last = w2.x1
    return " ".join(out)


@dataclass
class Template:
    name: str
    spec: dict
    match: dict = field(init=False)

    def __post_init__(self):
        self.match = self.spec.get("match", {})

    def matches(self, platform: str | None, producer: str | None, text: str) -> bool:
        m = self.match
        if "platform" in m and platform != m["platform"]:
            return False
        if "producer" in m and not re.search(m["producer"], producer or ""):
            return False
        low = text.lower()
        if any(s.lower() not in low for s in m.get("require", [])):
            return False
        return not any(s.lower() in low for s in m.get("forbid", []))


def load_templates(directory: Path = TEMPLATE_DIR) -> list[Template]:
    out = []
    for p in sorted(directory.glob("*.yaml")):
        spec = yaml.safe_load(p.read_text(encoding="utf-8"))
        out.append(Template(spec.get("name", p.stem), spec))
    return out


# ---------------------------------------------------------------- trích theo mẫu


def _zones(lines: list[Line], spec: dict) -> dict[str, list[Line]]:
    """Khối người bán / người mua trên trang 1, ngăn bởi dòng khớp `buyer_anchor`."""
    first = [ln for ln in lines if ln.page == 0]
    pat = re.compile(spec.get("buyer_anchor", r"người mua"), re.I)
    k = next((i for i, ln in enumerate(first) if pat.search(ln.text)), len(first))
    return {"seller": first[:k], "buyer": first[k:], "all": first}


def _field(lines: list[Line], fs: dict) -> str | None:
    if "line" in fs:
        pat = re.compile(fs["line"], re.I)
        ln = next((ln for ln in lines if pat.search(ln.text)), None)
        return ln.text if ln else None
    if "line_above" in fs:
        pat = re.compile(fs["line_above"], re.I)
        i = next((i for i, ln in enumerate(lines) if pat.search(ln.text)), None)
        return lines[i - 1].text if i else None
    pat = re.compile(fs["label"], re.I)
    for i, ln in enumerate(lines):
        m = pat.search(ln.text)
        if not m:
            continue
        val = after_label(ln, m, fs.get("gap", GAP)).lstrip(" :").strip()
        if fs.get("wrap") and i + 1 < len(lines):
            nxt = lines[i + 1]
            # dòng nối: ngay bên dưới, thụt vào thẳng cột giá trị (không phải dòng nhãn khác / chữ của bảng)
            aligned = ln.words[0].x0 + 20 < nxt.words[0].x0 < ln.words[0].x0 + 150
            cont = val.rstrip().endswith(",") and abs(nxt.words[0].x0 - ln.words[0].x0) < 3  # tràn về lề trái sau dấu phẩy
            if nxt.page == ln.page and nxt.y - ln.y < 16 and (aligned or cont) and not re.search(r":", nxt.text):
                val = f"{val} {nxt.text}"
        if not val and fs.get("above") and i > 0:  # giá trị in lệch lên dòng trên nhãn → từ cuối của dòng trên
            val = lines[i - 1].words[-1].text
        if "value" in fs:
            vm = re.search(fs["value"], val, re.I)
            if not vm:
                continue
            val = vm.group(0)
        if val:
            return val
    return None


def _num(s: str | None, sep: str) -> float | None:
    """Số tiền / số lượng; chuỗi không đọc được (vd. nhiều số dính liền) → None thay vì lỗi."""
    try:
        return parse_amount(s, decimal_sep=sep) if s and AMOUNT.search(s) else None
    except ValueError:
        return None


def _amounts(s: str, sep: str) -> list[float]:
    return [v for v in (_num(t, sep) for t in AMOUNT.findall(s)) if v is not None]


def _right_of(ln: Line, pat: re.Pattern) -> str | None:
    m = pat.search(ln.text)
    return after_label(ln, m, gap=1e9, first_gap=1e9) if m else None


def _table(lines: list[Line], spec: dict, sep: str) -> list[LineItem]:
    """Cắt bảng hàng hóa theo cột: biên cột = trung điểm giữa tâm các tiêu đề cột."""
    head_pat, end_pat = re.compile(spec["header"], re.I), re.compile(spec["end"], re.I)
    items: list[LineItem] = []
    i = 0
    while i < len(lines):
        if not head_pat.search(lines[i].text):
            i += 1
            continue
        head = lines[i]
        up, down = spec.get("head_up", 10), spec.get("head_down", 10)  # vùng tiêu đề bảng (pt) trên / dưới dòng STT
        block = [w for ln in lines if ln.page == head.page and -up <= ln.y - head.y <= down for w in ln.words]
        cols = _columns(block, spec["columns"])
        rows, j = [], i + 1 + spec.get("skip", 0)
        while j < len(lines) and lines[j].page == head.page and not end_pat.search(lines[j].text):
            skip = spec.get("skip_rows")
            if lines[j].y - head.y > down and not (skip and re.search(skip, lines[j].text, re.I)):
                rows.append(lines[j])
            j += 1
        items += _rows(rows, cols, sep)
        if j < len(lines) and end_pat.search(lines[j].text):
            break
        i = j
    return items


def _columns(block: list[Word], colspec: dict) -> list[tuple[str, float, float]]:
    """Gom từ trong vùng tiêu đề thành cụm theo trục x, khớp tên cột → (trường, x trái, x phải) của tiêu đề."""
    clusters: list[list[Word]] = []
    for w in sorted(block, key=lambda w: w.x0):
        if clusters and w.x0 <= max(c.x1 for c in clusters[-1]) + 4:
            clusters[-1].append(w)
        else:
            clusters.append([w])
    found = []
    for name, pat in colspec.items():
        rx = re.compile(pat, re.I)
        for c in clusters:
            txt = " ".join(w.text for w in sorted(c, key=lambda w: (round(w.y0), w.x0)))
            if rx.search(txt):
                found.append((name, min(w.x0 for w in c), max(w.x1 for w in c)))
                break
    return sorted(found, key=lambda t: t[1])


def _rows(rows: list[Line], cols: list[tuple[str, float, float]], sep: str) -> list[LineItem]:
    if not cols:
        return []
    # biên cột = giữa khoảng trống của hai tiêu đề kề nhau (chữ trong ô thường lệch trái/phải so với tiêu đề)
    bounds = [(cols[k][2] + cols[k + 1][1]) / 2 for k in range(len(cols) - 1)]

    def col_of(w: Word) -> str:
        k = sum((w.x0 + w.x1) / 2 > b for b in bounds)
        if cols[k][0] == "line_no" and not w.text.isdigit() and k + 1 < len(cols):
            k += 1  # cột STT chỉ nhận số; chữ lấn sang là đầu tên hàng
        return cols[k][0]

    # dòng có STT là số nguyên mở một mặt hàng; dòng khác gắn vào mặt hàng có STT gần nhất theo trục dọc
    anchors, stt_of = [], {}
    for r in rows:
        stt = " ".join(w.text for w in r.words if col_of(w) == "line_no")
        if re.fullmatch(r"\d{1,3}", stt.strip()):
            anchors.append(r)
            stt_of[id(r)] = int(stt)
    if not anchors:
        return []
    cells: dict[int, dict[str, list[str]]] = {id(a): {} for a in anchors}
    for r in rows:
        if r not in anchors and not any(col_of(w) == "name" for w in r.words):
            continue
        a = min(anchors, key=lambda a: (abs(a.y - r.y), a.y))
        for w in r.words:
            cells[id(a)].setdefault(col_of(w), []).append(w.text)
    out = []
    for a in anchors:
        c = {k: " ".join(v) for k, v in cells[id(a)].items()}
        num = lambda k: _num(c.get(k), sep)  # noqa: E731
        out.append(LineItem(line_no=stt_of[id(a)], kind=1, name=clean_text(c.get("name")) or None,
                            unit=clean_text(c.get("unit")) or None, quantity=num("quantity"), unit_price=num("unit_price"),
                            amount=num("amount"), tax_rate=normalize_tax_rate(c.get("tax_rate"))))  # fmt: skip
    return out


def extract_with(tpl: Template, words: list[Word]) -> Invoice:
    spec, sep = tpl.spec, tpl.spec.get("decimal_sep", ",")
    if "ignore_right" in spec:  # chữ dọc / ghi chú ở lề phải của mẫu (vd. Thái Sơn) — không thuộc nội dung HĐ
        words = [w for w in words if w.x0 < spec["ignore_right"]]
    lines = group_lines(words)
    zones = _zones(lines, spec)
    raw = {}
    for name, fs in spec.get("fields", {}).items():
        for alt in fs if isinstance(fs, list) else [fs]:  # nhiều cách viết nhãn trong cùng mẫu → thử lần lượt
            v = _field(zones[alt.get("zone", "all")], alt)
            if v:
                raw[name] = clean_text(v)
                break

    inv = Invoice()
    if raw.get("series"):
        m = SERIES.search(raw["series"])
        if m:
            inv.template_code, inv.series = m.group(1), m.group(2)
    if raw.get("template_code"):
        inv.template_code = re.sub(r"\D", "", raw["template_code"])[:1] or inv.template_code
    if raw.get("number"):
        inv.number = re.sub(r"\D", "", raw["number"]) or None
    inv.issue_date = parse_date(re.sub(r"\s*/\s*", "/", raw["issue_date"]) if raw.get("issue_date") else None)
    inv.tax_authority_code = raw.get("tax_authority_code")
    for f in ("seller_name", "seller_address", "buyer_name", "buyer_address", "payment_method"):
        setattr(inv, f, raw.get(f))
    for f in ("seller_tax_code", "buyer_tax_code"):
        setattr(inv, f, normalize_tax_code(raw.get(f)))

    for tot in spec.get("totals", []):
        pat = re.compile(tot["label"], re.I)
        for k, ln in enumerate(lines):
            rest = _right_of(ln, pat)
            vals = _amounts(rest, sep) if rest else []
            if rest is not None and not vals and tot.get("above") and k > 0:  # số in ở dòng ngay trên nhãn
                vals = _amounts(lines[k - 1].text, sep)[-len(tot["fields"]):]
            if vals:
                fields = tot["fields"]
                if tot.get("align") == "right":  # số canh phải: thiếu thì gán cho các trường cuối, thừa thì lấy các số cuối
                    fields, vals = fields[-len(vals):], vals[-len(fields):]
                for f, v in zip(fields, vals):
                    if getattr(inv, f) is None:
                        setattr(inv, f, v)
                break

    if "breakdown" in spec:
        # một hoặc nhiều nhãn theo thuế suất; các nhãn cùng thuế suất gộp vào một dòng (vd. "chịu thuế 8%" + "thuế GTGT 8%")
        rows: dict[str, dict] = {}
        for bd in spec["breakdown"] if isinstance(spec["breakdown"], list) else [spec["breakdown"]]:
            pat = re.compile(bd["label"], re.I)
            for ln in lines:
                m = pat.search(ln.text)
                rest = _right_of(ln, pat) if m else None
                vals = _amounts(rest, sep) if rest else []
                if m and vals:
                    row = rows.setdefault(normalize_tax_rate(m.group(1)), {})
                    for f, v in zip(bd["fields"], vals):
                        row.setdefault(f, v)
        inv.tax_breakdown = [TaxBreakdown(tax_rate=r, **v) for r, v in rows.items()]
    rate = None
    if "single_rate" in spec:
        pat = re.compile(spec["single_rate"], re.I)
        m = next((m for ln in lines if (m := pat.search(ln.text))), None)
        rate = normalize_tax_rate(m.group(1)) if m else None
        if rate and not inv.tax_breakdown:
            inv.tax_breakdown = [TaxBreakdown(tax_rate=rate, taxable_amount=inv.total_before_tax, tax_amount=inv.total_tax)]

    if "table" in spec:
        inv.items = _table(lines, spec["table"], sep)
        rates = {r.tax_rate for r in inv.tax_breakdown if r.tax_rate} | ({rate} if rate else set())
        if len(rates) == 1:  # thuế suất in một lần → điền cho từng dòng (cùng quy ước nhãn)
            for it in inv.items:
                it.tax_rate = it.tax_rate or next(iter(rates))
        item_rates = {it.tax_rate for it in inv.items if it.tax_rate}
        if not inv.tax_breakdown and len(item_rates) == 1 and inv.total_before_tax is not None:
            # bảng tổng hợp thuế không in riêng → một dòng theo thuế suất duy nhất (cùng quy ước nhãn)
            inv.tax_breakdown = [TaxBreakdown(tax_rate=item_rates.pop(), taxable_amount=inv.total_before_tax,
                                              tax_amount=inv.total_tax)]
    return inv
