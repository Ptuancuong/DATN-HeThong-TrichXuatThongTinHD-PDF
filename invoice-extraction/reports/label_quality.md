# Chất lượng nhãn

Sinh bởi `python -m src.eval.label_quality`. Nháp do Claude (claude-opus-5-5) gán từ text layer PyMuPDF (+ ảnh trang khi bảng khó đọc); người dùng duyệt trong `app/label_tool.py`. Quy ước so sánh như `src/eval/metrics.py`.

## 1. Gán mù trên HĐ có nhãn XML (12 HĐ)

Bỏ 1bb09e65b7c9 (Claude đã xem XML trước khi gán).

| độ đo | gán mù vs XML |
|---|---|
| Số HĐ | 12 |
| HĐ đúng toàn bộ trường quan trọng | 1.000 |
| Độ chính xác trường quan trọng | 1.000 |
| Độ chính xác mọi trường header | 1.000 |
| Dòng hàng: row-F1 | 1.000 |
| Dòng hàng: cell-F1 | 1.000 |
| Tổng hợp thuế: row-F1 | 1.000 |
| Tỉ lệ qua ràng buộc kế toán | 1.000 |
| Tỉ lệ giá trị không có trong text | — |

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| series | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 12 | 11 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| currency | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| buyer_tax_code | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| seller_address | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| buyer_name | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| buyer_address | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| payment_method | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| total_before_tax | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| total_tax | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| total_discount | 12 | 0 | 1.000 | — | — | — | — |
| total_payment | 12 | 12 | 1.000 | 1.000 | 1.000 | 1.000 | — |

## 2. Nháp so với nhãn đã duyệt

Đã duyệt **197** HĐ; giữ nguyên nháp (không sửa trường nào): **197** (100.0%).
Thời gian duyệt mỗi HĐ: trung vị 11 s, trung bình 25 s, tổng 1.4 giờ.

### Độ chính xác của nháp (nhãn đã duyệt làm chuẩn)

| độ đo | tất cả | test_unseen | test_seen | dev |
|---|---|---|---|---|
| Số HĐ | 197 | 71 | 40 | 86 |
| HĐ đúng toàn bộ trường quan trọng | 1.000 | 1.000 | 1.000 | 1.000 |
| Độ chính xác trường quan trọng | 1.000 | 1.000 | 1.000 | 1.000 |
| Độ chính xác mọi trường header | 1.000 | 1.000 | 1.000 | 1.000 |
| Dòng hàng: row-F1 | 1.000 | 1.000 | 1.000 | 1.000 |
| Dòng hàng: cell-F1 | 1.000 | 1.000 | 1.000 | 1.000 |
| Tổng hợp thuế: row-F1 | 1.000 | 1.000 | 1.000 | 1.000 |
| Tỉ lệ qua ràng buộc kế toán | 0.985 | 0.986 | 1.000 | 0.977 |
| Tỉ lệ giá trị không có trong text | — | — | — | — |

| field | n | n_gt | acc | precision | recall | f1 | anls |
|---|---|---|---|---|---|---|---|
| template_code | 197 | 197 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| series | 197 | 197 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| number | 197 | 197 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| tax_authority_code | 197 | 161 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| currency | 197 | 197 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| issue_date | 197 | 197 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_tax_code | 197 | 197 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| buyer_tax_code | 197 | 197 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| seller_name | 197 | 197 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| seller_address | 197 | 197 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| buyer_name | 197 | 197 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| buyer_address | 197 | 197 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| payment_method | 197 | 194 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| total_before_tax | 197 | 196 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| total_tax | 197 | 196 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| total_discount | 197 | 7 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| total_payment | 197 | 197 | 1.000 | 1.000 | 1.000 | 1.000 | — |

### Trường người duyệt đã sửa (`changed_from_prelabel`)

Không có.

## 3. Giá trị nháp không tìm thấy trong text layer

10 giá trị — phần lớn là trường suy ra (tiền trước thuế/thuế không in, vé máy bay, khách sạn mẫu TT32). Khi duyệt nên đối chiếu kỹ các giá trị này với ảnh.

| doc_id | field | giá trị nháp |
|---|---|---|
| 1b048ff40264 | total_before_tax | 1394784.0 |
| 4904528a127a | total_before_tax | 6279703.0 |
| 784bc05fc9b2 | total_before_tax | 12810004.0 |
| b4658ef110f1 | total_before_tax | 715169.0 |
| b4658ef110f1 | total_tax | 71287.0 |
| bbb80794dd06 | total_before_tax | 14294074.0 |
| bbb80794dd06 | total_tax | 1057126.0 |
| e52741c84915 | total_before_tax | 14456000.0 |
| f717173c1bb2 | total_before_tax | 5930444.4 |
| f717173c1bb2 | total_tax | 201555.6 |

## 4. Thống kê bộ nhãn chuẩn (XML + đã duyệt)

Số thuế suất đếm trên bảng tổng hợp thuế sau khi bỏ dòng toàn 0 (như khi chấm).

| tập | số HĐ | nhãn XML | nhãn duyệt | dòng hàng | dòng/HĐ trung vị | dòng/HĐ max | dòng hàng hóa/dịch vụ | dòng khuyến mại | dòng chiết khấu | dòng ghi chú | HĐ 1 thuế suất | HĐ ≥ 2 thuế suất |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tất cả | 210 | 13 | 197 | 1153 | 4 | 32 | 1105 | 14 | 6 | 28 | 178 | 31 |
| dev | 89 | 3 | 86 | 419 | 3 | 18 | 411 | 4 | 0 | 4 | 77 | 12 |
| test_seen | 50 | 10 | 40 | 442 | 6 | 32 | 428 | 0 | 3 | 11 | 36 | 14 |
| test_unseen | 71 | 0 | 71 | 292 | 3 | 17 | 266 | 10 | 3 | 13 | 65 | 5 |
