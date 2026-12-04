# Kết quả đánh giá: m2_8b_fs_dev_n87

Sinh bởi `src/eval/metrics.py`. Phương pháp `m2_8b_fs`, 87 HĐ có nhãn. Loại 2 HĐ few-shot khỏi phần chấm.

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 87 |
| HĐ đúng toàn bộ trường quan trọng | 0.908 |
| Độ chính xác trường quan trọng | 0.979 |
| Độ chính xác mọi trường header | 0.978 |
| Dòng hàng: row-F1 | 0.642 |
| Dòng hàng: cell-F1 | 0.926 |
| Tổng hợp thuế: row-F1 | 0.928 |
| Tỉ lệ qua ràng buộc kế toán | 0.862 |
| Tỉ lệ giá trị không có trong text | 0.001 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 87 | 87 | 0.966 | 0.966 | 0.966 | 0.966 | — |
| series | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 87 | 74 | 0.977 | 0.974 | 1.000 | 0.987 | — |
| currency | 87 | 87 | 0.989 | 0.989 | 0.989 | 0.989 | — |
| issue_date | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 87 | 87 | 0.989 | 0.989 | 0.989 | 0.989 | — |
| buyer_tax_code | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 87 | 87 | 0.954 | 0.954 | 0.954 | 0.954 | 0.962 |
| seller_address | 87 | 87 | 0.943 | 0.943 | 0.943 | 0.943 | 0.959 |
| buyer_name | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| buyer_address | 87 | 87 | 0.966 | 0.966 | 0.966 | 0.966 | 0.996 |
| payment_method | 87 | 85 | 0.977 | 0.977 | 1.000 | 0.988 | 0.977 |
| total_before_tax | 87 | 87 | 0.920 | 0.920 | 0.920 | 0.920 | — |
| total_tax | 87 | 87 | 0.954 | 0.954 | 0.954 | 0.954 | — |
| total_discount | 87 | 0 | 1.000 | — | — | — | — |
| total_payment | 87 | 87 | 0.989 | 0.989 | 0.989 | 0.989 | — |
