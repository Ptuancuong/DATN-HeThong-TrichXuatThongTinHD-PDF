# Kết quả đánh giá: gd2_llm_qwen3_4b_instruct_2507_q4_k_m_k1_dev_n89

Sinh bởi `src/eval/metrics.py`. Phương pháp `gd2_llm_qwen3_4b_instruct_2507_q4_k_m_k1`, 88 HĐ có nhãn. Loại 1 HĐ few-shot khỏi phần chấm.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 88 |
| HĐ đúng toàn bộ trường quan trọng | 0.864 |
| Độ chính xác trường quan trọng | 0.976 |
| Độ chính xác mọi trường header | 0.973 |
| Dòng hàng: row-F1 | 0.513 |
| Dòng hàng: cell-F1 | 0.892 |
| Tổng hợp thuế: row-F1 | 0.902 |
| Tỉ lệ qua ràng buộc kế toán | 0.761 |
| Tỉ lệ giá trị không có trong text | 0.003 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 88 | 88 | 0.966 | 0.966 | 0.966 | 0.966 | — |
| series | 88 | 88 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 88 | 88 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 88 | 75 | 0.989 | 0.987 | 1.000 | 0.993 | — |
| currency | 88 | 88 | 0.989 | 0.989 | 0.989 | 0.989 | — |
| issue_date | 88 | 88 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 88 | 88 | 0.966 | 1.000 | 0.966 | 0.983 | — |
| buyer_tax_code | 88 | 88 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 88 | 88 | 0.943 | 0.943 | 0.943 | 0.943 | 0.954 |
| seller_address | 88 | 88 | 0.909 | 0.909 | 0.909 | 0.909 | 0.951 |
| buyer_name | 88 | 88 | 0.989 | 0.989 | 0.989 | 0.989 | 0.999 |
| buyer_address | 88 | 88 | 0.955 | 0.955 | 0.955 | 0.955 | 0.988 |
| payment_method | 88 | 86 | 0.977 | 0.977 | 0.977 | 0.977 | 0.993 |
| total_before_tax | 88 | 88 | 0.875 | 0.875 | 0.875 | 0.875 | — |
| total_tax | 88 | 88 | 0.989 | 0.989 | 0.989 | 0.989 | — |
| total_discount | 88 | 0 | 1.000 | — | — | — | — |
| total_payment | 88 | 88 | 1.000 | 1.000 | 1.000 | 1.000 | — |
