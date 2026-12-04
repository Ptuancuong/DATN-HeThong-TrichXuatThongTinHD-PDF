# Kết quả đánh giá: gd2_llm_llama3.2_3b_k0_dev_n30

Sinh bởi `src/eval/metrics.py`. Phương pháp `gd2_llm_llama3.2_3b_k0`, 30 HĐ có nhãn.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 30 |
| HĐ đúng toàn bộ trường quan trọng | 0.067 |
| Độ chính xác trường quan trọng | 0.667 |
| Độ chính xác mọi trường header | 0.739 |
| Dòng hàng: row-F1 | 0.150 |
| Dòng hàng: cell-F1 | 0.636 |
| Tổng hợp thuế: row-F1 | 0.341 |
| Tỉ lệ qua ràng buộc kế toán | 0.133 |
| Tỉ lệ giá trị không có trong text | 0.113 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 30 | 30 | 0.433 | 0.433 | 0.433 | 0.433 | — |
| series | 30 | 30 | 0.233 | 0.233 | 0.233 | 0.233 | — |
| number | 30 | 30 | 0.967 | 0.967 | 0.967 | 0.967 | — |
| tax_authority_code | 30 | 24 | 0.933 | 0.923 | 1.000 | 0.960 | — |
| currency | 30 | 30 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 30 | 30 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 30 | 30 | 0.467 | 0.483 | 0.467 | 0.475 | — |
| buyer_tax_code | 30 | 30 | 0.567 | 0.944 | 0.567 | 0.708 | — |
| seller_name | 30 | 30 | 0.700 | 0.700 | 0.700 | 0.700 | 0.797 |
| seller_address | 30 | 30 | 0.733 | 0.733 | 0.733 | 0.733 | 0.861 |
| buyer_name | 30 | 30 | 0.800 | 0.828 | 0.800 | 0.814 | 0.800 |
| buyer_address | 30 | 30 | 0.767 | 0.852 | 0.767 | 0.807 | 0.845 |
| payment_method | 30 | 29 | 0.967 | 0.967 | 1.000 | 0.983 | 0.967 |
| total_before_tax | 30 | 30 | 0.533 | 0.533 | 0.533 | 0.533 | — |
| total_tax | 30 | 30 | 0.633 | 0.633 | 0.633 | 0.633 | — |
| total_discount | 30 | 0 | 1.000 | — | — | — | — |
| total_payment | 30 | 30 | 0.833 | 0.833 | 0.833 | 0.833 | — |
