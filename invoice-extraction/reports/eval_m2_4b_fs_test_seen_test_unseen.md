# Kết quả đánh giá: m2_4b_fs_test_seen_test_unseen

Sinh bởi `src/eval/metrics.py`. Phương pháp `m2_4b_fs`, 121 HĐ có nhãn. Loại 2 HĐ few-shot khỏi phần chấm.

## Tổng quan theo tập

| độ đo | test_seen | test_unseen |
|---|---|---|
| Số HĐ | 50 | 71 |
| HĐ đúng toàn bộ trường quan trọng | 0.800 | 0.887 |
| Độ chính xác trường quan trọng | 0.971 | 0.976 |
| Độ chính xác mọi trường header | 0.966 | 0.978 |
| Dòng hàng: row-F1 | 0.381 | 0.426 |
| Dòng hàng: cell-F1 | 0.872 | 0.829 |
| Tổng hợp thuế: row-F1 | 0.916 | 0.850 |
| Tỉ lệ qua ràng buộc kế toán | 0.700 | 0.831 |
| Tỉ lệ giá trị không có trong text | 0.005 | 0.005 |

## Theo trường: test_seen

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 50 | 50 | 0.900 | 0.900 | 0.900 | 0.900 | — |
| series | 50 | 50 | 0.980 | 0.980 | 0.980 | 0.980 | — |
| number | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 50 | 37 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| currency | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| buyer_tax_code | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 50 | 50 | 0.840 | 0.840 | 0.840 | 0.840 | 0.944 |
| seller_address | 50 | 50 | 0.920 | 0.920 | 0.920 | 0.920 | 0.939 |
| buyer_name | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| buyer_address | 50 | 50 | 0.960 | 0.960 | 0.960 | 0.960 | 0.996 |
| payment_method | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| total_before_tax | 50 | 50 | 0.820 | 0.820 | 0.820 | 0.820 | — |
| total_tax | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| total_discount | 50 | 3 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| total_payment | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |

## Theo trường: test_unseen

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 71 | 71 | 0.930 | 0.930 | 0.930 | 0.930 | — |
| series | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | — |
| number | 71 | 71 | 0.972 | 0.972 | 0.972 | 0.972 | — |
| tax_authority_code | 71 | 60 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| currency | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | — |
| issue_date | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 71 | 71 | 0.986 | 1.000 | 0.986 | 0.993 | — |
| buyer_tax_code | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| seller_address | 71 | 71 | 0.901 | 0.901 | 0.901 | 0.901 | 0.950 |
| buyer_name | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| buyer_address | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | 0.998 |
| payment_method | 71 | 70 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| total_before_tax | 71 | 70 | 0.944 | 0.944 | 0.957 | 0.950 | — |
| total_tax | 71 | 70 | 0.958 | 0.958 | 0.971 | 0.965 | — |
| total_discount | 71 | 4 | 0.986 | 0.800 | 1.000 | 0.889 | — |
| total_payment | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | — |
