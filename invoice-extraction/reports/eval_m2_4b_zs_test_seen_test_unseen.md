# Kết quả đánh giá: m2_4b_zs_test_seen_test_unseen

Sinh bởi `src/eval/metrics.py`. Phương pháp `m2_4b_zs`, 121 HĐ có nhãn.

## Tổng quan theo tập

| độ đo | test_seen | test_unseen |
|---|---|---|
| Số HĐ | 50 | 71 |
| HĐ đúng toàn bộ trường quan trọng | 0.740 | 0.873 |
| Độ chính xác trường quan trọng | 0.954 | 0.972 |
| Độ chính xác mọi trường header | 0.949 | 0.964 |
| Dòng hàng: row-F1 | 0.364 | 0.256 |
| Dòng hàng: cell-F1 | 0.855 | 0.787 |
| Tổng hợp thuế: row-F1 | 0.948 | 0.821 |
| Tỉ lệ qua ràng buộc kế toán | 0.500 | 0.817 |
| Tỉ lệ giá trị không có trong text | 0.005 | 0.000 |

## Theo trường: test_seen

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 50 | 50 | 0.900 | 0.900 | 0.900 | 0.900 | — |
| series | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 50 | 37 | 0.960 | 0.949 | 1.000 | 0.974 | — |
| currency | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 50 | 50 | 0.980 | 0.980 | 0.980 | 0.980 | — |
| buyer_tax_code | 50 | 50 | 0.940 | 0.979 | 0.940 | 0.959 | — |
| seller_name | 50 | 50 | 0.880 | 0.880 | 0.880 | 0.880 | 0.939 |
| seller_address | 50 | 50 | 0.920 | 0.920 | 0.920 | 0.920 | 0.932 |
| buyer_name | 50 | 50 | 0.940 | 1.000 | 0.940 | 0.969 | 0.940 |
| buyer_address | 50 | 50 | 0.960 | 0.960 | 0.960 | 0.960 | 0.997 |
| payment_method | 50 | 50 | 0.960 | 0.960 | 0.960 | 0.960 | 0.989 |
| total_before_tax | 50 | 50 | 0.760 | 0.760 | 0.760 | 0.760 | — |
| total_tax | 50 | 50 | 0.980 | 0.980 | 0.980 | 0.980 | — |
| total_discount | 50 | 3 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| total_payment | 50 | 50 | 0.960 | 0.960 | 0.960 | 0.960 | — |

## Theo trường: test_unseen

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 71 | 71 | 0.930 | 0.930 | 0.930 | 0.930 | — |
| series | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | — |
| number | 71 | 71 | 0.972 | 0.972 | 0.972 | 0.972 | — |
| tax_authority_code | 71 | 60 | 0.986 | 0.984 | 1.000 | 0.992 | — |
| currency | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | — |
| issue_date | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 71 | 71 | 0.958 | 0.958 | 0.958 | 0.958 | — |
| buyer_tax_code | 71 | 71 | 0.972 | 0.972 | 0.972 | 0.972 | — |
| seller_name | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| seller_address | 71 | 71 | 0.887 | 0.887 | 0.887 | 0.887 | 0.921 |
| buyer_name | 71 | 71 | 0.972 | 1.000 | 0.972 | 0.986 | 0.972 |
| buyer_address | 71 | 71 | 0.915 | 0.915 | 0.915 | 0.915 | 0.940 |
| payment_method | 71 | 70 | 0.972 | 0.971 | 0.971 | 0.971 | 0.992 |
| total_before_tax | 71 | 70 | 0.944 | 0.944 | 0.957 | 0.950 | — |
| total_tax | 71 | 70 | 0.944 | 0.944 | 0.957 | 0.950 | — |
| total_discount | 71 | 4 | 0.972 | 0.750 | 0.750 | 0.750 | — |
| total_payment | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
