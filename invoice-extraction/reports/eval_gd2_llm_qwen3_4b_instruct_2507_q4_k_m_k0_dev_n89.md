# Kết quả đánh giá: gd2_llm_qwen3_4b_instruct_2507_q4_k_m_k0_dev_n89

Sinh bởi `src/eval/metrics.py`. Phương pháp `gd2_llm_qwen3_4b_instruct_2507_q4_k_m_k0`, 89 HĐ có nhãn.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 89 |
| HĐ đúng toàn bộ trường quan trọng | 0.820 |
| Độ chính xác trường quan trọng | 0.963 |
| Độ chính xác mọi trường header | 0.960 |
| Dòng hàng: row-F1 | 0.329 |
| Dòng hàng: cell-F1 | 0.825 |
| Tổng hợp thuế: row-F1 | 0.870 |
| Tỉ lệ qua ràng buộc kế toán | 0.674 |
| Tỉ lệ giá trị không có trong text | 0.004 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 89 | 89 | 0.966 | 0.966 | 0.966 | 0.966 | — |
| series | 89 | 89 | 0.989 | 0.989 | 0.989 | 0.989 | — |
| number | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 89 | 76 | 0.989 | 0.987 | 1.000 | 0.993 | — |
| currency | 89 | 89 | 0.989 | 0.989 | 0.989 | 0.989 | — |
| issue_date | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 89 | 89 | 0.933 | 0.943 | 0.933 | 0.938 | — |
| buyer_tax_code | 89 | 89 | 0.944 | 0.977 | 0.944 | 0.960 | — |
| seller_name | 89 | 89 | 0.910 | 0.910 | 0.910 | 0.910 | 0.936 |
| seller_address | 89 | 89 | 0.888 | 0.888 | 0.888 | 0.888 | 0.937 |
| buyer_name | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| buyer_address | 89 | 89 | 0.955 | 0.955 | 0.955 | 0.955 | 0.980 |
| payment_method | 89 | 87 | 0.944 | 0.953 | 0.943 | 0.948 | 0.974 |
| total_before_tax | 89 | 89 | 0.876 | 0.876 | 0.876 | 0.876 | — |
| total_tax | 89 | 89 | 0.944 | 0.944 | 0.944 | 0.944 | — |
| total_discount | 89 | 0 | 1.000 | — | — | — | — |
| total_payment | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
