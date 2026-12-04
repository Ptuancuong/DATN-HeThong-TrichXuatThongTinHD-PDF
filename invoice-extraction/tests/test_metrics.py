from __future__ import annotations

import itertools
import json
import random
from datetime import date

import pytest

from src.eval import label_quality, metrics
from src.eval.metrics import (
    SourceIndex,
    anls,
    evaluate,
    field_status,
    hungarian,
    load_dir,
    norm_value,
    score_table,
)
from src.schema import Invoice, LineItem, TaxBreakdown

XML = load_dir(metrics.LABEL_DIRS["xml"])


@pytest.mark.parametrize(
    "fname, value, expected",
    [
        ("number", "00550104", "550104"),
        ("number", "0", "0"),
        ("series", " c26 mbe ", "C26MBE"),
        ("seller_tax_code", "0 3 1 1 6 0 9 3 5 5 - 0 0 4", "0311609355-004"),
        ("issue_date", "23/04/2025", date(2025, 4, 23)),
        ("total_discount", 0.0, None),  # CK 0 ≡ trống
        ("total_payment", 843400.004, 843400.0),
        ("buyer_name", "Công ty TNHH Tin học Nhất Nam.", "CÔNG TY TNHH TIN HỌC NHẤT NAM"),
        ("payment_method", None, None),
    ],
)
def test_norm_value(fname, value, expected):
    assert norm_value(fname, value) == expected


@pytest.mark.parametrize(
    "g, p, expected", [(None, None, "tn"), ("a", None, "fn"), (None, "a", "fp"), ("a", "a", "tp"), ("a", "b", "wrong")]
)
def test_field_status(g, p, expected):
    assert field_status(g, p) == expected


def test_anls():
    assert anls(None, None) is None
    assert anls("ABC", None) == 0.0
    assert anls("HÀ NỘI", "HÀ NỘI") == 1.0
    assert anls("HÀ NỘI", "HA NOI") == pytest.approx(1 - 2 / 6)
    assert anls("HÀ NỘI", "XYZ") == 0.0  # khoảng cách ≥ 0.5 → 0


@pytest.mark.parametrize("seed", range(20))
def test_hungarian_matches_brute_force(seed):
    rng = random.Random(seed)
    n, m = rng.randint(1, 5), rng.randint(1, 5)
    cost = [[rng.random() for _ in range(m)] for _ in range(n)]
    pairs = hungarian(cost)
    assert len(pairs) == min(n, m)
    assert len({i for i, _ in pairs}) == len({j for _, j in pairs}) == len(pairs)
    if n <= m:  # mỗi hàng một cột khác nhau
        best = min(sum(cost[i][j] for i, j in enumerate(cols)) for cols in itertools.permutations(range(m), n))
    else:  # mỗi cột một hàng khác nhau
        best = min(sum(cost[i][j] for j, i in enumerate(rows)) for rows in itertools.permutations(range(n), m))
    assert sum(cost[i][j] for i, j in pairs) == pytest.approx(best)


def _item(no, name, amount, rate="8%"):
    return LineItem(line_no=no, kind=1, name=name, unit="CAI", quantity=1, unit_price=amount, amount=amount, tax_rate=rate)


def test_score_table_ignores_row_order_and_counts_cells():
    cols = metrics.ITEM_COLUMNS
    gt = metrics._rows([_item(1, "Chuột", 100), _item(2, "Bàn phím", 200)], cols)
    pred = metrics._rows([_item(1, "Bàn phím", 200), _item(2, "Chuột", 150)], cols)
    sc = score_table(gt, pred, cols)
    assert sorted(sc.pairs) == [(0, 1), (1, 0)]
    assert sc.rows_exact == 1
    assert sc.cells_ok == 2 * len(cols) - 2  # sai unit_price + amount ở dòng "Chuột"


def test_score_table_drops_dissimilar_pairs():
    cols = metrics.ITEM_COLUMNS
    gt = metrics._rows([_item(1, "Chuột", 100)], cols)
    pred = metrics._rows([LineItem(name="Phí vận chuyển", kind=4)], cols)
    assert score_table(gt, pred, cols).pairs == []


def test_zero_tax_rows_ignored():
    a = Invoice(tax_breakdown=[TaxBreakdown(tax_rate="8%", taxable_amount=100, tax_amount=8)])
    b = a.model_copy(update={"tax_breakdown": [*a.tax_breakdown, TaxBreakdown(tax_rate="10%", taxable_amount=0, tax_amount=0)]})
    s = evaluate({"x": b}, {"x": a}).summary()
    assert s["tax_row_f1"] == 1.0


