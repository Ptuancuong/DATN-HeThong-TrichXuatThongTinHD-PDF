"""M4: kết hợp luật (M1b) + ràng buộc kế toán + LLM (M2) — phương pháp đề xuất.

Luồng cho mỗi hóa đơn (bản "đầy đủ", người dùng chốt 03/12 sau khi so trên dev):
  1. Chạy M1b (anchor + regex, mili-giây trên CPU) và M2 (LLM; M1b không trích được dòng hàng nên luôn cần LLM).
  2. Kiểm tra kết quả luật: đủ 7 trường quan trọng (`CRITICAL_FIELDS`) và không vi phạm ràng buộc kế toán (`src/validation/rules.py`).
  3. Header: qua → giữ nguyên header của luật (route "rule").
     Không qua → hợp nhất (route "llm"): trường rỗng ở M1b, hoặc nằm trong ràng buộc bị vi phạm → lấy giá trị của LLM;
     nếu bản hợp nhất vẫn vi phạm nhiều ràng buộc hơn bản LLM nguyên vẹn → dùng nguyên bản LLM (route "llm_full").
  4. Dòng hàng luôn lấy từ LLM; bảng thuế giữ của luật nếu có và không bị vi phạm, ngược lại lấy từ LLM.
  Ràng buộc kế toán vì vậy đóng vai trò "trọng tài" cho phần header: luật đúng khi qua ràng buộc, LLM lấp chỗ luật bỏ trống.
  Thiết kế ở Chương 3 (mục 3.7.5); chốt trên dev rồi mới chạy test một lần.

LLM có hai chế độ:
  - `CachedLLM`: đọc dự đoán M2 đã lưu ở data/predictions/<m2>/ — M2 chạy temperature 0, seed cố định nên kết quả như gọi
    lại; dùng để chấm M4 không cần GPU và không chạy lại test.
  - LLM thật (`LLMText`) cho demo / hóa đơn mới.
"""
from __future__ import annotations

import json

import pandas as pd

from src import config
from src.methods.base import Document
from src.schema import CRITICAL_FIELDS, Invoice
from src.validation.rules import Issue, check_invoice

PRED_DIR = config.DATA_DIR / "predictions"
# Trường tổng tiền đi theo bộ: đã thay một trường trong bộ ba thì thay cả bộ để giữ nhất quán a + b = c
_TOTALS = ("total_before_tax", "total_tax", "total_payment")


def route_issues(inv: Invoice) -> list[Issue]:
    """Lý do phải gọi LLM: trường quan trọng rỗng + mọi vi phạm ràng buộc kế toán. Rỗng nghĩa là giữ kết quả luật."""
    missing = [Issue("missing", f"Thiếu {f}", (f,)) for f in CRITICAL_FIELDS if getattr(inv, f) in (None, "")]
    return missing + check_invoice(inv, expected_buyer_tax_code=config.BUYER_TAX_CODE)


def merge(rule: Invoice, llm: Invoice, issues: list[Issue]) -> Invoice:
    """Hợp nhất kết quả luật với LLM theo các trường bị nêu trong `issues` (xem docstring module)."""
    flagged = {f for i in issues for f in i.fields}
    if flagged & set(_TOTALS):
        flagged |= set(_TOTALS)
    out = rule.model_copy(deep=True)
    for f in Invoice.model_fields:
        if f in ("items", "tax_breakdown"):
            continue
        if f in flagged or getattr(out, f) in (None, ""):
            v = getattr(llm, f)
            if v not in (None, ""):
                setattr(out, f, v)
    out.items = [it.model_copy() for it in llm.items]
    if "tax_breakdown" in flagged or "total_tax" in flagged or not out.tax_breakdown:
        out.tax_breakdown = [r.model_copy() for r in llm.tax_breakdown]
    return out


class CachedLLM:
    """M2 đã chạy sẵn: đọc `data/predictions/<name>/<doc_id>.json` thay vì gọi model."""

    def __init__(self, name: str = "m2_4b_fs"):
        self.name = name
        self.dir = PRED_DIR / name
        runs = json.loads((self.dir / "_run.json").read_text(encoding="utf-8"))
        runs = runs if isinstance(runs, list) else [runs]
        self.info = {k: runs[-1].get(k) for k in ("model", "quantization", "shots", "temperature", "seed")}
        self._shots = [(None, None, d) for d in runs[-1].get("shots", [])]  # cùng HĐ ví dụ với M2 → runner loại khỏi chấm
        rt = pd.read_csv(self.dir / "_runtime.csv")
        self._seconds = rt.drop_duplicates("doc_id", keep="last").set_index("doc_id").seconds.to_dict()
        self.last_stats: dict = {}

    def extract(self, doc: Document) -> Invoice:
        p = self.dir / f"{doc.doc_id}.json"
        if not p.exists():
            raise FileNotFoundError(f"Chưa có dự đoán {self.name} cho {doc.doc_id}")
        self.last_stats = {"llm_seconds": self._seconds.get(doc.doc_id)}
        return Invoice.model_validate_json(p.read_text(encoding="utf-8"))


class Hybrid:
    """M4. `rule` mặc định M1b; `llm` là `CachedLLM` hoặc `LLMText`."""

    def __init__(self, llm, rule=None, name: str = "m4"):
        if rule is None:
            from src.methods.anchor_regex import AnchorRegex

            rule = AnchorRegex()
        self.rule, self.llm, self.name = rule, llm, name
        self._shots = getattr(llm, "_shots", [])
        self.last_stats: dict = {}

    def run_info(self) -> dict:
        info = getattr(self.llm, "info", None) or (self.llm.run_info() if hasattr(self.llm, "run_info") else {})
        return {"rule": "m1b", "llm": self.llm.name, "llm_cached": isinstance(self.llm, CachedLLM), **info}

    def extract(self, doc: Document) -> Invoice:
        rule_inv = self.rule.extract(doc)
        issues = route_issues(rule_inv)
        llm_inv = self.llm.extract(doc)
        if not issues:
            out, route = rule_inv.model_copy(deep=True), "rule"
            out.items = [it.model_copy() for it in llm_inv.items]
            if not out.tax_breakdown:
                out.tax_breakdown = [r.model_copy() for r in llm_inv.tax_breakdown]
        else:
            out, route = merge(rule_inv, llm_inv, issues), "llm"
            if len(route_issues(out)) > len(route_issues(llm_inv)):
                out, route = llm_inv, "llm_full"
        self.last_stats = {"route": route, "issues": ";".join(sorted({i.code for i in issues})),
                           **getattr(self.llm, "last_stats", {})}  # fmt: skip
        return out
