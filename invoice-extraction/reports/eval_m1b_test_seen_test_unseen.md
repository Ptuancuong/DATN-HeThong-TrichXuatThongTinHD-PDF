# Kết quả đánh giá: m1b_test_seen_test_unseen

Sinh bởi `src/eval/metrics.py`. Phương pháp `m1b`, 121 HĐ có nhãn.

## Tổng quan theo tập

| độ đo | test_seen | test_unseen |
|---|---|---|
| Số HĐ | 50 | 71 |
| HĐ đúng toàn bộ trường quan trọng | 0.840 | 0.789 |
| Độ chính xác trường quan trọng | 0.971 | 0.940 |
| Độ chính xác mọi trường header | 0.961 | 0.951 |
| Dòng hàng: row-F1 | 0.000 | 0.000 |
| Dòng hàng: cell-F1 | 0.000 | 0.000 |
| Tổng hợp thuế: row-F1 | 0.304 | 0.574 |
| Tỉ lệ qua ràng buộc kế toán | 0.980 | 0.972 |
| Tỉ lệ giá trị không có trong text | 0.000 | 0.002 |

## Theo trường: test_seen

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| series | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 50 | 37 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| currency | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 50 | 50 | 0.900 | 0.900 | 0.900 | 0.900 | — |
| buyer_tax_code | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 50 | 50 | 0.820 | 0.872 | 0.820 | 0.845 | 0.888 |
| seller_address | 50 | 50 | 0.860 | 0.935 | 0.860 | 0.896 | 0.893 |
| buyer_name | 50 | 50 | 0.980 | 0.980 | 0.980 | 0.980 | 0.995 |
| buyer_address | 50 | 50 | 0.940 | 0.940 | 0.940 | 0.940 | 0.990 |
| payment_method | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| total_before_tax | 50 | 50 | 0.940 | 0.979 | 0.940 | 0.959 | — |
| total_tax | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| total_discount | 50 | 3 | 0.940 | 0.000 | 0.000 | 0.000 | — |
| total_payment | 50 | 50 | 0.960 | 1.000 | 0.960 | 0.980 | — |

## Theo trường: test_unseen

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| series | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 71 | 71 | 0.944 | 1.000 | 0.944 | 0.971 | — |
| tax_authority_code | 71 | 60 | 0.958 | 1.000 | 0.950 | 0.974 | — |
| currency | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 71 | 71 | 0.944 | 0.944 | 0.944 | 0.944 | — |
| buyer_tax_code | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 71 | 71 | 0.958 | 1.000 | 0.958 | 0.978 | 0.958 |
| seller_address | 71 | 71 | 0.831 | 0.908 | 0.831 | 0.868 | 0.856 |
| buyer_name | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | 0.999 |
| buyer_address | 71 | 71 | 0.930 | 0.930 | 0.930 | 0.930 | 0.986 |
| payment_method | 71 | 70 | 0.958 | 0.985 | 0.957 | 0.971 | 0.957 |
| total_before_tax | 71 | 70 | 0.859 | 0.938 | 0.857 | 0.896 | — |
| total_tax | 71 | 70 | 0.958 | 0.957 | 0.957 | 0.957 | — |
| total_discount | 71 | 4 | 0.972 | 1.000 | 0.500 | 0.667 | — |
| total_payment | 71 | 71 | 0.873 | 0.969 | 0.873 | 0.919 | — |
