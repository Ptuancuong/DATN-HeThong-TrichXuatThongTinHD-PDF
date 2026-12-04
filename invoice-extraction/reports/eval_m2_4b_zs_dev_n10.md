# Kết quả đánh giá: m2_4b_zs_dev_n10

Sinh bởi `src/eval/metrics.py`. Phương pháp `m2_4b_zs`, 10 HĐ có nhãn. **10 nhãn nháp chưa duyệt — chỉ để phát triển, không đưa vào báo cáo.**

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 10 |
| HĐ đúng toàn bộ trường quan trọng | 0.700 |
| Độ chính xác trường quan trọng | 0.957 |
| Độ chính xác mọi trường header | 0.971 |
| Dòng hàng: row-F1 | 0.323 |
| Dòng hàng: cell-F1 | 0.848 |
| Tổng hợp thuế: row-F1 | 1.000 |
| Tỉ lệ qua ràng buộc kế toán | 0.800 |
| Tỉ lệ giá trị không có trong text | 0.006 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 10 | 10 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| series | 10 | 10 | 0.700 | 0.700 | 0.700 | 0.700 | — |
| number | 10 | 10 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 10 | 10 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| currency | 10 | 10 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 10 | 10 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 10 | 10 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| buyer_tax_code | 10 | 10 | 0.900 | 0.900 | 0.900 | 0.900 | — |
| seller_name | 10 | 10 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| seller_address | 10 | 10 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| buyer_name | 10 | 10 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| buyer_address | 10 | 10 | 0.900 | 0.900 | 0.900 | 0.900 | 0.982 |
| payment_method | 10 | 9 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| total_before_tax | 10 | 10 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| total_tax | 10 | 10 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| total_discount | 10 | 0 | 1.000 | — | — | — | — |
| total_payment | 10 | 10 | 1.000 | 1.000 | 1.000 | 1.000 | — |
