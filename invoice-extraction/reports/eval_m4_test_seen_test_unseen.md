# Kết quả đánh giá: m4_test_seen_test_unseen

Sinh bởi `src/eval/metrics.py`. Phương pháp `m4`, 121 HĐ có nhãn. Loại 2 HĐ few-shot khỏi phần chấm.

## Tổng quan theo tập

| độ đo | test_seen | test_unseen |
|---|---|---|
| Số HĐ | 50 | 71 |
| HĐ đúng toàn bộ trường quan trọng | 0.900 | 0.873 |
| Độ chính xác trường quan trọng | 0.986 | 0.968 |
| Độ chính xác mọi trường header | 0.969 | 0.966 |
| Dòng hàng: row-F1 | 0.381 | 0.426 |
| Dòng hàng: cell-F1 | 0.872 | 0.829 |
| Tổng hợp thuế: row-F1 | 0.931 | 0.868 |
| Tỉ lệ qua ràng buộc kế toán | 0.760 | 0.831 |
| Tỉ lệ giá trị không có trong text | 0.000 | 0.004 |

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
| seller_name | 50 | 50 | 0.840 | 0.857 | 0.840 | 0.848 | 0.922 |
| seller_address | 50 | 50 | 0.880 | 0.917 | 0.880 | 0.898 | 0.913 |
| buyer_name | 50 | 50 | 0.980 | 0.980 | 0.980 | 0.980 | 0.995 |
| buyer_address | 50 | 50 | 0.940 | 0.940 | 0.940 | 0.940 | 0.990 |
| payment_method | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| total_before_tax | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| total_tax | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| total_discount | 50 | 3 | 0.940 | 0.000 | 0.000 | 0.000 | — |
| total_payment | 50 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | — |

## Theo trường: test_unseen

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| series | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 71 | 60 | 0.958 | 1.000 | 0.950 | 0.974 | — |
| currency | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 71 | 71 | 0.944 | 0.944 | 0.944 | 0.944 | — |
| buyer_tax_code | 71 | 71 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 71 | 71 | 0.986 | 1.000 | 0.986 | 0.993 | 0.986 |
| seller_address | 71 | 71 | 0.859 | 0.859 | 0.859 | 0.859 | 0.919 |
| buyer_name | 71 | 71 | 0.986 | 0.986 | 0.986 | 0.986 | 0.999 |
| buyer_address | 71 | 71 | 0.930 | 0.930 | 0.930 | 0.930 | 0.986 |
| payment_method | 71 | 70 | 0.972 | 0.986 | 0.971 | 0.978 | 0.971 |
| total_before_tax | 71 | 70 | 0.930 | 0.930 | 0.943 | 0.936 | — |
| total_tax | 71 | 70 | 0.944 | 0.944 | 0.957 | 0.950 | — |
| total_discount | 71 | 4 | 0.958 | 0.667 | 0.500 | 0.571 | — |
| total_payment | 71 | 71 | 0.958 | 0.958 | 0.958 | 0.958 | — |
