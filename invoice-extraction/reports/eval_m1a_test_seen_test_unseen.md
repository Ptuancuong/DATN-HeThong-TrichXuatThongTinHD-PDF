# Kết quả đánh giá: m1a_test_seen_test_unseen

Sinh bởi `src/eval/metrics.py`. Phương pháp `m1a`, 121 HĐ có nhãn.

## Tổng quan theo tập

| độ đo | test_seen | test_unseen |
|---|---|---|
| Số HĐ | 50 | 71 |
| HĐ đúng toàn bộ trường quan trọng | 0.160 | 0.239 |
| Độ chính xác trường quan trọng | 0.331 | 0.429 |
| Độ chính xác mọi trường header | 0.404 | 0.503 |
| Dòng hàng: row-F1 | 0.065 | 0.196 |
| Dòng hàng: cell-F1 | 0.418 | 0.492 |
| Tổng hợp thuế: row-F1 | 0.213 | 0.312 |
| Tỉ lệ qua ràng buộc kế toán | 0.940 | 0.775 |
| Tỉ lệ giá trị không có trong text | 0.000 | 0.000 |

## Theo trường: test_seen

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 50 | 50 | 0.380 | 1.000 | 0.380 | 0.551 | — |
| series | 50 | 50 | 0.380 | 1.000 | 0.380 | 0.551 | — |
| number | 50 | 50 | 0.360 | 1.000 | 0.360 | 0.529 | — |
| tax_authority_code | 50 | 37 | 0.580 | 1.000 | 0.432 | 0.604 | — |
| currency | 50 | 50 | 0.420 | 1.000 | 0.420 | 0.592 | — |
| issue_date | 50 | 50 | 0.380 | 1.000 | 0.380 | 0.551 | — |
| seller_tax_code | 50 | 50 | 0.400 | 1.000 | 0.400 | 0.571 | — |
| buyer_tax_code | 50 | 50 | 0.400 | 1.000 | 0.400 | 0.571 | — |
| seller_name | 50 | 50 | 0.340 | 0.850 | 0.340 | 0.486 | 0.373 |
| seller_address | 50 | 50 | 0.320 | 0.800 | 0.320 | 0.457 | 0.363 |
| buyer_name | 50 | 50 | 0.400 | 1.000 | 0.400 | 0.571 | 0.400 |
| buyer_address | 50 | 50 | 0.360 | 0.900 | 0.360 | 0.514 | 0.398 |
| payment_method | 50 | 50 | 0.400 | 1.000 | 0.400 | 0.571 | 0.400 |
| total_before_tax | 50 | 50 | 0.260 | 0.684 | 0.260 | 0.377 | — |
| total_tax | 50 | 50 | 0.260 | 1.000 | 0.260 | 0.413 | — |
| total_discount | 50 | 3 | 0.940 | — | 0.000 | 0.000 | — |
| total_payment | 50 | 50 | 0.280 | 1.000 | 0.280 | 0.438 | — |

## Theo trường: test_unseen

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 71 | 71 | 0.535 | 1.000 | 0.535 | 0.697 | — |
| series | 71 | 71 | 0.535 | 1.000 | 0.535 | 0.697 | — |
| number | 71 | 71 | 0.521 | 1.000 | 0.521 | 0.685 | — |
| tax_authority_code | 71 | 60 | 0.592 | 1.000 | 0.517 | 0.681 | — |
| currency | 71 | 71 | 0.549 | 1.000 | 0.549 | 0.709 | — |
| issue_date | 71 | 71 | 0.549 | 1.000 | 0.549 | 0.709 | — |
| seller_tax_code | 71 | 71 | 0.535 | 0.974 | 0.535 | 0.691 | — |
| buyer_tax_code | 71 | 71 | 0.549 | 1.000 | 0.549 | 0.709 | — |
| seller_name | 71 | 71 | 0.352 | 0.641 | 0.352 | 0.455 | 0.352 |
| seller_address | 71 | 71 | 0.451 | 0.914 | 0.451 | 0.604 | 0.489 |
| buyer_name | 71 | 71 | 0.549 | 1.000 | 0.549 | 0.709 | 0.549 |
| buyer_address | 71 | 71 | 0.493 | 0.897 | 0.493 | 0.636 | 0.493 |
| payment_method | 71 | 70 | 0.535 | 1.000 | 0.529 | 0.692 | 0.529 |
| total_before_tax | 71 | 70 | 0.282 | 0.731 | 0.271 | 0.396 | — |
| total_tax | 71 | 70 | 0.282 | 1.000 | 0.271 | 0.427 | — |
| total_discount | 71 | 4 | 0.944 | — | 0.000 | 0.000 | — |
| total_payment | 71 | 71 | 0.296 | 1.000 | 0.296 | 0.457 | — |
