"""M1a: trích xuất theo mẫu bố cục (YAML) trên text layer có tọa độ — mẫu chỉ viết từ tập dev."""
from __future__ import annotations

import pandas as pd

from src import config
from src.ingest.pdf_text import open_pdf, page_words
from src.methods.base import Document
from src.methods.template_based.engine import Template, extract_with, load_templates
from src.schema import Invoice

__all__ = ["TemplateBased", "Template", "extract_with", "load_templates"]


class TemplateBased:
    """Chọn mẫu đầu tiên khớp (nền tảng + phần mềm tạo PDF + cụm chữ); không khớp → Invoice rỗng."""

    name = "m1a"

    def __init__(self, templates: list[Template] | None = None):
        self.templates = templates if templates is not None else load_templates()
        m = pd.read_csv(config.PROCESSED_DIR / "manifest.csv", dtype=str).drop_duplicates("doc_id").set_index("doc_id")
        self._meta = m[["platform", "producer"]].to_dict("index")
        self.last_stats: dict = {}

    def run_info(self) -> dict:
        return {"templates": [t.name for t in self.templates], "input": "text layer + bbox (PyMuPDF)"}

    def pick(self, doc: Document) -> Template | None:
        # HĐ trong bộ dữ liệu: nền tảng/phần mềm tạo PDF từ manifest; file mới (ứng dụng): lấy từ thuộc tính của Document
        meta = self._meta.get(doc.doc_id) or {"platform": getattr(doc, "platform", None),
                                               "producer": getattr(doc, "producer", None)}  # fmt: skip
        return next((t for t in self.templates if t.matches(meta.get("platform"), meta.get("producer"), doc.text)), None)

    def extract(self, doc: Document) -> Invoice:
        tpl = self.pick(doc)
        self.last_stats = {"template": tpl.name if tpl else ""}
        if tpl is None:
            return Invoice(currency=None)
        with open_pdf(doc.pdf_path) as pdf:
            words = page_words(pdf)
        return extract_with(tpl, words)
