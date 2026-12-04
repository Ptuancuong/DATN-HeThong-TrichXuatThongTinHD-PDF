"""Bảng so sánh phương pháp: tách thời gian theo phần cứng, tính mức suy giảm seen/unseen."""
from __future__ import annotations

import json

import pandas as pd
import pytest

from src.eval import compare


@pytest.mark.parametrize(
    "gpu, expected",
    [
        ("NVIDIA GeForce RTX 3060 Laptop GPU, 6144 MiB, 621.40", "RTX 3060 Laptop GPU"),
        ("Tesla T4, 15360 MiB, 550.54", "T4"),
        (None, "CPU/không rõ"),
        ("", "CPU/không rõ"),
    ],
)
def test_short_gpu(gpu, expected):
    assert compare.short_gpu(gpu) == expected


def test_runtime_split_by_hardware(tmp_path):
    runs = [
        {"started": "2026-11-26T09:00:00", "hardware": {"gpu": "NVIDIA GeForce RTX 3060 Laptop GPU, 6144 MiB, 621.40"}},
        {"started": "2026-11-27T01:00:00", "hardware": {"gpu": "Tesla T4, 15360 MiB, 550.54"}},
    ]
    (tmp_path / "_run.json").write_text(json.dumps(runs), encoding="utf-8")
    pd.DataFrame([
        {"doc_id": "a", "seconds": 50.0},  # runner cũ, không có run_started → lượt sớm nhất (laptop)
        {"doc_id": "b", "seconds": 6.0, "run_started": "2026-11-27T01:00:00"},
    ]).to_csv(tmp_path / "_runtime.csv", index=False)  # fmt: skip
    rt = compare.runtime_by_hardware(tmp_path, compare.load_runs(tmp_path))
    assert dict(zip(rt.doc_id, rt.hardware)) == {"a": "RTX 3060 Laptop GPU", "b": "T4"}


def test_runtime_legacy_rows_not_assigned_by_clock(tmp_path):
    # Thực tế m2_4b_zs: Kaggle ghi giờ UTC (00:07) < laptop UTC+7 (04:52) dù chạy sau → dòng cũ vẫn phải về laptop
    runs = [
        {"started": "2026-11-26T00:07:34", "hardware": {"gpu": "Tesla T4, 15360 MiB, 580.178.04"}},
        {"started": "2026-11-26T04:52:49", "hardware": {"gpu": "NVIDIA GeForce RTX 3060 Laptop GPU, 6144 MiB, 621.40"}},
    ]
    (tmp_path / "_run.json").write_text(json.dumps(runs), encoding="utf-8")
    pd.DataFrame([
        {"doc_id": "dev1", "seconds": 54.0},
        {"doc_id": "test1", "seconds": 18.0, "run_started": "2026-11-26T00:07:34"},
    ]).to_csv(tmp_path / "_runtime.csv", index=False)  # fmt: skip
    rt = compare.runtime_by_hardware(tmp_path, compare.load_runs(tmp_path))
    assert dict(zip(rt.doc_id, rt.hardware)) == {"dev1": "RTX 3060 Laptop GPU", "test1": "T4"}


def test_shot_ids_from_all_runs():
    assert compare.shot_ids([{"shots": ["x", "y"]}, {"shots": ["x"]}, {}]) == {"x", "y"}


def test_generalization_delta_in_points():
    acc = pd.DataFrame([
        {"method": "m", "split": "dev", "doc_critical_acc": 0.9},
        {"method": "m", "split": "test_seen", "doc_critical_acc": 0.84},
        {"method": "m", "split": "test_unseen", "doc_critical_acc": 0.80},
    ])  # fmt: skip
    g = compare.generalization(acc).iloc[0]
    assert g["Δ test_seen − dev (điểm %)"] == pytest.approx(-6.0)
    assert g["Δ test_unseen − dev (điểm %)"] == pytest.approx(-10.0)


def test_generalization_only_dev():
    acc = pd.DataFrame([{"method": "m", "split": "dev", "doc_critical_acc": 0.5}])
    g = compare.generalization(acc)
    assert g.at[0, "dev"] == 0.5 and "Δ test_unseen − dev (điểm %)" not in g
