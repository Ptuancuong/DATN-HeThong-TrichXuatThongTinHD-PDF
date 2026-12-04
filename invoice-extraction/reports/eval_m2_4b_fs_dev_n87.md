# Kết quả đánh giá: m2_4b_fs_dev_n87

Sinh bởi `src/eval/metrics.py`. Phương pháp `m2_4b_fs`, 87 HĐ có nhãn. Loại 2 HĐ few-shot khỏi phần chấm. **85 nhãn nháp chưa duyệt — chỉ để phát triển, không đưa vào báo cáo.**

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 87 |
| HĐ đúng toàn bộ trường quan trọng | 0.897 |
| Độ chính xác trường quan trọng | 0.980 |
| Độ chính xác mọi trường header | 0.974 |
| Dòng hàng: row-F1 | 0.536 |
| Dòng hàng: cell-F1 | 0.902 |
| Tổng hợp thuế: row-F1 | 0.909 |
| Tỉ lệ qua ràng buộc kế toán | 0.816 |
| Tỉ lệ giá trị không có trong text | 0.007 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 87 | 87 | 0.966 | 0.966 | 0.966 | 0.966 | — |
| series | 87 | 87 | 0.977 | 0.977 | 0.977 | 0.977 | — |
| number | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 87 | 74 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| currency | 87 | 87 | 0.989 | 0.989 | 0.989 | 0.989 | — |
| issue_date | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| buyer_tax_code | 87 | 87 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 87 | 87 | 0.920 | 0.920 | 0.920 | 0.920 | 0.945 |
| seller_address | 87 | 87 | 0.920 | 0.920 | 0.920 | 0.920 | 0.960 |
| buyer_name | 87 | 87 | 0.977 | 0.977 | 0.977 | 0.977 | 0.998 |
| buyer_address | 87 | 87 | 0.954 | 0.954 | 0.954 | 0.954 | 0.987 |
| payment_method | 87 | 85 | 0.977 | 0.976 | 0.976 | 0.976 | 0.993 |
| total_before_tax | 87 | 87 | 0.931 | 0.931 | 0.931 | 0.931 | — |
| total_tax | 87 | 87 | 0.966 | 0.966 | 0.966 | 0.966 | — |
| total_discount | 87 | 0 | 0.989 | 0.000 | — | 0.000 | — |
| total_payment | 87 | 87 | 0.989 | 1.000 | 0.989 | 0.994 | — |
