# Kết quả đánh giá: gd2_llm_phi4_mini_k0_dev_n30

Sinh bởi `src/eval/metrics.py`. Phương pháp `gd2_llm_phi4_mini_k0`, 30 HĐ có nhãn.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 30 |
| HĐ đúng toàn bộ trường quan trọng | 0.033 |
| Độ chính xác trường quan trọng | 0.638 |
| Độ chính xác mọi trường header | 0.676 |
| Dòng hàng: row-F1 | 0.021 |
| Dòng hàng: cell-F1 | 0.518 |
| Tổng hợp thuế: row-F1 | 0.300 |
| Tỉ lệ qua ràng buộc kế toán | 0.133 |
| Tỉ lệ giá trị không có trong text | 0.126 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 30 | 30 | 0.333 | 0.333 | 0.333 | 0.333 | — |
| series | 30 | 30 | 0.800 | 0.800 | 0.800 | 0.800 | — |
| number | 30 | 30 | 0.867 | 0.867 | 0.867 | 0.867 | — |
| tax_authority_code | 30 | 24 | 0.667 | 0.655 | 0.792 | 0.717 | — |
| currency | 30 | 30 | 0.900 | 0.900 | 0.900 | 0.900 | — |
| issue_date | 30 | 30 | 0.967 | 0.967 | 0.967 | 0.967 | — |
| seller_tax_code | 30 | 30 | 0.200 | 0.545 | 0.200 | 0.293 | — |
| buyer_tax_code | 30 | 30 | 0.433 | 0.867 | 0.433 | 0.578 | — |
| seller_name | 30 | 30 | 0.567 | 0.567 | 0.567 | 0.567 | 0.725 |
| seller_address | 30 | 30 | 0.633 | 0.633 | 0.633 | 0.633 | 0.767 |
| buyer_name | 30 | 30 | 0.867 | 0.867 | 0.867 | 0.867 | 0.867 |
| buyer_address | 30 | 30 | 0.733 | 0.733 | 0.733 | 0.733 | 0.848 |
| payment_method | 30 | 29 | 0.900 | 0.900 | 0.931 | 0.915 | 0.900 |
| total_before_tax | 30 | 30 | 0.600 | 0.600 | 0.600 | 0.600 | — |
| total_tax | 30 | 30 | 0.567 | 0.567 | 0.567 | 0.567 | — |
| total_discount | 30 | 0 | 1.000 | — | — | — | — |
| total_payment | 30 | 30 | 0.467 | 0.467 | 0.467 | 0.467 | — |
