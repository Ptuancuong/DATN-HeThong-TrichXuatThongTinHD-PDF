"""Sinh báo cáo tiến độ lần 1 (Word) gửi GV: luồng xử lý, tiền xử lý, trực quan hóa dữ liệu.

Mọi con số đọc từ manifest / doc_features / nhãn XML, không chép tay.
Chạy sau build_manifest, profiling, viz:  python -m src.report_docx
Đầu ra: reports/bao_cao_lan1_tien_xu_ly.docx
"""
from __future__ import annotations

import json
from datetime import date

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from src import config
from src.profiling import FIELD_LABELS, dedup_funnel, label_null_rates
from src.schema import Invoice
from src.viz import FIG_DIR

OUT_PATH = config.REPORTS_DIR / "bao_cao_lan1_tien_xu_ly.docx"
FONT = "Times New Roman"
DOC_TYPE_VI = {
    "error_notice": "thông báo sai sót",
    "scanned": "bản scan (không có text layer)",
    "encrypted": "PDF có mật khẩu",
    "shipping_label": "vận đơn",
    "minutes": "biên bản điều chỉnh",
}


class Report:
    """Bọc python-docx: đánh số hình/bảng tự động, định dạng thống nhất."""

    def __init__(self) -> None:
        self.doc = Document()
        self.n_fig = 0
        self.n_tab = 0
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.left_margin, sec.right_margin = Cm(3), Cm(2)
        sec.top_margin, sec.bottom_margin = Cm(2), Cm(2)
        styles = self.doc.styles
        normal = styles["Normal"]
        normal.font.name = FONT
        normal.font.size = Pt(13)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        normal.paragraph_format.space_after = Pt(6)
        normal.paragraph_format.line_spacing = 1.2
        for name, size in (("Title", 17), ("Heading 1", 15), ("Heading 2", 13.5), ("Heading 3", 13)):
            st = styles[name]
            st.font.name = FONT
            st.font.size = Pt(size)
            st.font.bold = True
            st.font.color.rgb = RGBColor(0x0B, 0x0B, 0x0B)
            st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
            st.element.rPr.rFonts.set(qn("w:ascii"), FONT)
            st.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
            for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):  # font theme đè lên font đặt tay
                st.element.rPr.rFonts.attrib.pop(qn(f"w:{attr}"), None)
            st.paragraph_format.space_before = Pt(12 if name != "Title" else 0)
            st.paragraph_format.space_after = Pt(6)

    def title(self, text: str) -> None:
        p = self.doc.add_paragraph(text, style="Title")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def h(self, text: str, level: int = 1) -> None:
        self.doc.add_heading(text, level=level)

    def p(self, *parts: str | tuple[str, str], align=WD_ALIGN_PARAGRAPH.JUSTIFY, style: str | None = None):
        """Đoạn văn; phần tử dạng ("b", text) in đậm, ("i", text) in nghiêng, ("c", text) font code."""
        par = self.doc.add_paragraph(style=style)
        par.alignment = align
        for part in parts:
            kind, text = part if isinstance(part, tuple) else ("", part)
            run = par.add_run(text)
            run.bold = kind == "b"
            run.italic = kind == "i"
            if kind == "c":
                run.font.name = "Consolas"
                run.font.size = Pt(11)
        return par

    def bullet(self, *parts: str | tuple[str, str]) -> None:
        self.p(*parts, style="List Bullet")

    def figure(self, name: str, caption: str, width_cm: float = 16) -> None:
        self.n_fig += 1
        self.doc.add_picture(str(FIG_DIR / f"{name}.png"), width=Cm(width_cm))
        self.doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap = self.p(("i", f"Hình {self.n_fig}. {caption}"), align=WD_ALIGN_PARAGRAPH.CENTER)
        for run in cap.runs:
            run.font.size = Pt(11.5)

    def table(self, caption: str, header: list[str], rows: list[list], widths_cm: list[float]) -> None:
        self.n_tab += 1
        cap = self.p(("b", f"Bảng {self.n_tab}. "), ("i", caption), align=WD_ALIGN_PARAGRAPH.CENTER)
        cap.paragraph_format.keep_with_next = True
        t = self.doc.add_table(rows=1 + len(rows), cols=len(header))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for r, values in enumerate([header, *rows]):
            for c, value in enumerate(values):
                cell = t.cell(r, c)
                cell.width = Cm(widths_cm[c])
                cell.text = ""
                run = cell.paragraphs[0].add_run(str(value))
                run.font.size = Pt(11)
                run.bold = r == 0
                cell.paragraphs[0].paragraph_format.space_after = Pt(0)
                cell.paragraphs[0].paragraph_format.line_spacing = 1.0
                if r == 0:
                    shade = OxmlElement("w:shd")
                    shade.set(qn("w:val"), "clear")
                    shade.set(qn("w:fill"), "E8F0FB")
                    cell._tc.get_or_add_tcPr().append(shade)
        self.doc.add_paragraph()

    def save(self) -> None:
        self.doc.save(OUT_PATH)


def _num(x: float, decimals: int = 0) -> str:
    """Định dạng số kiểu Việt Nam: 1.638 · 18,8."""
    s = f"{x:,.{decimals}f}"
    return s.replace(",", "\0").replace(".", ",").replace("\0", ".")


def _pct(n: int, total: int) -> str:
    return f"{_num(n / total * 100, 1)}%"


def build(manifest: pd.DataFrame, feats: pd.DataFrame, labels: list[Invoice]) -> Report:
    unique = manifest[manifest.dup_of.isna()]
    inv = unique[unique.doc_type == "invoice"]
    funnel = dedup_funnel(manifest)
    n_all, n_md5_left, n_unique, n = funnel["số tài liệu"].tolist()
    dropped = unique[unique.doc_type != "invoice"].doc_type.value_counts()
    # Cách đếm như eda.md: hóa đơn chưa đoán được MST người bán gộp thành một nhóm
    sellers = inv.seller_tax_code_guess.fillna("(không xác định)").value_counts()
    top_seller_share = sellers.iloc[0] / len(inv) * 100
    top10_share = sellers.head(10).sum() / len(inv) * 100
    pages = inv.n_pages.value_counts(normalize=True) * 100
    years = (int(inv.year_folder.min()), int(inv.year_folder.max()))
    missing = {f: int((feats[f"has_{f}"] == 0).sum()) for f in FIELD_LABELS}
    k_series = feats[feats.series_has_cqt_code == 0]
    k_no_code = int((k_series.has_tax_authority_code == 0).sum())
    legacy = int(feats.series_legacy.sum())
    legacy_no_code = int(((feats.series_legacy == 1) & (feats.has_tax_authority_code == 0)).sum())
    c_series = feats[feats.series_has_cqt_code == 1]
    c_no_code = int((c_series.has_tax_authority_code == 0).sum())
    before_tax_by_platform = feats[feats.has_total_before_tax == 0].platform.value_counts()
    nulls = label_null_rates(labels).set_index("field")
    n_platforms = inv.platform.nunique()
    n_groups = feats.platform_group.nunique()
    onehot = [c for c in feats.columns if c.startswith(("plat_", "kind_"))]
    by_year_kind = pd.crosstab(feats.year_folder, feats.series_kind)
    m_share_recent = by_year_kind.loc[by_year_kind.index >= 2025, "M"].sum() / (feats.year_folder >= 2025).sum() * 100
    recent_m = feats[(feats.series_kind == "M") & (feats.year_folder >= 2025)]
    winmart_m_share = (recent_m.platform == "self:winmart.vn").mean() * 100
    q = {c: int(feats[c].sum()) for c in feats.columns if c.startswith("q_")}

    r = Report()
    r.title("BÁO CÁO TIẾN ĐỘ LẦN 1")
    r.p(("b", "Tiền xử lý, trực quan hóa và luồng xử lý dữ liệu hóa đơn"), align=WD_ALIGN_PARAGRAPH.CENTER)
    r.p("Đề tài: Trích xuất thông tin hóa đơn GTGT điện tử dạng PDF — so sánh phương pháp truyền thống "
        "(template, anchor + regex) với LLM và phương pháp lai có kiểm tra ràng buộc kế toán",
        align=WD_ALIGN_PARAGRAPH.CENTER)
    r.p(f"Sinh viên: ……………………    ·    Ngày: {date.today():%d/%m/%Y}", align=WD_ALIGN_PARAGRAPH.CENTER)

    # ------------------------------------------------------------ 1
    r.h("1. Dữ liệu và cách hiểu bài toán tiền xử lý")
    r.p(f"Dữ liệu là hóa đơn GTGT đầu vào của CÔNG TY TNHH TIN HỌC NHẤT NAM (MST {config.BUYER_TAX_CODE}) "
        f"giai đoạn {years[0]}–{years[1]}, gồm ", ("b", f"{n_all} file PDF"),
        " (một phần nằm trong file ZIP kèm XML theo Thông tư 78/2021/TT-BTC), xếp theo thư mục năm/tháng.")
    r.p("Khác với dữ liệu dạng bảng, mỗi mẫu ở đây là một tài liệu PDF bán cấu trúc; đầu ra mong muốn là một bản ghi "
        "có cấu trúc (JSON theo schema ", ("c", "Invoice"), " bám sát các thẻ XML TT78). Vì vậy ba bước tiền xử lý "
        "được áp dụng như ở Bảng 1.")
    r.table(
        "Ba bước tiền xử lý: dữ liệu bảng thông thường và hóa đơn PDF",
        ["Bước", "Dữ liệu bảng thông thường", "Áp dụng cho hóa đơn PDF trong đề tài"],
        [
            ["Làm sạch", "Bỏ dòng trùng, ngoại lai, sửa định dạng",
             "Bỏ file trùng (MD5, trùng nội dung), loại tài liệu không phải hóa đơn; sửa lỗi ký tự của text layer "
             "(Unicode tổ hợp, soft hyphen, MST bị tách chữ số); chuẩn hóa số tiền, ngày, MST, thuế suất"],
            ["Giá trị thiếu", "Đếm NaN, điền bằng mean/mode/mô hình",
             "Đo tỉ lệ trường không xuất hiện trên hóa đơn; phân biệt thiếu hợp lệ theo quy định, thiếu suy ra được "
             "và thiếu do bố cục. Không điền giá trị (điền sai = bịa dữ liệu kế toán)"],
            ["Mã hóa", "One-hot / label encoding biến phân loại",
             "(a) mã hóa ký tự Unicode NFC, UTF-8; (b) mã hóa đầu ra thành JSON theo schema Invoice; "
             "(c) one-hot nền tảng HĐĐT, loại ký hiệu hóa đơn phục vụ thống kê và chia tập"],
        ],
        [2.6, 4.4, 9.0],
    )

    # ------------------------------------------------------------ 2
    r.h("2. Sơ đồ luồng xử lý dữ liệu")
    r.p("Hình 1 mô tả toàn bộ luồng từ dữ liệu gốc tới đánh giá. Các bước 1–9 đã cài đặt và chạy tự động bằng "
        "script (cột chữ nghiêng là module trong mã nguồn); bước 10–11 là kế hoạch các tuần tiếp theo. "
        "Dữ liệu gốc chỉ được đọc, mọi kết quả trung gian ghi vào thư mục riêng để tái lập được.")
    r.figure("00_flowchart", "Sơ đồ luồng xử lý dữ liệu", width_cm=14.5)

    # ------------------------------------------------------------ 3
    r.h("3. Tiền xử lý dữ liệu")
    r.h("3.1. Làm sạch", 2)
    r.p(f"Từ {n_all} file PDF, bỏ {n_all - n_md5_left} bản trùng byte (cùng một file lưu ở nhiều thư mục, hoặc PDF rời "
        f"trùng PDF trong ZIP), {n_md5_left - n_unique} bản trùng nội dung (cùng hóa đơn nhưng xuất file hai lần), "
        f"và {n_unique - n} tài liệu không phải hóa đơn: "
        + ", ".join(f"{v} {DOC_TYPE_VI.get(k, k)}" for k, v in dropped.items())
        + ". Còn lại ", ("b", f"{n} hóa đơn"), " dùng cho thực nghiệm (Hình 2).")
    r.figure("01_funnel", "Phễu làm sạch tài liệu")
    r.p("Text layer được đọc bằng PyMuPDF. Bảng 2 liệt kê các lỗi ký tự phát hiện trên text thô và cách xử lý; "
        "tất cả được gom vào một module chuẩn hóa dùng chung cho nhãn và mọi phương pháp, để độ đo phản ánh lỗi "
        "trích xuất chứ không phải khác biệt định dạng.")
    r.table(
        "Lỗi ký tự / định dạng trong text layer và cách xử lý",
        ["Vấn đề", "Số HĐ", "Ví dụ", "Cách xử lý"],
        [
            ["MST in tách từng chữ số", f"{q['q_spaced_tax_code']} ({_pct(q['q_spaced_tax_code'], n)})",
             "0 1 0 2 7 7 5 2 4 6", "Bỏ khoảng trắng, kiểm tra chữ số kiểm tra (checksum) MST"],
            ["Tiếng Việt Unicode tổ hợp (NFD)", f"{q['q_nfd']} ({_pct(q['q_nfd'], n)})",
             "“ộ” = o + dấu nặng + dấu mũ", "Chuẩn hóa NFC"],
            ["Soft hyphen U+00AD", f"{q['q_soft_hyphen']} ({_pct(q['q_soft_hyphen'], n)})", "0104918404­002",
             "Đổi thành “-”"],
            ["Mẫu số dính liền ký hiệu", f"{int(feats.template_in_series.sum())}", "1C22TAS",
             "Tách mẫu số “1” và ký hiệu “C22TAS”"],
            ["Tên người mua in không dấu", f"{int(feats.buyer_name_unaccented.sum())}", "CONG TY TNHH TIN HOC NHAT NAM",
             "So khớp mờ (ANLS) cho trường tên"],
            ["Số tiền nhiều định dạng", "—", "1.024.873 · 82.407,41 · 1,024,873.5", "Hàm đọc số tiền VN/EN thống nhất"],
            ["Ngày nhiều định dạng", "—", "Ngày 11 tháng 04 năm 2022 · 28/05/2024", "Chuẩn hóa về ISO yyyy-mm-dd"],
            ["Text hai cột bị dính", "1", "Ký hiệu: 1K24TDAKhê", "Hạn chế của text layer; xử lý bằng tọa độ bbox"],
        ],
        [4.2, 2.2, 4.8, 4.8],
    )
    r.figure("05_text_quality", "Số hóa đơn gặp từng loại lỗi ký tự trong text layer thô")
    r.p("Không hóa đơn nào có ký tự lỗi U+FFFD, ký tự vùng Private Use hay dấu hiệu font cũ TCVN3/VNI. "
        "Nghĩa là text layer của hóa đơn PDF số đủ tin cậy, không cần OCR (trừ "
        f"{int(dropped.get('scanned', 0))} bản scan đã loại).")

    r.h("3.2. Xử lý giá trị thiếu", 2)
    r.p(f"Với mỗi hóa đơn, kiểm tra từng trường của schema có xuất hiện trong text hay không: dò nhãn in sẵn theo mẫu "
        "TT78 (“Ký hiệu”, “Mã của CQT”, “Tổng tiền thanh toán”…, kể cả nhãn tiếng Anh) hoặc dò theo giá trị cố định "
        "của người mua (tên, MST, địa chỉ). Kết quả ở Hình 4; Hình 5 tách theo nền tảng phát hành.")
    r.figure("06_missing_fields", "Tỉ lệ hóa đơn không dò thấy từng trường")
    r.figure("07_missing_by_platform", "Tỉ lệ thiếu theo nền tảng HĐĐT (%)")
    r.p("Giá trị thiếu ", ("b", "không phân bố ngẫu nhiên"), " mà tập trung theo mẫu hóa đơn của từng nền tảng. "
        "Phân tích nguyên nhân cho ba nhóm (Bảng 3):")
    r.table(
        "Phân loại giá trị thiếu và cách xử lý",
        ["Loại thiếu", "Ví dụ trong dữ liệu", "Cách xử lý"],
        [
            ["Thiếu hợp lệ theo quy định",
             f"Mã CQT thiếu ở {missing['tax_authority_code']} HĐ: {k_no_code} HĐ ký hiệu loại K (không có mã), "
             f"{legacy_no_code} HĐ theo mẫu cũ TT32 (ký hiệu dạng “UR/22E”); không HĐ loại C nào thiếu "
             f"({c_no_code}/{len(c_series)})",
             "Nhãn = null; phương pháp trả null được tính là đúng"],
            ["Không in trên mẫu nhưng suy ra được",
             f"Tiền trước thuế thiếu ở {missing['total_before_tax']} HĐ ("
             + ", ".join(f"{k} {v}" for k, v in before_tax_by_platform.head(3).items())
             + "): mẫu chỉ in tiền theo từng thuế suất",
             "Không điền ở bước dữ liệu. Phương pháp lai (M4) được suy ra từ ràng buộc kế toán "
             "(tổng thanh toán − tiền thuế) và gắn cờ “suy ra”"],
            ["Thiếu do bố cục / nhãn khác",
             f"Thuế suất ghi “TS(%)”, bảng hàng không có tiêu đề cột chuẩn ({missing['items']} HĐ), "
             "text hai cột dính nhau",
             "Không phải dữ liệu thiếu mà là biến thể bố cục; chính là thách thức để so sánh rule-based và LLM"],
        ],
        [3.6, 7.0, 5.4],
    )
    r.p("Nguyên tắc: ", ("b", "không điền (impute) giá trị"),
        " bằng trung bình/mode như dữ liệu bảng, vì mỗi trường hóa đơn là số liệu kế toán có giá trị pháp lý; điền sai "
        "tương đương mô hình “bịa” dữ liệu. Trường không có được giữ là null trong schema, và độ đo phân biệt "
        "“null đúng” với “bỏ sót”.")
    discount_nulls = int(nulls.loc["total_discount", "n_null"])
    code_nulls = int(nulls.loc["tax_authority_code", "n_null"])
    r.p(f"Trong {len(labels)} nhãn sinh từ XML: chiết khấu thương mại null ở {discount_nulls}/{len(labels)} HĐ, "
        f"mã CQT null ở {code_nulls}/{len(labels)} HĐ, các trường còn lại đầy đủ. Ngoài ra nhiều mẫu in sẵn mọi dòng "
        "thuế suất (0%, 5%, 8%, 10%, KCT) với giá trị 0, nên khi so sánh phải phân biệt giá trị 0 với giá trị thiếu.")

    r.h("3.3. Mã hóa dữ liệu", 2)
    r.p(("b", "(a) Mã hóa ký tự. "), "Mọi text chuẩn hóa về Unicode NFC, lưu UTF-8 (CSV dùng UTF-8 có BOM để Excel "
        "hiển thị đúng tiếng Việt); các trang của một hóa đơn ngăn bởi ký tự ngắt trang.")
    r.p(("b", "(b) Mã hóa đầu ra. "), "Mọi phương pháp và nhãn đều trả về cùng một schema JSON (Bảng 4), "
        "kiểu dữ liệu chuẩn hóa để so sánh trực tiếp.")
    r.table(
        "Schema đầu ra Invoice (trích các trường chính)",
        ["Trường", "Thẻ XML TT78", "Kiểu / chuẩn hóa", "Ví dụ"],
        [
            ["series", "KHHDon", "chuỗi", "C26MBE"],
            ["number", "SHDon", "chuỗi (giữ số 0 đầu)", "00497672"],
            ["issue_date", "NLap", "ngày ISO", "2026-06-20"],
            ["seller_tax_code", "NBan/MST", "10 số [-3 số chi nhánh]", "0104918404-002"],
            ["total_before_tax", "TgTCThue", "số thực (VND)", "780925"],
            ["total_tax", "TgTThue", "số thực (VND)", "62475"],
            ["total_payment", "TgTTTBSo", "số thực (VND)", "843400"],
            ["tax_breakdown[].tax_rate", "TSuat", "“0%”, “5%”, “8%”, “10%”, “KCT”, “KKKNT”", "8%"],
            ["items[]", "HHDVu", "tên, ĐVT, SL, đơn giá, thành tiền, thuế suất", "—"],
        ],
        [4.2, 2.8, 5.4, 3.6],
    )
    r.p(("b", "(c) Mã hóa biến phân loại. "),
        "Ký hiệu hóa đơn TT78 tự mang thông tin có cấu trúc. Ví dụ “C26MBE”: C = có mã của cơ quan thuế (K = không mã), "
        "26 = năm 2026, M = khởi tạo từ máy tính tiền (T = đăng ký với cơ quan thuế), BE = do doanh nghiệp tự đặt. "
        f"Nền tảng HĐĐT có đuôi dài ({n_platforms} giá trị) nên được gộp thành {n_groups} nhóm "
        "(nền tảng có ≥ 15 hóa đơn giữ nguyên, doanh nghiệp tự vận hành cổng tra cứu → “self”, còn lại → “other”) rồi "
        f"mã hóa one-hot. Kết quả ghi vào bảng đặc trưng ", ("c", "doc_features.csv"),
        f" (mỗi hóa đơn một dòng, {len(onehot)} cột one-hot, các cờ chất lượng text và cờ có/thiếu trường), "
        "dùng cho thống kê và chia tập phân tầng.")

    # ------------------------------------------------------------ 4
    r.h("4. Trực quan hóa và phân tích dữ liệu")
    r.figure("02_year_pages_chars", "Số hóa đơn theo năm, số trang và độ dài text layer")
    r.bullet(("b", "Kích thước tài liệu: "),
             f"{pages.get(1, 0):.0f}% hóa đơn một trang, {pages.get(2, 0):.0f}% hai trang; độ dài text trung vị "
             f"{_num(inv.n_chars.median())} ký tự, vừa cửa sổ ngữ cảnh của LLM cỡ nhỏ chạy cục bộ.")
    r.figure("03_platform", "Số hóa đơn theo nền tảng HĐĐT phát hành")
    r.bullet(("b", "Đa dạng bố cục: "),
             f"{n_platforms} nền tảng phát hành, mỗi nền tảng có nhiều mẫu. Riêng WinMart (tự vận hành) chiếm "
             f"{_num(top_seller_share, 1)}% số hóa đơn, nên cần kiểm soát để không lấn át kết quả.")
    r.figure("04_seller_longtail", "Phân bố hóa đơn theo người bán")
    r.bullet(("b", "Đuôi dài người bán: "),
             f"{len(sellers)} người bán, {int((sellers == 1).sum())} người bán chỉ có 1 hóa đơn, top 10 chiếm "
             f"{_num(top10_share, 1)}%. Phương pháp template (viết mẫu cho từng người bán) không thể phủ hết, "
             "và đây là lý do chia tập theo người bán (seen/unseen) để đo khả năng tổng quát hóa.")
    r.figure("08_series_kind_by_year", "Loại ký hiệu hóa đơn theo năm")
    r.bullet(("b", "Thay đổi theo thời gian: "),
             f"năm 2022 còn {legacy} hóa đơn theo mẫu cũ TT32; từ 2025 hóa đơn khởi tạo từ máy tính tiền (loại M) "
             f"chiếm {m_share_recent:.0f}% (riêng WinMart {_num(winmart_m_share)}%, còn lại rải trên "
             f"{recent_m.platform.nunique() - 1} nền tảng khác), nên tập test cần đủ cả hai loại M và T.")
    r.bullet(("b", "Giá trị thiếu theo mẫu: "),
             "như Hình 5, độ đo cần được báo cáo cả theo nhóm nền tảng chứ không chỉ trung bình toàn tập.")

    # ------------------------------------------------------------ 5
    r.h("5. Kết luận và bước tiếp theo")
    r.p(f"Đã hoàn thành luồng tiền xử lý tự động: từ {n_all} PDF thu được {n} hóa đơn sạch, text chuẩn hóa, bảng đặc trưng "
        f"đã mã hóa và {len(labels)} nhãn chuẩn từ XML; các kết luận chính:")
    r.bullet("Text layer đáng tin cậy, không cần OCR; lỗi ký tự đều có quy tắc xử lý xác định.")
    r.bullet("Giá trị thiếu phần lớn giải thích được bằng quy định (loại ký hiệu K, mẫu TT32) hoặc bằng mẫu in, "
             "không điền giá trị mà giữ null.")
    r.bullet("Dữ liệu đa dạng bố cục và đuôi dài người bán, nên chia tập theo người bán là cần thiết.")
    r.p(("b", "Các tuần tiếp theo: "), "chia tập dev / test_seen / test_unseen theo người bán; module độ đo "
        "(exact match, ANLS, F1 theo trường, độ chính xác cấp hóa đơn); phương pháp anchor + regex (M1b); "
        "cài đặt LLM cục bộ (Ollama, Qwen 3–8B) cho M2.")
    r.p(("b", "Xin ý kiến thầy/cô: "), f"(1) có thể lấy file XML của toàn bộ hóa đơn từ cổng hoadondientu.gdt.gov.vn "
        f"để làm nhãn không (hiện chỉ có {len(labels)}/{n})? (2) có được gửi dữ liệu thật lên API cloud "
        "(GPT, Gemini…) để làm baseline tham chiếu không?")

    r.h("Phụ lục: tái lập kết quả", 2)
    for cmd in ("python -m src.ingest.build_manifest", "python -m src.eda", "python -m src.profiling",
                "python -m src.viz", "python -m src.report_docx"):
        r.p(("c", cmd), align=WD_ALIGN_PARAGRAPH.LEFT, style="List Bullet")
    return r


def main() -> None:
    manifest = pd.read_csv(config.PROCESSED_DIR / "manifest.csv")
    feats = pd.read_csv(config.PROCESSED_DIR / "doc_features.csv")
    labels = [
        Invoice.model_validate(json.loads(p.read_text(encoding="utf-8")))
        for p in sorted((config.LABELS_DIR / "xml").glob("*.json"))
    ]
    build(manifest, feats, labels).save()
    print(f"Đã ghi {OUT_PATH}")


if __name__ == "__main__":
    main()
