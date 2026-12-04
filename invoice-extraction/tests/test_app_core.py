"""Test lõi ứng dụng (`src/app_core.py`): đọc PDF tải lên, chọn phương pháp, bảng hiển thị, xuất Excel."""
from __future__ import annotations

import io

import pandas as pd
import pymupdf
import pytest

from src import app_core as core
from src import config
from src.schema import Invoice, LineItem
from src.validation.rules import Issue


def _pdf_bytes(text: str | None) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    if text:
        page.insert_text((50, 72), text, fontsize=10)
    return doc.tobytes()


def test_load_pdf_reads_text_layer_and_ids_by_md5(tmp_path):
    data = _pdf_bytes("HOA DON GIA TRI GIA TANG  Ky hieu: 1C26TAA  So: 123  Tra cuu tai https://www.meinvoice.vn")
    doc = core.load_pdf(data, save_dir=tmp_path)
    assert len(doc.doc_id) == 12 and (tmp_path / f"{doc.doc_id}.pdf").exists()
    assert "Ky hieu" in doc.text and doc.platform == "misa"


def test_load_pdf_rejects_pdf_without_text_layer(tmp_path):
    with pytest.raises(ValueError, match="không có lớp chữ"):
        core.load_pdf(_pdf_bytes(None), save_dir=tmp_path)


def test_make_method_uses_cached_llm_only_when_m2_prediction_exists(tmp_path):
    from src.methods.hybrid import CachedLLM, Hybrid

    cached = next((config.DATA_DIR / "predictions" / "m2_4b_fs").glob("[0-9a-f]*.json"), None)
    if cached is None:
        pytest.skip("chưa có dự đoán M2 lưu sẵn")
    doc = core.UploadedDocument(cached.stem, tmp_path / "x.pdf")
    m = core.make_method("m4", doc)
    assert isinstance(m, Hybrid) and isinstance(m.llm, CachedLLM)
    assert type(core.make_method("m1a", doc)).__name__ == "TemplateBased"


def test_header_table_flags_and_formats_amounts():
    inv = Invoice(series="C26TAA", total_payment=1_080_000.0)
    t = core.header_table(inv, {"total_payment"}).set_index("Trường")
    assert t.loc["Tổng thanh toán", "Giá trị"] == "1.080.000"
    assert t.loc["Tổng thanh toán", "Cần kiểm"] == "⚠" and t.loc["Ký hiệu", "Cần kiểm"] == ""
    assert t.loc["Ký hiệu", "Quan trọng"] == "★"


def test_to_excel_has_four_sheets():
    inv = Invoice(series="C26TAA", items=[LineItem(line_no=1, kind=1, name="Giấy A4", amount=100_000)])
    xls = pd.read_excel(io.BytesIO(core.to_excel(inv, [Issue("missing", "Thiếu number", ("number",))])), sheet_name=None)
    assert list(xls) == ["Thông tin chung", "Dòng hàng", "Tổng hợp thuế", "Cảnh báo"]
    assert xls["Dòng hàng"].loc[0, "Tên hàng hóa, dịch vụ"] == "Giấy A4"
    assert xls["Cảnh báo"].loc[0, "Mã"] == "missing"
