"""Biểu đồ slide: định dạng số kiểu Việt Nam."""
from __future__ import annotations

import pytest

from src.slide_figures import vi_num


@pytest.mark.parametrize("s, expected", [("1,153", "1.153"), ("19.9%", "19,9%"), ("123 HĐ", "123 HĐ"),
                                         ("1,234.5", "1.234,5")])  # fmt: skip
def test_vi_num(s, expected):
    assert vi_num(s) == expected
