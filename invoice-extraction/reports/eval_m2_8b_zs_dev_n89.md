# Kết quả đánh giá: m2_8b_zs_dev_n89

Sinh bởi `src/eval/metrics.py`. Phương pháp `m2_8b_zs`, 89 HĐ có nhãn.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 89 |
| HĐ đúng toàn bộ trường quan trọng | 0.843 |
| Độ chính xác trường quan trọng | 0.973 |
| Độ chính xác mọi trường header | 0.962 |
| Dòng hàng: row-F1 | 0.510 |
| Dòng hàng: cell-F1 | 0.891 |
| Tổng hợp thuế: row-F1 | 0.941 |
| Tỉ lệ qua ràng buộc kế toán | 0.708 |
| Tỉ lệ giá trị không có trong text | 0.004 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 89 | 89 | 0.888 | 0.888 | 0.888 | 0.888 | — |
| series | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 89 | 76 | 0.978 | 0.974 | 0.987 | 0.980 | — |
| currency | 89 | 89 | 0.989 | 0.989 | 0.989 | 0.989 | — |
| issue_date | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 89 | 89 | 0.910 | 0.910 | 0.910 | 0.910 | — |
| buyer_tax_code | 89 | 89 | 0.910 | 0.910 | 0.910 | 0.910 | — |
| seller_name | 89 | 89 | 0.944 | 0.944 | 0.944 | 0.944 | 0.953 |
| seller_address | 89 | 89 | 0.933 | 0.933 | 0.933 | 0.933 | 0.966 |
| buyer_name | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| buyer_address | 89 | 89 | 0.944 | 0.944 | 0.944 | 0.944 | 0.971 |
| payment_method | 89 | 87 | 0.955 | 0.976 | 0.954 | 0.965 | 0.969 |
| total_before_tax | 89 | 89 | 0.921 | 0.921 | 0.921 | 0.921 | — |
| total_tax | 89 | 89 | 0.989 | 0.989 | 0.989 | 0.989 | — |
| total_discount | 89 | 0 | 1.000 | — | — | — | — |
| total_payment | 89 | 89 | 0.989 | 0.989 | 0.989 | 0.989 | — |
