# Kết quả đánh giá: m4_dev

Sinh bởi `src/eval/metrics.py`. Phương pháp `m4`, 87 HĐ có nhãn. Loại 2 HĐ few-shot khỏi phần chấm.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 87 |
| HĐ đúng toàn bộ trường quan trọng | 0.943 |
| Độ chính xác trường quan trọng | 0.989 |
| Độ chính xác mọi trường header | 0.974 |
| Dòng hàng: row-F1 | 0.536 |
| Dòng hàng: cell-F1 | 0.902 |
| Tổng hợp thuế: row-F1 | 0.929 |
| Tỉ lệ qua ràng buộc kế toán | 0.828 |
| Tỉ lệ giá trị không có trong text | 0.001 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| series | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 87 | 74 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| currency | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 87 | 87 | 0.977 | 0.977 | 0.977 | 0.977 | — |
| buyer_tax_code | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 87 | 87 | 0.908 | 0.919 | 0.908 | 0.913 | 0.945 |
| seller_address | 87 | 87 | 0.851 | 0.881 | 0.851 | 0.865 | 0.883 |
| buyer_name | 87 | 87 | 0.966 | 0.988 | 0.966 | 0.977 | 0.973 |
| buyer_address | 87 | 87 | 0.931 | 0.931 | 0.931 | 0.931 | 0.991 |
| payment_method | 87 | 85 | 0.989 | 1.000 | 0.988 | 0.994 | 0.988 |
| total_before_tax | 87 | 87 | 0.954 | 0.954 | 0.954 | 0.954 | — |
| total_tax | 87 | 87 | 0.989 | 0.989 | 0.989 | 0.989 | — |
| total_discount | 87 | 0 | 1.000 | — | — | — | — |
| total_payment | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
