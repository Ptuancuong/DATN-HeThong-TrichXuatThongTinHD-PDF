# Kết quả đánh giá: gd2_llm_qwen3_4b_instruct_2507_q4_k_m_k0_dev_n30

Sinh bởi `src/eval/metrics.py`. Phương pháp `gd2_llm_qwen3_4b_instruct_2507_q4_k_m_k0`, 30 HĐ có nhãn.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 30 |
| HĐ đúng toàn bộ trường quan trọng | 0.833 |
| Độ chính xác trường quan trọng | 0.971 |
| Độ chính xác mọi trường header | 0.965 |
| Dòng hàng: row-F1 | 0.283 |
| Dòng hàng: cell-F1 | 0.814 |
| Tổng hợp thuế: row-F1 | 0.903 |
| Tỉ lệ qua ràng buộc kế toán | 0.667 |
| Tỉ lệ giá trị không có trong text | 0.002 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 30 | 30 | 0.967 | 0.967 | 0.967 | 0.967 | — |
| series | 30 | 30 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 30 | 30 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 30 | 24 | 0.967 | 0.960 | 1.000 | 0.980 | — |
| currency | 30 | 30 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 30 | 30 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 30 | 30 | 0.933 | 0.933 | 0.933 | 0.933 | — |
| buyer_tax_code | 30 | 30 | 0.967 | 1.000 | 0.967 | 0.983 | — |
| seller_name | 30 | 30 | 0.900 | 0.900 | 0.900 | 0.900 | 0.952 |
| seller_address | 30 | 30 | 0.867 | 0.867 | 0.867 | 0.867 | 0.945 |
| buyer_name | 30 | 30 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| buyer_address | 30 | 30 | 0.967 | 0.967 | 0.967 | 0.967 | 0.994 |
| payment_method | 30 | 29 | 0.967 | 0.966 | 0.966 | 0.966 | 0.990 |
| total_before_tax | 30 | 30 | 0.867 | 0.867 | 0.867 | 0.867 | — |
| total_tax | 30 | 30 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| total_discount | 30 | 0 | 1.000 | — | — | — | — |
| total_payment | 30 | 30 | 1.000 | 1.000 | 1.000 | 1.000 | — |
