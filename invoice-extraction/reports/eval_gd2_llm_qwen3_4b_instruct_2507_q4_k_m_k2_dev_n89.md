# Kết quả đánh giá: gd2_llm_qwen3_4b_instruct_2507_q4_k_m_k2_dev_n89

Sinh bởi `src/eval/metrics.py`. Phương pháp `gd2_llm_qwen3_4b_instruct_2507_q4_k_m_k2`, 87 HĐ có nhãn. Loại 2 HĐ few-shot khỏi phần chấm.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 87 |
| HĐ đúng toàn bộ trường quan trọng | 0.897 |
| Độ chính xác trường quan trọng | 0.980 |
| Độ chính xác mọi trường header | 0.974 |
| Dòng hàng: row-F1 | 0.543 |
| Dòng hàng: cell-F1 | 0.904 |
| Tổng hợp thuế: row-F1 | 0.909 |
| Tỉ lệ qua ràng buộc kế toán | 0.828 |
| Tỉ lệ giá trị không có trong text | 0.006 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 87 | 87 | 0.966 | 0.966 | 0.966 | 0.966 | — |
| series | 87 | 87 | 0.977 | 0.977 | 0.977 | 0.977 | — |
| number | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 87 | 74 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| currency | 87 | 87 | 0.989 | 0.989 | 0.989 | 0.989 | — |
| issue_date | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| buyer_tax_code | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 87 | 87 | 0.931 | 0.931 | 0.931 | 0.931 | 0.946 |
| seller_address | 87 | 87 | 0.908 | 0.908 | 0.908 | 0.908 | 0.949 |
| buyer_name | 87 | 87 | 0.977 | 0.977 | 0.977 | 0.977 | 0.998 |
| buyer_address | 87 | 87 | 0.954 | 0.954 | 0.954 | 0.954 | 0.987 |
| payment_method | 87 | 85 | 0.977 | 0.976 | 0.976 | 0.976 | 0.993 |
| total_before_tax | 87 | 87 | 0.931 | 0.931 | 0.931 | 0.931 | — |
| total_tax | 87 | 87 | 0.966 | 0.966 | 0.966 | 0.966 | — |
| total_discount | 87 | 0 | 0.989 | 0.000 | — | 0.000 | — |
| total_payment | 87 | 87 | 0.989 | 1.000 | 0.989 | 0.994 | — |
