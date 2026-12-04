from __future__ import annotations

import pandas as pd
import pytest

from src import split
from src.split import assign_labeling, assign_splits, seller_group


@pytest.mark.parametrize(
    "seller, expected",
    [
        ("0104918404-002", "0104918404"),  # chi nhánh WinMart
        ("0313168515-006", "0313168515"),
        ("0110269067", "0110269067"),
        (" 0100109106 ", "0100109106"),
        (None, None),
        (float("nan"), None),
        ("", None),
    ],
)
def test_seller_group(seller, expected):
    assert seller_group(seller) == expected


def _feats() -> pd.DataFrame:
    """Dữ liệu giả có cấu trúc như thật: 1 nhóm áp đảo, chi nhánh, nhiều người bán 1 HĐ, HĐ không có MST."""
    rows = []

    def add(seller, n, xml=0):
        for i in range(n):
            rows.append({"doc_id": f"{seller or 'none'}_{len(rows):03d}", "seller": seller, "has_xml_label": i < xml})

    add("0104918404-002", 40, xml=10)  # nhóm áp đảo
    add("0313168515-003", 6)
    add("0313168515-006", 4)  # cùng công ty với dòng trên
    for k in range(12):
        add(f"01000000{k:02d}", 12)  # nhóm lớn, luôn ở phía seen
    for k in range(40):
        add(f"02000000{k:02d}", 1 + k % 3)
    add(None, 2)
    return pd.DataFrame(rows)


@pytest.fixture
def splits(monkeypatch):
    monkeypatch.setattr(split, "UNSEEN_TARGET", 20)
    return assign_labeling(assign_splits(_feats()), total=60)


def test_every_doc_assigned_once(splits):
    assert splits.doc_id.is_unique
    assert set(splits.split) == {"dev", "test_seen", "test_unseen", "excluded"}


def test_no_seller_group_on_both_sides(splits):
    kept = splits[splits.split != "excluded"]
    unseen = set(kept[kept.split == "test_unseen"].seller_group)
    seen = set(kept[kept.split != "test_unseen"].seller_group)
    assert unseen and not unseen & seen


def test_branches_stay_together(splits):
    sides = splits[splits.seller_group == "0313168515"].split.map(lambda s: s == "test_unseen")
    assert sides.nunique() == 1


def test_dominant_group_capped_with_xml_in_test_seen(splits):
    g = splits[splits.seller_group == "0104918404"]
    assert (g.split != "excluded").sum() == split.CAP_SIZE
    assert set(g[g.has_xml_label].split) == {"test_seen"}
    assert set(g[g.exclude_reason == "capped"].split) == {"excluded"}
    assert not g[g.split == "excluded"].has_xml_label.any()


def test_unknown_seller_excluded(splits):
    assert set(splits[splits.seller.isna()].exclude_reason) == {"no_seller"}


def test_large_groups_never_unseen(splits):
    big = splits[splits.seller_group.str.startswith("01000000", na=False)]
    assert "test_unseen" not in set(big.split)
    assert (big.split == "test_seen").sum() == 12 * int(12 * split.TEST_SEEN_FRAC)


def test_labeling_covers_all_test_and_hits_total(splits):
    test = splits[splits.split.isin(["test_seen", "test_unseen"])]
    assert set(test.label_source) <= {"xml", "manual"}
    assert set(splits[splits.split == "excluded"].label_source) == {"none"}
    assert (splits.label_source == "manual").sum() == 60


def test_label_order_test_before_dev(splits):
    todo = splits[splits.label_source == "manual"].sort_values("label_order")
    assert list(todo.label_order) == list(range(1, len(todo) + 1))
    rank = todo.split.map({"test_unseen": 0, "test_seen": 1, "dev": 2})
    assert rank.is_monotonic_increasing


def test_deterministic():
    a = assign_labeling(assign_splits(_feats()))
    b = assign_labeling(assign_splits(_feats()))
    pd.testing.assert_frame_equal(a, b)


def test_exclusions_do_not_reshuffle_other_docs():
    base = assign_labeling(assign_splits(_feats()))
    victim = base[base.label_source == "manual"].doc_id.iloc[0]
    out = split.apply_exclusions(base, {victim: "unissued"})
    row = out[out.doc_id == victim].iloc[0]
    assert (row.split, row.exclude_reason, row.label_source) == ("excluded", "unissued", "none")
    assert pd.isna(row.label_order)
    pd.testing.assert_frame_equal(out[out.doc_id != victim], base[base.doc_id != victim])
