# Kết quả đánh giá: gd2_llm_gemma3_4b_k0_dev_n30

Sinh bởi `src/eval/metrics.py`. Phương pháp `gd2_llm_gemma3_4b_k0`, 30 HĐ có nhãn.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 30 |
| HĐ đúng toàn bộ trường quan trọng | 0.633 |
| Độ chính xác trường quan trọng | 0.905 |
| Độ chính xác mọi trường header | 0.839 |
| Dòng hàng: row-F1 | 0.208 |
| Dòng hàng: cell-F1 | 0.659 |
| Tổng hợp thuế: row-F1 | 0.319 |
| Tỉ lệ qua ràng buộc kế toán | 0.200 |
| Tỉ lệ giá trị không có trong text | 0.008 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 30 | 30 | 0.100 | 0.100 | 0.100 | 0.100 | — |
| series | 30 | 30 | 0.967 | 0.967 | 0.967 | 0.967 | — |
| number | 30 | 30 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 30 | 24 | 0.833 | 0.840 | 0.875 | 0.857 | — |
| currency | 30 | 30 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 30 | 30 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 30 | 30 | 0.800 | 0.800 | 0.800 | 0.800 | — |
| buyer_tax_code | 30 | 30 | 0.833 | 0.862 | 0.833 | 0.847 | — |
| seller_name | 30 | 30 | 0.700 | 0.700 | 0.700 | 0.700 | 0.863 |
| seller_address | 30 | 30 | 0.767 | 0.767 | 0.767 | 0.767 | 0.873 |
| buyer_name | 30 | 30 | 0.933 | 0.933 | 0.933 | 0.933 | 0.933 |
| buyer_address | 30 | 30 | 0.833 | 0.833 | 0.833 | 0.833 | 0.933 |
| payment_method | 30 | 29 | 0.933 | 0.964 | 0.931 | 0.947 | 0.931 |
| total_before_tax | 30 | 30 | 0.733 | 0.733 | 0.733 | 0.733 | — |
| total_tax | 30 | 30 | 0.933 | 0.933 | 0.933 | 0.933 | — |
| total_discount | 30 | 0 | 1.000 | — | — | — | — |
| total_payment | 30 | 30 | 0.900 | 0.900 | 0.900 | 0.900 | — |
