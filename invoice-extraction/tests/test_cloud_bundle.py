"""Đóng gói lên Kaggle và gộp kết quả về: không lọt file ngoài vùng, không mất thời gian chạy của lượt trên máy."""
from __future__ import annotations

import json
import zipfile

import pandas as pd
import pytest

from src import cloud_bundle as cb
from src.methods.run import load_runs, record_run


@pytest.mark.parametrize(
    "name, expected",
    [
        ("data/predictions/m2_4b_fs/abc.json", "data/predictions/m2_4b_fs/abc.json"),
        ("invoice-extraction/reports/eval_m2_4b_fs_test_seen.md", "reports/eval_m2_4b_fs_test_seen.md"),
        ("data\\predictions\\m2\\_runtime.csv", "data/predictions/m2/_runtime.csv"),
        ("../evil.py", None),
        ("data/predictions/../../src/x.py", None),
        ("/etc/passwd", None),
        ("src/methods/run.py", None),  # code không được ghi đè từ kết quả cloud
        ("data/labels/manual/x.json", None),  # nhãn cũng không
        ("data/predictions/m2/", None),
    ],
)
def test_safe_member(name, expected):
    assert cb._safe_member(name) == expected


def test_merge_runtime_keeps_newer_run_and_local_rows():
    local = pd.DataFrame([
        {"doc_id": "a", "seconds": 50.0},  # lượt dev cũ trên laptop (chưa có run_started)
        {"doc_id": "b", "seconds": 40.0},  # chỉ có trên máy (chạy sau khi đóng gói)
    ])  # fmt: skip
    remote = pd.DataFrame([
        {"doc_id": "a", "seconds": 50.0},  # bản sao cũ đi kèm gói
        {"doc_id": "t", "seconds": 6.0, "run_started": "2026-11-27T01:00:00"},  # test trên Kaggle
    ])  # fmt: skip
    m = cb.merge_runtime(local, remote).set_index("doc_id")
    assert sorted(m.index) == ["a", "b", "t"]
    assert m.at["b", "seconds"] == 40.0 and m.at["t", "seconds"] == 6.0


def test_merge_runtime_prefers_later_run():
    local = pd.DataFrame([{"doc_id": "a", "seconds": 9.0, "run_started": "2026-11-26T10:00:00"}])
    remote = pd.DataFrame([{"doc_id": "a", "seconds": 3.0, "run_started": "2026-11-27T10:00:00"}])
    assert cb.merge_runtime(local, remote).seconds.tolist() == [3.0]


def test_merge_runs_dedup_and_sorted():
    a, b = {"started": "2026-11-26T10:00:00", "gpu": "3060"}, {"started": "2026-11-27T01:00:00", "gpu": "T4"}
    assert cb.merge_runs([a], [a, b]) == [a, b]


def test_record_run_appends_and_reads_old_format(tmp_path):
    (tmp_path / "_run.json").write_text(json.dumps({"started": "s1", "gpu": "3060"}), encoding="utf-8")
    record_run(tmp_path, {"started": "s2", "gpu": "T4"})
    record_run(tmp_path, {"started": "s2", "gpu": "T4"})  # cùng lượt ghi lại → không nhân đôi
    assert [r["gpu"] for r in load_runs(tmp_path)] == ["3060", "T4"]


def test_unpack_merges_only_allowed(tmp_path):
    pred = tmp_path / "data/predictions/m2_x"
    pred.mkdir(parents=True)
    pd.DataFrame([{"doc_id": "a", "seconds": 1.0}]).to_csv(pred / "_runtime.csv", index=False)
    (pred / "_run.json").write_text(json.dumps({"started": "s1"}), encoding="utf-8")
    res = tmp_path / "results.zip"
    with zipfile.ZipFile(res, "w") as z:
        z.writestr("data/predictions/m2_x/t.json", "{}")
        z.writestr("data/predictions/m2_x/_runtime.csv", "doc_id,seconds,run_started\nt,2.0,s2\n")
        z.writestr("data/predictions/m2_x/_run.json", json.dumps([{"started": "s2"}]))
        z.writestr("reports/eval_m2_x_test_seen.md", "# r")
        z.writestr("src/schema.py", "hỏng")
    counts = cb.unpack(res, root=tmp_path)
    assert counts["skipped"] == 1 and not (tmp_path / "src").exists()
    assert sorted(pd.read_csv(pred / "_runtime.csv").doc_id) == ["a", "t"]
    assert [r["started"] for r in load_runs(pred)] == ["s1", "s2"]
    assert (tmp_path / "reports/eval_m2_x_test_seen.md").exists()


def test_pack_files_has_inputs_but_no_pdf_or_cache():
    rel = {p.relative_to(cb.config.PROJECT_DIR).as_posix() for p in cb.pack_files()}
    assert "src/methods/run.py" in rel and "data/splits/splits.csv" in rel
    assert any(r.startswith("data/processed/text/") for r in rel)
    assert any(r.startswith("data/labels/manual/") for r in rel)
    assert not any(r.endswith((".pdf", ".pyc", ".zip")) for r in rel)
