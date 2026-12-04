# Kết quả đánh giá: m1a_dev

Sinh bởi `src/eval/metrics.py`. Phương pháp `m1a`, 89 HĐ có nhãn.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 89 |
| HĐ đúng toàn bộ trường quan trọng | 0.438 |
| Độ chính xác trường quan trọng | 0.486 |
| Độ chính xác mọi trường header | 0.523 |
| Dòng hàng: row-F1 | 0.456 |
| Dòng hàng: cell-F1 | 0.613 |
| Tổng hợp thuế: row-F1 | 0.532 |
| Tỉ lệ qua ràng buộc kế toán | 0.944 |
| Tỉ lệ giá trị không có trong text | 0.000 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 89 | 89 | 0.506 | 1.000 | 0.506 | 0.672 | — |
| series | 89 | 89 | 0.506 | 1.000 | 0.506 | 0.672 | — |
| number | 89 | 89 | 0.517 | 1.000 | 0.517 | 0.681 | — |
| tax_authority_code | 89 | 76 | 0.607 | 1.000 | 0.539 | 0.701 | — |
| currency | 89 | 89 | 0.517 | 1.000 | 0.517 | 0.681 | — |
| issue_date | 89 | 89 | 0.517 | 1.000 | 0.517 | 0.681 | — |
| seller_tax_code | 89 | 89 | 0.506 | 1.000 | 0.506 | 0.672 | — |
| buyer_tax_code | 89 | 89 | 0.506 | 1.000 | 0.506 | 0.672 | — |
| seller_name | 89 | 89 | 0.438 | 0.848 | 0.438 | 0.578 | 0.458 |
| seller_address | 89 | 89 | 0.416 | 0.822 | 0.416 | 0.552 | 0.463 |
| buyer_name | 89 | 89 | 0.483 | 1.000 | 0.483 | 0.652 | 0.483 |
| buyer_address | 89 | 89 | 0.494 | 0.957 | 0.494 | 0.652 | 0.505 |
| payment_method | 89 | 87 | 0.528 | 1.000 | 0.517 | 0.682 | 0.517 |
| total_before_tax | 89 | 89 | 0.449 | 0.909 | 0.449 | 0.602 | — |
| total_tax | 89 | 89 | 0.449 | 1.000 | 0.449 | 0.620 | — |
| total_discount | 89 | 0 | 1.000 | — | — | — | — |
| total_payment | 89 | 89 | 0.461 | 1.000 | 0.461 | 0.631 | — |
