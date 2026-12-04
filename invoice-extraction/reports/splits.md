# Chia tập theo người bán

Sinh bởi `python -m src.split` (seed=42, nhóm áp đảo > 30 HĐ giữ 15, unseen ≈ 70 HĐ từ nhóm ≤ 9 HĐ, test_seen = 25% mỗi nhóm seen, tổng 200 HĐ gán nhãn tay).

## Tổng quan

| tập | số HĐ | số nhóm người bán | nhãn XML | cần gán tay |
|---|---|---|---|---|
| dev | 240 | 75 | 3 | 86 |
| test_seen | 50 | 18 | 10 | 40 |
| test_unseen | 71 | 31 | 0 | 71 |
| excluded | 71 | 3 | 0 | 0 |

Tổng số HĐ cần gán nhãn tay: **197**. Nhóm người bán vừa ở seen vừa ở unseen: **0** (phải bằng 0).

## HĐ bị loại

| lý do | số HĐ |
|---|---|
| capped | 66 |
| no_seller | 2 |
| unissued | 2 |
| not_buyer | 1 |

## Phân bố theo năm

| year_folder | dev | test_seen | test_unseen |
|---|---|---|---|
| 2022 | 52 | 9 | 19 |
| 2023 | 28 | 6 | 13 |
| 2024 | 40 | 5 | 16 |
| 2025 | 44 | 7 | 8 |
| 2026 | 76 | 23 | 15 |

## Phân bố theo nhóm nền tảng

| platform_group | dev | test_seen | test_unseen |
|---|---|---|---|
| bkav | 31 | 6 | 11 |
| easyinvoice | 6 | 0 | 12 |
| einvoice.com.vn | 16 | 5 | 0 |
| hilo | 18 | 5 | 0 |
| minvoice | 15 | 2 | 8 |
| misa | 38 | 7 | 12 |
| other | 22 | 0 | 11 |
| self | 29 | 13 | 1 |
| thaison | 37 | 8 | 12 |
| viettel | 28 | 4 | 4 |

## Phân bố theo loại ký hiệu

| series_kind | dev | test_seen | test_unseen |
|---|---|---|---|
| (không rõ) | 15 | 5 | 5 |
| D | 7 | 1 | 0 |
| M | 112 | 28 | 21 |
| T | 106 | 16 | 45 |
