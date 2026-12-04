"""Đọc text layer (kèm tọa độ) của PDF hóa đơn bằng PyMuPDF."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pymupdf

from src.normalize import clean_text


@dataclass
class Word:
    page: int
    x0: float
    y0: float
    x1: float
    y1: float
    text: str
    block: int
    line: int


def page_texts(doc: pymupdf.Document, sort: bool = True) -> list[str]:
    """Text từng trang. `sort=True` sắp block theo vị trí (trên→dưới, trái→phải),
    gần với thứ tự đọc của người hơn thứ tự lưu trong file."""
    return [clean_text(p.get_text("text", sort=sort), keep_newlines=True) or "" for p in doc]


def page_words(doc: pymupdf.Document) -> list[Word]:
    """Toàn bộ từ kèm bbox (đơn vị point, gốc tọa độ góc trên-trái của trang)."""
    words = []
    for i, page in enumerate(doc):
        for x0, y0, x1, y1, text, block, line, _ in page.get_text("words", sort=True):
            t = clean_text(text)
            if t:
                words.append(Word(i, x0, y0, x1, y1, t, block, line))
    return words


def render_page(doc: pymupdf.Document, page_no: int, dpi: int = 150) -> bytes:
    """Ảnh PNG của một trang (xem trước trong app gán nhãn và web app)."""
    return doc[page_no].get_pixmap(dpi=dpi).tobytes("png")


def open_pdf(path: Path | str) -> pymupdf.Document:
    return pymupdf.open(path)
