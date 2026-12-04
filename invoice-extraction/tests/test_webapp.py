"""Test web app (`src/webapp.py`): dữ liệu trả về cho giao diện + vài route qua ASGI (không cần httpx)."""
from __future__ import annotations

import asyncio
import json

import pytest

from src import app_core as core
from src import webapp
from src.schema import Invoice, LineItem, TaxBreakdown
from src.validation.rules import Issue


def _call(path: str, method: str = "GET", body: bytes = b"", headers=()) -> tuple[int, bytes]:
    """Gọi app ASGI trực tiếp, trả (status, body)."""
    sent, out = False, {"status": 0, "body": b""}

    async def receive():
        nonlocal sent
        if sent:
            return {"type": "http.disconnect"}
        sent = True
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(msg):
        if msg["type"] == "http.response.start":
            out["status"] = msg["status"]
        elif msg["type"] == "http.response.body":
            out["body"] += msg.get("body", b"")

    scope = {"type": "http", "method": method, "path": path, "raw_path": path.encode(), "query_string": b"",
             "headers": [(k.encode(), v.encode()) for k, v in headers], "http_version": "1.1",
             "scheme": "http", "server": ("test", 80), "client": ("test", 1), "root_path": ""}
    asyncio.run(webapp.app(scope, receive, send))
    return out["status"], out["body"]


def _result(method="m4", issues=()):
    inv = Invoice(series="C26TAA", number="00012", total_before_tax=1_000_000.0, total_tax=80_000.0,
                  total_payment=1_080_000.0,
                  items=[LineItem(line_no=1, kind=1, name="Giấy A4", quantity=2.0, unit_price=500_000.0, amount=1_000_000.0, tax_rate="8%")],
                  tax_breakdown=[TaxBreakdown(tax_rate="8%", taxable_amount=1_000_000.0, tax_amount=80_000.0)])
    return core.Result(method, inv, 0.5, {"route": "rule"}, False, list(issues))


def test_result_payload_formats_and_flags(monkeypatch):
    monkeypatch.setattr(webapp, "_ground_truth", lambda: {})
    p = webapp.result_payload("abcdefabcdef", _result(issues=[Issue("sum", "Tổng sai", ("total_payment",))]))
    h = {r["field"]: r for r in p["header"]}
    assert h["total_payment"]["value"] == "1.080.000" and h["total_payment"]["flagged"]
    assert h["series"]["critical"] and h["series"]["match"] is None and not p["labeled"]
    assert p["route"] == "Luật" and p["items"][0]["amount"] == "1.000.000" and p["tax"][0]["tax_amount"] == "80.000"


def test_result_payload_matches_against_label(monkeypatch):
    gt = Invoice(series="C26TAA", number="12", total_payment=1_080_000.0)
    monkeypatch.setattr(webapp, "_ground_truth", lambda: {"abcdefabcdef": gt})
    h = {r["field"]: r for r in webapp.result_payload("abcdefabcdef", _result())["header"]}
    assert h["number"]["match"] is True  # số HĐ bỏ số 0 đầu khi chấm
    assert h["total_payment"]["match"] is True and h["seller_tax_code"]["match"] is True  # cùng trống
    assert h["total_tax"]["match"] is False


def test_compare_payload_counts_correct(monkeypatch):
    monkeypatch.setattr(webapp, "_ground_truth", lambda: {"abcdefabcdef": _result().invoice})
    c = webapp.compare_payload("abcdefabcdef", {"m4": _result(), "m1b": _result("m1b")}, {"m2": "Ollama"})
    assert c["summary"]["m4"]["correct"] == 7 and c["summary"]["m4"]["items"] == 1
    assert [m["key"] for m in c["methods"]] == ["m4", "m1b"] and c["errors"] == {"m2": "Ollama"}


def test_fmt_amounts():
    assert webapp._fmt(1234567.0) == "1.234.567" and webapp._fmt(12.5) == "12,50" and webapp._fmt(None) == ""


@pytest.mark.parametrize("doc_id", ["../../etc", "ABCDEF123456", "abc"])
def test_load_doc_rejects_bad_ids(doc_id):
    with pytest.raises(ValueError):
        webapp.load_doc(doc_id)


def test_benchmark_payload_from_reports():
    b = webapp.benchmark_payload()
    if not b["methods"]:
        pytest.skip("chưa có reports/compare_methods.csv")
    m4 = next(m for m in b["methods"] if m["key"] == "m4")
    assert set(m4["acc"]) == {"dev", "test_seen", "test_unseen"} and m4["speed"] == {}
    assert 0 <= m4["test_combined"] <= 100


def test_routes_index_status_and_errors():
    s, body = _call("/")
    assert s == 200  # FileResponse (index.html)
    s, _ = _call("/static/app.js")
    assert s == 200
    s, body = _call("/api/extract", "POST", json.dumps({"doc_id": "x", "method": "m9"}).encode(),
                    [("content-type", "application/json")])
    assert s == 400 and "không hợp lệ" in json.loads(body)["error"]
    s, _ = _call("/api/docs/zzz/page/1")
    assert s == 404
    s, _ = _call("/api/export/abcdefabcdef/m1b.exe")
    assert s in (400, 404)


def test_index_busts_cache_of_static_files():
    html = webapp.index_html()
    assert "/static/style.css?v=" in html and "/static/app.js?v=" in html
