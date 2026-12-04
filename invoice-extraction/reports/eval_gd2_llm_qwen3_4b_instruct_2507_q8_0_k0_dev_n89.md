# Kết quả đánh giá: gd2_llm_qwen3_4b_instruct_2507_q8_0_k0_dev_n89

Sinh bởi `src/eval/metrics.py`. Phương pháp `gd2_llm_qwen3_4b_instruct_2507_q8_0_k0`, 89 HĐ có nhãn.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 89 |
| HĐ đúng toàn bộ trường quan trọng | 0.843 |
| Độ chính xác trường quan trọng | 0.970 |
| Độ chính xác mọi trường header | 0.964 |
| Dòng hàng: row-F1 | 0.361 |
| Dòng hàng: cell-F1 | 0.825 |
| Tổng hợp thuế: row-F1 | 0.902 |
| Tỉ lệ qua ràng buộc kế toán | 0.775 |
| Tỉ lệ giá trị không có trong text | 0.002 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 89 | 89 | 0.966 | 0.966 | 0.966 | 0.966 | — |
| series | 89 | 89 | 0.989 | 0.989 | 0.989 | 0.989 | — |
| number | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 89 | 76 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| currency | 89 | 89 | 0.989 | 0.989 | 0.989 | 0.989 | — |
| issue_date | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 89 | 89 | 0.955 | 0.966 | 0.955 | 0.960 | — |
| buyer_tax_code | 89 | 89 | 0.955 | 0.977 | 0.955 | 0.966 | — |
| seller_name | 89 | 89 | 0.910 | 0.910 | 0.910 | 0.910 | 0.946 |
| seller_address | 89 | 89 | 0.899 | 0.899 | 0.899 | 0.899 | 0.952 |
| buyer_name | 89 | 89 | 0.978 | 0.978 | 0.978 | 0.978 | 0.992 |
| buyer_address | 89 | 89 | 0.944 | 0.944 | 0.944 | 0.944 | 0.969 |
| payment_method | 89 | 87 | 0.955 | 0.965 | 0.954 | 0.960 | 0.970 |
| total_before_tax | 89 | 89 | 0.876 | 0.876 | 0.876 | 0.876 | — |
| total_tax | 89 | 89 | 0.966 | 0.966 | 0.966 | 0.966 | — |
| total_discount | 89 | 0 | 1.000 | — | — | — | — |
| total_payment | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
