# Nhãn nháp Claude: HĐ cần duyệt kỹ

Sinh bởi `python -m src.labeling.claude_import --review`. Tổng nhãn nháp: 197; cần duyệt kỹ: 3.
Các HĐ còn lại vẫn cần người duyệt lướt trong app trước khi lưu sang `labels/manual/`.

| doc_id | Vi phạm ràng buộc | Ghi chú của Claude |
|---|---|---|
| 14171990952a | line_product: Dòng 1: 3 × 12,000.00 = 36,000 ≠ 32,400<br>line_product: Dòng 2: 1 × 18,000.00 = 18,000 ≠ 16,200<br>line_product: Dòng 3: 3 × 6,000.00 = 18,000 ≠ 16,200<br>line_product: Dòng 4: 1 × 26,000.00 = 26,000 ≠ 23,400<br>line_product: Dòng 5: 1 × 45,000.00 = 45,000 ≠ 40,500<br>line_product: Dòng 6: 1 × 18,000.00 = 18,000 ≠ 16,200<br>line_product: Dòng 7: 1 × 18,000.00 = 18,000 ≠ 16,200<br>line_product: Dòng 8: 1 × 15,000.00 = 15,000 ≠ 13,500 | Thành tiền mỗi dòng in = SL × đơn giá × 0,9 (giảm 10% không ghi rõ) → vi phạm SL × đơn giá; giữ đúng số in trên HĐ. Tên hàng in không dấu. |
| e52741c84915 | tax_rate_product: Thuế 8% × 13,376,000 = 1,070,080 ≠ 1,072,000 | Vé máy bay Bamboo Airways: mỗi vé một dòng (giá vé; phí nhà nước 0); tổng thu hộ cơ quan nhà nước thành 1 dòng KKKNT. Thuế GTGT mỗi vé in làm tròn (222.000 thay vì 221.760) nên lệch thuế suất × tiền — đúng như HĐ gốc. Theo quy ước chốt 25/11: cách biểu diễn thu hộ. |
| f717173c1bb2 | tax_rate_product: Thuế 8% × 2,510,444 = 200,836 ≠ 201,556 | Mẫu cũ TT32. Vé máy bay: ghép hành trình vào tên dòng. Phí dịch vụ bán vé cộng thành 1 dòng; tổng thu hộ nhà chức trách thành 1 dòng thuế suất KKKNT; dòng chiết khấu → kind 3. Theo quy ước chốt 25/11: cách biểu diễn thu hộ / phí dịch vụ. Tiền thuế mỗi vé in 31.000 (làm tròn, 8% × 386.000 = 30.880) nên lệch thuế suất × tiền — đúng như HĐ gốc. |
