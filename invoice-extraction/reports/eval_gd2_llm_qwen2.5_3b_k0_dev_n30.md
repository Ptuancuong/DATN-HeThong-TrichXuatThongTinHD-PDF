# Kết quả đánh giá: gd2_llm_qwen2.5_3b_k0_dev_n30

Sinh bởi `src/eval/metrics.py`. Phương pháp `gd2_llm_qwen2.5_3b_k0`, 30 HĐ có nhãn.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 30 |
| HĐ đúng toàn bộ trường quan trọng | 0.633 |
| Độ chính xác trường quan trọng | 0.852 |
| Độ chính xác mọi trường header | 0.829 |
| Dòng hàng: row-F1 | 0.066 |
| Dòng hàng: cell-F1 | 0.704 |
| Tổng hợp thuế: row-F1 | 0.667 |
| Tỉ lệ qua ràng buộc kế toán | 0.333 |
| Tỉ lệ giá trị không có trong text | 0.013 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 30 | 30 | 0.800 | 0.857 | 0.800 | 0.828 | — |
| series | 30 | 30 | 0.867 | 0.929 | 0.867 | 0.897 | — |
| number | 30 | 30 | 0.867 | 0.929 | 0.867 | 0.897 | — |
| tax_authority_code | 30 | 24 | 0.633 | 0.679 | 0.792 | 0.731 | — |
| currency | 30 | 30 | 0.933 | 1.000 | 0.933 | 0.966 | — |
| issue_date | 30 | 30 | 0.933 | 1.000 | 0.933 | 0.966 | — |
| seller_tax_code | 30 | 30 | 0.833 | 0.893 | 0.833 | 0.862 | — |
| buyer_tax_code | 30 | 30 | 0.867 | 0.963 | 0.867 | 0.912 | — |
| seller_name | 30 | 30 | 0.633 | 0.679 | 0.633 | 0.655 | 0.833 |
| seller_address | 30 | 30 | 0.700 | 0.750 | 0.700 | 0.724 | 0.852 |
| buyer_name | 30 | 30 | 0.867 | 0.929 | 0.867 | 0.897 | 0.903 |
| buyer_address | 30 | 30 | 0.767 | 0.852 | 0.767 | 0.807 | 0.857 |
| payment_method | 30 | 29 | 0.933 | 1.000 | 0.931 | 0.964 | 0.931 |
| total_before_tax | 30 | 30 | 0.767 | 0.821 | 0.767 | 0.793 | — |
| total_tax | 30 | 30 | 0.867 | 0.929 | 0.867 | 0.897 | — |
| total_discount | 30 | 0 | 1.000 | — | — | — | — |
| total_payment | 30 | 30 | 0.833 | 0.893 | 0.833 | 0.862 | — |