def test_identity_on_xml_labels_is_perfect():
    s = evaluate(XML, XML, metrics.load_texts(XML)).summary()
    assert s["n_docs"] == 13
    for k in ("doc_critical_acc", "header_field_acc", "items_row_f1", "items_cell_f1", "tax_row_f1", "valid_rate"):
        assert s[k] == 1.0, k
    assert s["hallucination_rate"] == 0.0


def test_wrong_and_missing_predictions():
    doc_id, gt = next(iter(XML.items()))
    bad = gt.model_copy(update={"total_payment": gt.total_payment + 1000, "seller_name": None})
    res = evaluate({doc_id: bad}, {doc_id: gt})
    st = res.fields.set_index("field").status
    assert st["total_payment"] == "wrong" and st["seller_name"] == "fn"
    assert not res.docs.critical_ok.iloc[0] and not res.docs.valid.iloc[0]
    t = res.field_table().set_index("field")
    assert t.loc["total_payment", "precision"] == 0.0 and t.loc["seller_name", "recall"] == 0.0


def test_missing_prediction_counts_as_empty():
    doc_id, gt = next(iter(XML.items()))
    res = evaluate({}, {doc_id: gt})
    s = res.summary()
    assert s["doc_critical_acc"] == 0.0 and s["valid_rate"] == 0.0 and s["items_row_r"] == 0.0
    assert not (res.fields.status == "fp").any()


@pytest.mark.parametrize(
    "text, fname, value, ok",
    [
        # nhãn "Địa chỉ" chen giữa địa chỉ xuống dòng (004469bdc313)
        ("Số 18, ngách 41/82, phố Vọng, Thành phố\nĐịa chỉ (Address):\nHà Nội", "buyer_address",
         "SỐ 18 NGÁCH 41/82 PHỐ VỌNG THÀNH PHỐ HÀ NỘI", True),
        ("Thành phố Hà NộiMã số thuế(Tax code): 0102775246", "buyer_address", "THÀNH PHỐ HÀ NỘI", True),
        ("Thành phố Hà Nội", "buyer_address", "THÀNH PHỐ ĐÀ NẴNG", False),
        ("Ngày (date) 23tháng (month) 04năm (year) 2025", "issue_date", date(2025, 4, 23), True),
        ("Amount total: 382,320", "total_payment", 382320.0, True),
        ("Cộng: 1.024.873", "total_payment", 1024873.0, True),
        ("Cộng: 1.024.873", "total_payment", 1024870.0, False),
        ("Mã số thuế: 0 3 1 1 6 0 9 3 5 5 - 0 0 4", "seller_tax_code", "0311609355-004", True),
        ("Ký hiệu: 1K24TDA Số: 00550104", "number", "550104", True),
    ],
)  # fmt: skip
def test_source_index_supports(text, fname, value, ok):
    assert SourceIndex.from_text(text).supports(fname, value) is ok


def test_review_stats_with_reviewed_labels(tmp_path, monkeypatch):
    doc_id, gt = next(iter(XML.items()))
    manual, claude = tmp_path / "manual", tmp_path / "claude"
    manual.mkdir(), claude.mkdir()
    (claude / f"{doc_id}.json").write_text(gt.model_copy(update={"number": "1"}).model_dump_json(), encoding="utf-8")
    (manual / f"{doc_id}.json").write_text(gt.model_dump_json(), encoding="utf-8")
    meta = {"doc_id": doc_id, "changed_from_prelabel": ["number"], "seconds_spent": 42.0}
    (manual / f"{doc_id}.meta.json").write_text(json.dumps(meta), encoding="utf-8")
    monkeypatch.setitem(metrics.LABEL_DIRS, "manual", manual)
    monkeypatch.setitem(metrics.LABEL_DIRS, "claude", claude)
    out = label_quality.review_stats()
    assert "Đã duyệt **1** HĐ" in out and "| number | 1 | 100.0% |" in out
    assert "trung vị 42 s" in out


def test_label_stats_counts_match_ground_truth():
    from src.eval.label_quality import label_stats
    from src.eval.metrics import load_ground_truth

    gts, _ = load_ground_truth(allow_draft=False)
    table = label_stats()
    row = next(ln for ln in table.splitlines() if ln.startswith("| tất cả"))
    cells = [c.strip() for c in row.strip("|").split("|")]
    assert int(cells[1]) == len(gts)
    assert int(cells[4]) == sum(len(g.items) for g in gts.values())
    assert int(cells[-2]) + int(cells[-1]) <= len(gts)  # HĐ 1 thuế suất + HĐ ≥ 2 thuế suất (còn HĐ 0 thuế suất)
