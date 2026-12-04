# Kết quả đánh giá: m2_8b_zs_test_seen_test_unseen

Sinh bởi `src/eval/metrics.py`. Phương pháp `m2_8b_zs`, 121 HĐ có nhãn.

## Tổng quan theo tập

| độ đo | test_seen | test_unseen |
|---|---|---|
| Số HĐ | 50 | 71 |
| HĐ đúng toàn bộ trường quan trọng | 0.800 | 0.817 |
| Độ chính xác trường quan trọng | 0.966 | 0.960 |
| Độ chính xác mọi trường header | 0.958 | 0.938 |
| Dòng hàng: row-F1 | 0.405 | 0.337 |
| Dòng hàng: cell-F1 | 0.873 | 0.839 |
| Tổng hợp thuế: row-F1 | 0.954 | 0.878 |
| Tỉ lệ qua ràng buộc kế toán | 0.560 | 0.746 |
| Tỉ lệ giá trị không có trong text | 0.003 | 0.007 |

## Theo trường: test_seen

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 50 | 50 | 0.820 | 0.820 | 0.820 | 0.820 | — |
| series | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 50 | 37 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| currency | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 50 | 50 | 0.980 | 0.980 | 0.980 | 0.980 | — |
| buyer_tax_code | 50 | 50 | 0.940 | 0.959 | 0.940 | 0.949 | — |
| seller_name | 50 | 50 | 0.940 | 0.940 | 0.940 | 0.940 | 0.970 |
| seller_address | 50 | 50 | 0.960 | 0.960 | 0.960 | 0.960 | 0.977 |
| buyer_name | 50 | 50 | 0.960 | 0.980 | 0.960 | 0.970 | 0.960 |
| buyer_address | 50 | 50 | 0.960 | 0.980 | 0.960 | 0.970 | 0.960 |
| payment_method | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| total_before_tax | 50 | 50 | 0.820 | 0.820 | 0.820 | 0.820 | — |
| total_tax | 50 | 50 | 0.960 | 0.960 | 0.960 | 0.960 | — |
| total_discount | 50 | 3 | 0.940 | 0.500 | 0.667 | 0.571 | — |
| total_payment | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |

## Theo trường: test_unseen

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 71 | 71 | 0.859 | 0.859 | 0.859 | 0.859 | — |
| series | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 71 | 71 | 0.972 | 0.972 | 0.972 | 0.972 | — |
| tax_authority_code | 71 | 60 | 0.944 | 0.937 | 0.983 | 0.959 | — |
| currency | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | — |
| issue_date | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | — |
| seller_tax_code | 71 | 71 | 0.887 | 0.900 | 0.887 | 0.894 | — |
| buyer_tax_code | 71 | 71 | 0.817 | 0.879 | 0.817 | 0.847 | — |
| seller_name | 71 | 71 | 0.915 | 0.915 | 0.915 | 0.915 | 0.963 |
| seller_address | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | 0.994 |
| buyer_name | 71 | 71 | 0.930 | 0.971 | 0.930 | 0.950 | 0.930 |
| buyer_address | 71 | 71 | 0.831 | 0.881 | 0.831 | 0.855 | 0.876 |
| payment_method | 71 | 70 | 0.972 | 0.971 | 0.971 | 0.971 | 0.992 |
| total_before_tax | 71 | 70 | 0.944 | 0.944 | 0.957 | 0.950 | — |
| total_tax | 71 | 70 | 0.944 | 0.944 | 0.957 | 0.950 | — |
| total_discount | 71 | 4 | 0.986 | 0.800 | 1.000 | 0.889 | — |
| total_payment | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | — |
