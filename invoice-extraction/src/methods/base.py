"""Interface chung cho mọi phương pháp trích xuất (M1a, M1b, M2, M4).

Mỗi phương pháp là một lớp có `name` và `extract(doc) -> Invoice`; runner (`src/methods/run.py`) gọi chung,
đo thời gian, ghi dự đoán ra data/predictions/<name>/<doc_id>.json để `src/eval/metrics.py` chấm.
`Document` nạp lười: phương pháp text chỉ đọc `text`, phương pháp ảnh mới mở PDF.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Protocol

from src import config
from src.schema import Invoice


@dataclass
class Document:
    doc_id: str
    pdf_path: Path

    @cached_property
    def text(self) -> str:
        """Text layer đã trích sẵn (trang ngăn bởi '\\f'), cùng nguồn cho mọi phương pháp text."""
        return (config.PROCESSED_DIR / "text" / f"{self.doc_id}.txt").read_text(encoding="utf-8")

    @property
    def pages(self) -> list[str]:
        return self.text.split("\f")


class Method(Protocol):
    name: str

    def extract(self, doc: Document) -> Invoice: ...


def load_documents(doc_ids: list[str] | None = None) -> list[Document]:
    """Tài liệu theo manifest (đường dẫn PDF tương đối so với PROJECT_DIR)."""
    import pandas as pd

    m = pd.read_csv(config.PROCESSED_DIR / "manifest.csv", dtype=str)
    m = m[m.dup_of.isna()].drop_duplicates("doc_id").set_index("doc_id")
    ids = doc_ids if doc_ids is not None else list(m.index)
    return [Document(d, config.from_project(m.at[d, "pdf_path"])) for d in ids if d in m.index]
