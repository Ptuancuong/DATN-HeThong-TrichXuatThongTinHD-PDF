"""Test báo cáo giai đoạn 2 (`src/eval/gd2.py`): ghép VRAM theo model."""
from __future__ import annotations

import pandas as pd

from src.eval.gd2 import vram_table


def test_vram_first_run_and_latest_suffix():
    # Thứ tự thật trong reports/gd2_vram.csv: sàng lọc zero-shot trước, few-shot (ngữ cảnh dài) sau
    v = pd.DataFrame({
        "model": ["qwen3:4b-instruct-2507-q4_K_M", "phi4-mini:latest", "qwen3:4b-instruct-2507-q4_K_M"],
        "vram_gb": [3.88, 3.73, 4.49], "size_gb": [3.88, 3.73, 4.49],
    })  # fmt: skip
    t = vram_table(v).set_index("model").vram_gb
    assert t["qwen3:4b-instruct-2507-q4_K_M"] == 3.88
    assert t["phi4-mini"] == 3.73


def test_benchmark_speed_dirs_match_runner_names():
    # Thư mục đo tốc độ của Qwen3-4B phải đúng tên runner đặt cho lượt quét (k=0 ↔ zero-shot, k=2 ↔ few-shot)
    from src.eval.gd2 import BENCH
    from src.methods.run import custom_name

    speed = {m: s for _, _, m, s in BENCH if s}
    assert speed["m2_4b_zs"] == custom_name("qwen3:4b-instruct-2507-q4_K_M", 0)
    assert speed["m2_4b_fs"] == custom_name("qwen3:4b-instruct-2507-q4_K_M", 2)
    assert len({m for _, _, m, _ in BENCH}) == len(BENCH)
