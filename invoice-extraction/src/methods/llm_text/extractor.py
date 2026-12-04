"""M2 — LLM local trên text layer: prompt quy tắc + (tuỳ chọn) ví dụ few-shot từ tập dev → JSON theo schema `Invoice`.

Few-shot: `select_shots` chọn cố định k HĐ dev **ngắn nhất** có nhãn, mỗi người bán tối đa một HĐ (đa dạng mẫu),
không bao giờ lấy từ test. Danh sách doc_id được ghi vào `_run.json` để tái lập.
"""
from __future__ import annotations

import pandas as pd

from src.methods.base import Document
from src.methods.llm_text.prompt import build_messages, llm_schema, pick_num_ctx
from src.methods.ollama_client import OllamaClient
from src.methods.parse import invoice_from_content
from src.schema import Invoice

MAX_SHOT_CHARS = 2500  # giữ prompt few-shot vừa num_ctx 8192


def select_shots(k: int, max_chars: int = MAX_SHOT_CHARS) -> list[tuple[str, Invoice, str]]:
    """k ví dụ (text, nhãn, doc_id) từ tập dev, ưu tiên HĐ ngắn, mỗi nhóm người bán một HĐ."""
    if k <= 0:
        return []
    from src.eval.metrics import load_ground_truth, load_splits

    gts, _ = load_ground_truth(allow_draft=True)
    sp = load_splits()
    dev = sp[(sp.split == "dev") & sp.doc_id.isin(gts)].copy()
    docs = {d.doc_id: d for d in _docs(list(dev.doc_id))}
    dev["chars"] = dev.doc_id.map(lambda d: len(docs[d].text) if d in docs else 10**9)
    dev["n_items"] = dev.doc_id.map(lambda d: len(gts[d].items))
    dev = dev[(dev.chars <= max_chars) & (dev.n_items >= 2)].sort_values(["chars", "doc_id"])
    picked = dev.drop_duplicates("seller_group").head(k)
    return [(docs[d].text, gts[d], d) for d in picked.doc_id]


def _docs(ids: list[str]) -> list[Document]:
    from src.methods.base import load_documents

    return load_documents(ids)


class LLMText:
    def __init__(self, model: str, shots: int = 0, name: str | None = None, no_think: bool = False):
        """`no_think`: thêm công tắc "/no_think" của Qwen3 vào lượt user cuối — chỉ dùng cho bản hybrid (qwen3:8b),
        để tắt suy nghĩ giống bản instruct; không đổi nội dung quy tắc của prompt."""
        self.model = model
        self.n_shots = shots
        self.no_think = no_think
        self.name = name or f"m2_{model.split(':')[-1]}_{'fs' if shots else 'zs'}"
        self.client = OllamaClient(model)
        self.schema = llm_schema()
        self._shots = select_shots(shots)
        self.last_stats: dict = {}

    def run_info(self) -> dict:
        return {
            **self.client.info(),
            "shots": [d for _, _, d in self._shots],
            "no_think_switch": self.no_think,
            "temperature": 0,
            "seed": 42,
            "input": "text layer PyMuPDF",
        }

    def extract(self, doc: Document) -> Invoice:
        msgs = build_messages(doc.text, [(t, inv) for t, inv, _ in self._shots])
        if self.no_think:
            msgs[-1]["content"] += " /no_think"
        res = self.client.chat(msgs, schema=self.schema, num_ctx=pick_num_ctx(msgs, doc.text))
        self.last_stats = res.stats
        if res.stats.get("done_reason") == "length":
            self.last_stats["truncated"] = True
        return invoice_from_content(res.content)


def shots_table(k: int) -> pd.DataFrame:
    """Xem nhanh các HĐ được chọn làm few-shot."""
    return pd.DataFrame([{"doc_id": d, "chars": len(t), "items": len(inv.items)} for t, inv, d in select_shots(k)])
