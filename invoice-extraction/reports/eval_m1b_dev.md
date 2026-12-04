# Kết quả đánh giá: m1b_dev

Sinh bởi `src/eval/metrics.py`. Phương pháp `m1b`, 89 HĐ có nhãn.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 89 |
| HĐ đúng toàn bộ trường quan trọng | 0.899 |
| Độ chính xác trường quan trọng | 0.970 |
| Độ chính xác mọi trường header | 0.962 |
| Dòng hàng: row-F1 | 0.000 |
| Dòng hàng: cell-F1 | 0.000 |
| Tổng hợp thuế: row-F1 | 0.587 |
| Tỉ lệ qua ràng buộc kế toán | 1.000 |
| Tỉ lệ giá trị không có trong text | 0.000 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 89 | 89 | 0.989 | 1.000 | 0.989 | 0.994 | — |
| series | 89 | 89 | 0.989 | 1.000 | 0.989 | 0.994 | — |
| number | 89 | 89 | 0.989 | 1.000 | 0.989 | 0.994 | — |
| tax_authority_code | 89 | 76 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| currency | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 89 | 89 | 0.978 | 0.978 | 0.978 | 0.978 | — |
| buyer_tax_code | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 89 | 89 | 0.854 | 0.927 | 0.854 | 0.889 | 0.890 |
| seller_address | 89 | 89 | 0.843 | 0.904 | 0.843 | 0.872 | 0.859 |
| buyer_name | 89 | 89 | 0.955 | 0.988 | 0.955 | 0.971 | 0.963 |
| buyer_address | 89 | 89 | 0.933 | 0.933 | 0.933 | 0.933 | 0.991 |
| payment_method | 89 | 87 | 0.989 | 1.000 | 0.989 | 0.994 | 0.989 |
| total_before_tax | 89 | 89 | 0.921 | 1.000 | 0.921 | 0.959 | — |
| total_tax | 89 | 89 | 0.978 | 1.000 | 0.978 | 0.989 | — |
| total_discount | 89 | 0 | 1.000 | — | — | — | — |
| total_payment | 89 | 89 | 0.933 | 1.000 | 0.933 | 0.965 | — |
