# Kết quả đánh giá: m2_4b_zs_dev_n89

Sinh bởi `src/eval/metrics.py`. Phương pháp `m2_4b_zs`, 89 HĐ có nhãn. **86 nhãn nháp chưa duyệt — chỉ để phát triển, không đưa vào báo cáo.**

## Tổng quan theo tập

| độ đo | dev |
|---|---|
| Số HĐ | 89 |
| HĐ đúng toàn bộ trường quan trọng | 0.742 |
| Độ chính xác trường quan trọng | 0.950 |
| Độ chính xác mọi trường header | 0.955 |
| Dòng hàng: row-F1 | 0.310 |
| Dòng hàng: cell-F1 | 0.818 |
| Tổng hợp thuế: row-F1 | 0.832 |
| Tỉ lệ qua ràng buộc kế toán | 0.674 |
| Tỉ lệ giá trị không có trong text | 0.005 |

## Theo trường: dev

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 89 | 89 | 0.966 | 0.966 | 0.966 | 0.966 | — |
| series | 89 | 89 | 0.921 | 0.921 | 0.921 | 0.921 | — |
| number | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 89 | 76 | 0.989 | 0.987 | 1.000 | 0.993 | — |
| currency | 89 | 89 | 0.989 | 0.989 | 0.989 | 0.989 | — |
| issue_date | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 89 | 89 | 0.921 | 0.932 | 0.921 | 0.927 | — |
| buyer_tax_code | 89 | 89 | 0.944 | 0.977 | 0.944 | 0.960 | — |
| seller_name | 89 | 89 | 0.910 | 0.910 | 0.910 | 0.910 | 0.936 |
| seller_address | 89 | 89 | 0.899 | 0.899 | 0.899 | 0.899 | 0.952 |
| buyer_name | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| buyer_address | 89 | 89 | 0.944 | 0.944 | 0.944 | 0.944 | 0.979 |
| payment_method | 89 | 87 | 0.955 | 0.965 | 0.954 | 0.960 | 0.970 |
| total_before_tax | 89 | 89 | 0.865 | 0.865 | 0.865 | 0.865 | — |
| total_tax | 89 | 89 | 0.944 | 0.944 | 0.944 | 0.944 | — |
| total_discount | 89 | 0 | 0.989 | 0.000 | — | 0.000 | — |
| total_payment | 89 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | — |
