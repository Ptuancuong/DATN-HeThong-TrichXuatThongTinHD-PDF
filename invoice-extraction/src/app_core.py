"""Lõi của ứng dụng trích xuất (giao diện ở `app/demo.py`): đọc PDF tải lên, chạy phương pháp, kiểm ràng buộc, xuất Excel.

Tách khỏi Streamlit để test được. Phương pháp dùng đúng các lớp đã đánh giá (`src/methods/`):
  - M4 (mặc định, phương pháp đề xuất): M1b + ràng buộc kế toán + LLM Qwen3-4B few-shot qua Ollama.
    HĐ đã có trong bộ dữ liệu và đã có dự đoán M2 lưu sẵn → dùng lại (`CachedLLM`, không cần GPU); file mới → gọi Ollama.
  - M1a (mẫu), M1b (luật): chạy CPU, không cần Ollama.  - M2: gọi Ollama.
"""
from __future__ import annotations

import hashlib
import io
import time
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from src import config
from src.ingest.doc_info import detect_platform
from src.ingest.pdf_text import open_pdf, page_texts
from src.methods.base import Document
from src.schema import CRITICAL_FIELDS, Invoice

UPLOAD_DIR = config.DATA_DIR / "uploads"
QWEN_4B = "qwen3:4b-instruct-2507-q4_K_M"

METHOD_LABELS = {
    "m4": "M4 · Kết hợp luật + ràng buộc + LLM (đề xuất)",
    "m1a": "M1a · Mẫu bố cục (9 mẫu)",
    "m1b": "M1b · Anchor + regex",
    "m2": "M2 · LLM Qwen3-4B few-shot",
}
NEEDS_LLM = {"m4", "m2"}

FIELD_LABELS = {
    "template_code": "Mẫu số", "series": "Ký hiệu", "number": "Số hóa đơn", "issue_date": "Ngày lập",
    "tax_authority_code": "Mã CQT", "seller_name": "Tên người bán", "seller_tax_code": "MST người bán",
    "seller_address": "Địa chỉ người bán", "buyer_name": "Tên người mua", "buyer_tax_code": "MST người mua",
    "buyer_address": "Địa chỉ người mua", "payment_method": "Hình thức thanh toán", "currency": "Tiền tệ",
    "total_before_tax": "Tổng tiền trước thuế", "total_tax": "Tổng tiền thuế", "total_discount": "Tổng chiết khấu",
    "total_payment": "Tổng thanh toán",
}  # fmt: skip


@dataclass
class UploadedDocument(Document):
    """Document cho file tải lên: text layer đọc ngay từ PDF (cùng cách với `build_manifest`), kèm nền tảng + phần mềm
    tạo PDF để M1a nhận diện mẫu."""

    platform: str | None = None
    producer: str | None = None


def load_pdf(data: bytes, name: str = "upload.pdf", save_dir: Path = UPLOAD_DIR) -> UploadedDocument:
    """Lưu file (doc_id = 12 ký tự đầu MD5, như bộ dữ liệu) và đọc text layer; PDF không có chữ → ValueError."""
    doc_id = hashlib.md5(data).hexdigest()[:12]
    save_dir.mkdir(parents=True, exist_ok=True)
    path = save_dir / f"{doc_id}.pdf"
    path.write_bytes(data)
    with open_pdf(path) as pdf:
        if pdf.needs_pass:
            raise ValueError("PDF có mật khẩu, không đọc được.")
        text = "\f".join(page_texts(pdf))
        producer = (pdf.metadata or {}).get("producer")
    if len(text.strip()) < 50:
        raise ValueError("PDF không có lớp chữ (bản scan/ảnh) — ngoài phạm vi hệ thống (chỉ PDF số).")
    doc = UploadedDocument(doc_id, path, platform=detect_platform(text), producer=producer)
    doc.__dict__["text"] = text  # ghi đè cached_property: không đọc data/processed/text/
    return doc


def in_dataset(doc_id: str) -> bool:
    return (config.PROCESSED_DIR / "text" / f"{doc_id}.txt").exists()


def has_cached_m2(doc_id: str) -> bool:
    return (config.DATA_DIR / "predictions" / "m2_4b_fs" / f"{doc_id}.json").exists()


def ollama_ready(model: str = QWEN_4B) -> tuple[bool, str]:
    """Ollama đang chạy và đã có model chưa."""
    import json
    import urllib.request

    from src.methods.ollama_client import OLLAMA_HOST

    try:
        with urllib.request.urlopen(OLLAMA_HOST + "/api/tags", timeout=3) as r:
            names = {m["name"] for m in json.load(r).get("models", [])}
    except OSError:
        return False, "Ollama chưa chạy (mở Ollama rồi tải lại trang)."
    return (True, "Ollama sẵn sàng.") if model in names else (False, f"Ollama chưa có model {model} (ollama pull {model}).")


def make_method(name: str, doc: Document):
    """Phương pháp cho một HĐ. M4/M2: dùng dự đoán M2 lưu sẵn nếu HĐ thuộc bộ dữ liệu, ngược lại gọi Ollama."""
    if name == "m1a":
        from src.methods.template_based import TemplateBased

        return TemplateBased()
    if name == "m1b":
        from src.methods.anchor_regex import AnchorRegex

        return AnchorRegex()
    from src.methods.hybrid import CachedLLM, Hybrid

    if has_cached_m2(doc.doc_id):
        llm = CachedLLM("m2_4b_fs")
    else:
        from src.methods.llm_text import LLMText

        llm = LLMText(QWEN_4B, shots=2, name="m2_4b_fs")
    return Hybrid(llm) if name == "m4" else llm


@dataclass
class Result:
    method: str
    invoice: Invoice
    seconds: float
    stats: dict = field(default_factory=dict)
    cached: bool = False
    issues: list = field(default_factory=list)

    @property
    def flagged(self) -> set[str]:
        """Trường cần người kiểm: thiếu trường quan trọng hoặc dính ràng buộc kế toán bị vi phạm."""
        return {f for i in self.issues for f in i.fields}


def run(name: str, doc: Document) -> Result:
    from src.methods.hybrid import route_issues

    m = make_method(name, doc)
    t0 = time.perf_counter()
    inv = m.extract(doc)
    secs = time.perf_counter() - t0
    stats = dict(getattr(m, "last_stats", {}) or {})
    cached = type(getattr(m, "llm", m)).__name__ == "CachedLLM"
    if cached and stats.get("llm_seconds"):
        secs += float(stats["llm_seconds"])  # thời gian thật của lượt M2 đã đo khi chạy bộ dữ liệu
    return Result(name, inv, secs, stats, cached, route_issues(inv))


def header_table(inv: Invoice, flagged: set[str] = frozenset()) -> pd.DataFrame:
    rows = []
    for f, label in FIELD_LABELS.items():
        v = getattr(inv, f)
        if isinstance(v, float):
            v = f"{v:,.0f}".replace(",", ".")
        rows.append({"Trường": label, "Giá trị": "" if v is None else str(v),
                     "Quan trọng": "★" if f in CRITICAL_FIELDS else "", "Cần kiểm": "⚠" if f in flagged else ""})  # fmt: skip
    return pd.DataFrame(rows)


ITEM_COLS = {"line_no": "STT", "name": "Tên hàng hóa, dịch vụ", "unit": "ĐVT", "quantity": "Số lượng",
             "unit_price": "Đơn giá", "amount": "Thành tiền", "tax_rate": "Thuế suất", "kind": "Tính chất"}  # fmt: skip
TAX_COLS = {"tax_rate": "Thuế suất", "taxable_amount": "Tiền chịu thuế", "tax_amount": "Tiền thuế"}


def items_table(inv: Invoice) -> pd.DataFrame:
    return pd.DataFrame([it.model_dump() for it in inv.items], columns=list(ITEM_COLS)).rename(columns=ITEM_COLS)


def tax_table(inv: Invoice) -> pd.DataFrame:
    return pd.DataFrame([r.model_dump() for r in inv.tax_breakdown], columns=list(TAX_COLS)).rename(columns=TAX_COLS)


def to_excel(inv: Invoice, issues: list | None = None) -> bytes:
    """Bảng kê Excel: Thông tin chung, Dòng hàng, Tổng hợp thuế, Cảnh báo ràng buộc."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        header_table(inv, {f for i in issues or [] for f in i.fields}).to_excel(xw, sheet_name="Thông tin chung", index=False)
        items_table(inv).to_excel(xw, sheet_name="Dòng hàng", index=False)
        tax_table(inv).to_excel(xw, sheet_name="Tổng hợp thuế", index=False)
        pd.DataFrame([{"Mã": i.code, "Nội dung": i.message} for i in issues or []],
                     columns=["Mã", "Nội dung"]).to_excel(xw, sheet_name="Cảnh báo", index=False)  # fmt: skip
    return buf.getvalue()


def compare_tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Bảng so sánh do `python -m src.eval.compare` sinh (độ chính xác theo tập; tốc độ theo phần cứng)."""
    acc_p, rt_p = config.REPORTS_DIR / "compare_methods.csv", config.REPORTS_DIR / "compare_runtime.csv"
    acc = pd.read_csv(acc_p) if acc_p.exists() else pd.DataFrame()
    rt = pd.read_csv(rt_p) if rt_p.exists() else pd.DataFrame()
    return acc, rt
