"""M2: phần không cần Ollama — đọc JSON model trả về, schema, prompt, chọn few-shot. Client được giả lập."""
from __future__ import annotations

import json
from datetime import date

import pytest

from src.methods.base import Document
from src.methods.llm_text import prompt
from src.methods.ollama_client import ChatResult
from src.methods.parse import extract_json, invoice_from_content, invoice_from_dict
from src.schema import Invoice


@pytest.mark.parametrize(
    "content, expected",
    [
        ('{"number": "1"}', {"number": "1"}),
        ('```json\n{"number": "1"}\n```', {"number": "1"}),
        ('Đây là kết quả: {"number": "1"} xong', {"number": "1"}),
        ("không phải json", {}),
        ("[1, 2]", {}),
    ],
)
def test_extract_json(content, expected):
    assert extract_json(content) == expected


def test_invoice_from_dict_coerces_sloppy_types():
    inv = invoice_from_dict({
        "series": " C22TYA ", "number": "00002195", "issue_date": "13/04/2022",
        "seller_tax_code": "0 1 0 8 3 9 2 6 5 9", "buyer_tax_code": "", "seller_name": "null",
        "total_before_tax": "780.000", "total_tax": 62400, "total_payment": "842,400đ", "total_discount": None,
        "items": [
            {"line_no": "1", "kind": 1, "name": "Thịt bò", "unit": "Phần", "quantity": "1,00", "unit_price": "90.000",
             "amount": 90000, "tax_rate": 0.08},
            "rác",
            {"line_no": 2, "kind": "x", "name": None, "amount": "abc", "tax_rate": "8 %"},
        ],
        "tax_breakdown": [{"tax_rate": 8, "taxable_amount": "780.000", "tax_amount": "62.400"}],
        "unknown_key": 1,
    })  # fmt: skip
    assert inv.series == "C22TYA" and inv.number == "00002195"
    assert inv.issue_date == date(2022, 4, 13)
    assert inv.seller_tax_code == "0108392659" and inv.buyer_tax_code is None
    assert inv.seller_name is None
    assert (inv.total_before_tax, inv.total_tax, inv.total_payment) == (780000, 62400, 842400)
    assert len(inv.items) == 2
    assert (inv.items[0].quantity, inv.items[0].unit_price, inv.items[0].tax_rate) == (1.0, 90000.0, "8%")
    assert inv.items[1].kind is None and inv.items[1].amount is None and inv.items[1].tax_rate == "8%"
    assert inv.tax_breakdown[0].tax_rate == "8%" and inv.tax_breakdown[0].tax_amount == 62400


def test_invalid_tax_code_and_date_become_null():
    inv = invoice_from_dict({"seller_tax_code": "abc", "issue_date": "không rõ"})
    assert inv.seller_tax_code is None and inv.issue_date is None


def test_round_trip_xml_labels():
    from src.eval.metrics import LABEL_DIRS, load_dir

    for inv in load_dir(LABEL_DIRS["xml"]).values():
        assert invoice_from_content(prompt.answer_json(inv)) == inv


def test_llm_schema_has_no_dates_or_defaults_and_all_required():
    s = prompt.llm_schema()
    dumped = json.dumps(s)
    assert '"format"' not in dumped and '"default"' not in dumped
    assert set(s["required"]) == set(Invoice.model_fields)
    assert set(s["$defs"]["LineItem"]["required"]) == {"line_no", "kind", "name", "unit", "quantity", "unit_price",
                                                       "amount", "tax_rate"}  # fmt: skip


def test_messages_and_pages():
    msgs = prompt.build_messages("trang 1\ftrang 2", [("mẫu", Invoice(number="7"))])
    assert [m["role"] for m in msgs] == ["system", "user", "assistant", "user"]
    assert "--- Trang 2 ---" in msgs[-1]["content"]
    assert json.loads(msgs[2]["content"])["number"] == "7"


@pytest.mark.parametrize("chars, ctx", [(2000, 8192), (8000, 12288), (100000, 32768)])
def test_pick_num_ctx_grows_with_text(chars, ctx):
    text = "x" * chars
    assert prompt.pick_num_ctx(prompt.build_messages(text), text) == ctx


def test_select_shots_only_from_dev():
    from src.eval.metrics import load_splits
    from src.methods.llm_text.extractor import select_shots

    shots = select_shots(2)
    split = load_splits().set_index("doc_id").split
    assert len(shots) == 2
    assert all(split[d] == "dev" for *_, d in shots)
    assert len({d for *_, d in shots}) == 2


class FakeClient:
    def __init__(self, content: str):
        self.content, self.calls = content, []

    def chat(self, messages, schema=None, num_ctx=8192):
        self.calls.append((messages, schema, num_ctx))
        return ChatResult(self.content, {"output_tokens": 5, "done_reason": "length"})


def test_extract_with_fake_client(monkeypatch, tmp_path):
    from src.methods.llm_text import extractor

    monkeypatch.setattr(extractor, "OllamaClient", lambda model: FakeClient('{"number": "42", "total_payment": "1.000"}'))
    m = extractor.LLMText("fake:model", shots=0)
    doc = Document("x", tmp_path / "x.pdf")
    doc.__dict__["text"] = "Số: 42\nTổng tiền thanh toán: 1.000"
    inv = m.extract(doc)
    assert (inv.number, inv.total_payment) == ("42", 1000.0)
    assert m.last_stats["truncated"] is True
    msgs, schema, _ = m.client.calls[0]
    assert schema == prompt.llm_schema() and "Số: 42" in msgs[-1]["content"]
    assert m.name == "m2_model_zs"
    assert "/no_think" not in msgs[-1]["content"]


def test_no_think_switch_only_on_last_user_message(monkeypatch, tmp_path):
    from src.methods.llm_text import extractor

    monkeypatch.setattr(extractor, "OllamaClient", lambda model: FakeClient("{}"))
    m = extractor.LLMText("qwen3:8b", shots=0, no_think=True)
    doc = Document("x", tmp_path / "x.pdf")
    doc.__dict__["text"] = "Số: 1"
    m.extract(doc)
    msgs = m.client.calls[0][0]
    assert msgs[-1]["content"].endswith(" /no_think") and "/no_think" not in msgs[0]["content"]


@pytest.mark.parametrize(
    "template, series, expected",
    [
        (None, "1K26TUL", ("1", "K26TUL")),
        ("1", "1C25MHB", ("1", "C25MHB")),
        ("1", "K24TDAKHÊ", ("1", "K24TDA")),  # dính chữ phía sau (4407db05e840)
        ("1", "C24TVV", ("1", "C24TVV")),
        ("01GTKT0/001", "HT/22E", ("01GTKT0/001", "HT/22E")),  # mẫu TT32 giữ nguyên
        (None, None, (None, None)),
        (None, "24MMH", (None, "24MMH")),  # không khớp mẫu → giữ nguyên, không đoán
    ],
)
def test_repair_series(template, series, expected):
    from src.methods.parse import repair_series

    assert repair_series(template, series) == expected
