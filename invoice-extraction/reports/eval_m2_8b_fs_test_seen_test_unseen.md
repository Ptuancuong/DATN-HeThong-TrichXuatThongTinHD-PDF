# Kết quả đánh giá: m2_8b_fs_test_seen_test_unseen

Sinh bởi `src/eval/metrics.py`. Phương pháp `m2_8b_fs`, 121 HĐ có nhãn. Loại 2 HĐ few-shot khỏi phần chấm.

## Tổng quan theo tập

| độ đo | test_seen | test_unseen |
|---|---|---|
| Số HĐ | 50 | 71 |
| HĐ đúng toàn bộ trường quan trọng | 0.820 | 0.873 |
| Độ chính xác trường quan trọng | 0.966 | 0.968 |
| Độ chính xác mọi trường header | 0.969 | 0.971 |
| Dòng hàng: row-F1 | 0.504 | 0.484 |
| Dòng hàng: cell-F1 | 0.899 | 0.857 |
| Tổng hợp thuế: row-F1 | 0.862 | 0.872 |
| Tỉ lệ qua ràng buộc kế toán | 0.640 | 0.887 |
| Tỉ lệ giá trị không có trong text | 0.003 | 0.004 |

## Theo trường: test_seen

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 50 | 50 | 0.900 | 0.900 | 0.900 | 0.900 | — |
| series | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 50 | 37 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| currency | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| buyer_tax_code | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 50 | 50 | 0.900 | 0.900 | 0.900 | 0.900 | 0.956 |
| seller_address | 50 | 50 | 0.980 | 0.980 | 0.980 | 0.980 | 0.980 |
| buyer_name | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| buyer_address | 50 | 50 | 0.980 | 0.980 | 0.980 | 0.980 | 0.998 |
| payment_method | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| total_before_tax | 50 | 50 | 0.820 | 0.820 | 0.820 | 0.820 | — |
| total_tax | 50 | 50 | 0.980 | 0.980 | 0.980 | 0.980 | — |
| total_discount | 50 | 3 | 0.960 | 0.500 | 0.667 | 0.571 | — |
| total_payment | 50 | 50 | 0.960 | 0.960 | 0.960 | 0.960 | — |

## Theo trường: test_unseen

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 71 | 71 | 0.915 | 0.915 | 0.915 | 0.915 | — |
| series | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | — |
| tax_authority_code | 71 | 60 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| currency | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | — |
| issue_date | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 71 | 71 | 0.958 | 0.958 | 0.958 | 0.958 | — |
| buyer_tax_code | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 71 | 71 | 0.972 | 0.972 | 0.972 | 0.972 | 0.992 |
| seller_address | 71 | 71 | 0.972 | 0.972 | 0.972 | 0.972 | 0.972 |
| buyer_name | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | 0.986 |
| buyer_address | 71 | 71 | 0.944 | 0.944 | 0.944 | 0.944 | 0.977 |
| payment_method | 71 | 70 | 0.986 | 0.986 | 1.000 | 0.993 | 0.986 |
| total_before_tax | 71 | 70 | 0.944 | 0.944 | 0.957 | 0.950 | — |
| total_tax | 71 | 70 | 0.944 | 0.944 | 0.957 | 0.950 | — |
| total_discount | 71 | 4 | 0.972 | 0.750 | 0.750 | 0.750 | — |
| total_payment | 71 | 71 | 0.944 | 0.944 | 0.944 | 0.944 | — |
