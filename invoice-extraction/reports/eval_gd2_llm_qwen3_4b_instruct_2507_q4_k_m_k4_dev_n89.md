# Kết quả đánh giá: gd2_llm_qwen3_4b_instruct_2507_q4_k_m_k4_dev_n89

Sinh bởi `src/eval/metrics.py`. Phương pháp `gd2_llm_qwen3_4b_instruct_2507_q4_k_m_k4`, 85 HĐ có nhãn. Loại 4 HĐ few-shot khỏi phần chấm.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 85 |
| HĐ đúng toàn bộ trường quan trọng | 0.906 |
| Độ chính xác trường quan trọng | 0.982 |
| Độ chính xác mọi trường header | 0.971 |
| Dòng hàng: row-F1 | 0.506 |
| Dòng hàng: cell-F1 | 0.895 |
| Tổng hợp thuế: row-F1 | 0.902 |
| Tỉ lệ qua ràng buộc kế toán | 0.800 |
| Tỉ lệ giá trị không có trong text | 0.006 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 85 | 85 | 0.965 | 0.965 | 0.965 | 0.965 | — |
| series | 85 | 85 | 0.976 | 0.976 | 0.976 | 0.976 | — |
| number | 85 | 85 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 85 | 72 | 0.988 | 0.986 | 1.000 | 0.993 | — |
| currency | 85 | 85 | 0.988 | 0.988 | 0.988 | 0.988 | — |
| issue_date | 85 | 85 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 85 | 85 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| buyer_tax_code | 85 | 85 | 0.988 | 0.988 | 0.988 | 0.988 | — |
| seller_name | 85 | 85 | 0.929 | 0.929 | 0.929 | 0.929 | 0.944 |
| seller_address | 85 | 85 | 0.894 | 0.894 | 0.894 | 0.894 | 0.936 |
| buyer_name | 85 | 85 | 0.965 | 0.965 | 0.965 | 0.965 | 0.986 |
| buyer_address | 85 | 85 | 0.953 | 0.953 | 0.953 | 0.953 | 0.984 |
| payment_method | 85 | 83 | 0.965 | 0.976 | 0.964 | 0.970 | 0.981 |
| total_before_tax | 85 | 85 | 0.929 | 0.929 | 0.929 | 0.929 | — |
| total_tax | 85 | 85 | 0.965 | 0.965 | 0.965 | 0.965 | — |
| total_discount | 85 | 0 | 1.000 | — | — | — | — |
| total_payment | 85 | 85 | 1.000 | 1.000 | 1.000 | 1.000 | — |
