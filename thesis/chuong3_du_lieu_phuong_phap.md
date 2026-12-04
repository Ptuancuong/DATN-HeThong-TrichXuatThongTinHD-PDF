<!--
Bản nháp Chương 3. Mọi số liệu lấy từ invoice-extraction/reports/ (eda.md, preprocessing.md, splits.md, label_quality.md)
và từ code (đường dẫn ghi trong ngoặc để đối chiếu). Không có kết quả thực nghiệm trên tập test trong chương này (Chương 4).
Từ 03/12/2026 đề tài gồm 4 phương pháp M1a, M1b, M2, M4 (bỏ phương pháp đọc ảnh trang theo góp ý GV).
-->

# CHƯƠNG 3. DỮ LIỆU VÀ PHƯƠNG PHÁP

Chương này mô tả toàn bộ quy trình từ dữ liệu thô đến kết quả có thể so sánh: tiền xử lý (mục 3.2), lược đồ đầu ra chung (mục
3.3), gán nhãn (mục 3.4), chia tập (mục 3.5), ràng buộc kế toán (mục 3.6), các phương pháp trích xuất (mục 3.7), độ đo và quy ước
chấm điểm (mục 3.8), cùng thiết lập để kết quả tái lập được (mục 3.9).

## 3.1. Tổng quan quy trình

Quy trình gồm năm bước nối tiếp (hình 3.1, `reports/figures/`):

1. **Thu nhận và tiền xử lý**: giải nén, loại trùng, phân loại tài liệu, ghép PDF với XML, trích lớp văn bản.
2. **Gán nhãn**: nhãn sinh tự động từ XML cho hóa đơn có XML; các hóa đơn còn lại được gán nháp rồi duyệt bằng tay.
3. **Chia tập theo người bán**: tập phát triển (dev), tập kiểm thử người bán đã gặp (test_seen), tập kiểm thử người bán chưa gặp
   (test_unseen).
4. **Trích xuất**: mỗi phương pháp nhận một hóa đơn và trả về một bản ghi `Invoice`.
5. **Chấm điểm**: so sánh dự đoán với nhãn qua cùng một bước chuẩn hóa và cùng bộ độ đo; ghi kèm thời gian và phần cứng.

Mọi phương pháp dùng chung một giao diện (`src/methods/base.py`): một lớp có tên và hàm `extract(doc) → Invoice`, trong đó `doc`
cung cấp mã tài liệu, đường dẫn PDF và lớp văn bản đã trích (các trang ngăn bởi ký tự `\f`). Một bộ chạy chung (`src/methods/run.py`)
gọi phương pháp trên từng hóa đơn, lưu dự đoán dạng JSON, đo thời gian, rồi chấm điểm. Nhờ vậy khác biệt giữa các kết quả chỉ đến
từ phương pháp, không từ cách đọc dữ liệu hay cách chấm.

## 3.2. Dữ liệu và tiền xử lý

### 3.2.1. Nguồn dữ liệu

Dữ liệu là toàn bộ hóa đơn GTGT đầu vào năm 2022–2026 của Công ty TNHH Tin học Nhất Nam (MST 0102775246) do giảng viên hướng dẫn
cung cấp, sắp theo thư mục năm/tháng; một số hóa đơn nằm trong tệp nén kèm tệp XML. Thư mục dữ liệu gốc được giữ **chỉ đọc**; mọi
sản phẩm trung gian được ghi vào thư mục riêng.

### 3.2.2. Làm sạch tài liệu

Bảng 3.1 là phễu lọc tài liệu (`reports/preprocessing.md`).

| Bước | Số tài liệu |
|---|---|
| Toàn bộ tệp PDF (kể cả trong tệp nén) | 468 |
| Bỏ bản trùng byte (cùng MD5) | 444 |
| Bỏ bản trùng nội dung (cùng XML hoặc cùng ký hiệu – số hóa đơn) | 443 |
| Bỏ tài liệu không phải hóa đơn hoặc không đọc được lớp văn bản | **432** |

Mười một tài liệu bị loại gồm 5 thông báo hóa đơn có sai sót, 2 tài liệu quét không có lớp văn bản, 2 tệp bị mã hóa, 1 vận đơn và
1 biên bản (`reports/eda.md`). Mỗi tài liệu được định danh bằng 12 ký tự đầu của mã MD5 tệp PDF (`doc_id`). Với hóa đơn có tệp XML,
PDF và XML được ghép theo ký hiệu và số hóa đơn; 13 cặp ghép được dùng làm nhãn chuẩn.

Lớp văn bản được trích bằng PyMuPDF theo từng trang, kèm tọa độ từng từ (dùng cho phương pháp theo mẫu M1a).

### 3.2.3. Lỗi ký tự và chuẩn hóa

Bảng 3.2 thống kê lỗi trong lớp văn bản thô trên 432 hóa đơn.

| Vấn đề | Số hóa đơn | Tỉ lệ |
|---|---|---|
| MST bị tách từng chữ số ("0 1 0 2 7 7 5 2 4 6") | 123 | 28,5% |
| Unicode tổ hợp (NFD) | 44 | 10,2% |
| Gạch nối mềm (U+00AD) | 26 | 6,0% |
| Ký tự lỗi U+FFFD, phông cũ TCVN3/VNI | 0 | 0% |

Ngoài ra, 374 hóa đơn in ký hiệu mẫu số dính liền ký hiệu hóa đơn ("1C22TAS"), và 330 hóa đơn (76,4%) dùng nhãn song ngữ Việt –
Anh. Không phát hiện lỗi phông cũ, nên không cần bước chuyển mã.

Mô-đun chuẩn hóa dùng chung (`src/normalize.py`) gồm:

- `clean_text`: đưa về Unicode NFC, đổi gạch nối mềm và các loại gạch dài (en/em dash) thành dấu "-", bỏ ký tự vô hình, gộp khoảng trắng.
- `parse_amount`: đọc số tiền theo cả quy ước Việt Nam ("1.024.873,50") lẫn quốc tế ("1,024,873.50").
- `parse_date`: đọc ngày dạng "ngày 23 tháng 04 năm 2024", "23/04/2024", ISO, kể cả khi dính chữ ("23tháng").
- `normalize_tax_code`: bỏ khoảng trắng giữa các chữ số MST, chuẩn hóa hậu tố chi nhánh "-xxx".
- `normalize_tax_rate`: đưa thuế suất về dạng chuẩn "0%", "5%", "8%", "10%", "KCT", "KKKNT" (tỉ lệ khác giữ dạng số, ví dụ "3.5%").

Quy tắc quan trọng: **mọi phép so sánh giữa dự đoán và nhãn đều đi qua mô-đun này**; không phương pháp nào có bộ chuẩn hóa riêng.
Điều này loại bỏ khả năng một phương pháp được lợi chỉ vì định dạng đầu ra.

### 3.2.4. Giá trị thiếu

Giá trị thiếu được **đo, không điền** (không impute): trường không có trên hóa đơn thì nhãn là rỗng, và phương pháp đúng khi cũng
trả về rỗng. Nhiều trường "thiếu" là hợp lệ về nghiệp vụ: 86 hóa đơn (19,9%) không có mã của cơ quan thuế, gồm 53 hóa đơn ký hiệu
loại K (không mã), 32 hóa đơn mẫu cũ TT32 (Thông tư 32/2011) và 1 hóa đơn khác; 37 hóa đơn (8,6%) không in tổng tiền chưa thuế mà chỉ in tiền theo
từng thuế suất, tập trung ở vài nền tảng (hilo 21, viettel 8, aeon 6) (`reports/preprocessing.md`).

## 3.3. Lược đồ đầu ra

Lược đồ `Invoice` (`src/schema.py`, định nghĩa bằng Pydantic) là định dạng đầu ra **duy nhất** của mọi phương pháp và của nhãn.
Lược đồ bám sát XML hóa đơn điện tử [6] để nhãn sinh từ XML không phải chuyển đổi, và được giảng viên hướng dẫn duyệt.

| Nhóm | Trường (thẻ XML tương ứng) |
|---|---|
| Định danh | `template_code` (KHMSHDon), `series` (KHHDon), `number` (SHDon), `issue_date` (NLap), `tax_authority_code` (MCCQT) |
| Người bán | `seller_name`, `seller_tax_code`, `seller_address` |
| Người mua | `buyer_name`, `buyer_tax_code`, `buyer_address` |
| Thanh toán | `payment_method`, `currency`, `total_before_tax`, `total_tax`, `total_discount`, `total_payment` |
| Dòng hàng (`items`) | `line_no`, `kind` (TChat: 1 hàng hóa/dịch vụ, 2 khuyến mại, 3 chiết khấu, 4 ghi chú), `name`, `unit`, `quantity`, `unit_price`, `amount`, `tax_rate` |
| Tổng hợp thuế (`tax_breakdown`) | `tax_rate`, `taxable_amount`, `tax_amount` |

Bảy trường **quan trọng** (`CRITICAL_FIELDS`): `series`, `number`, `issue_date`, `seller_tax_code`, `total_before_tax`, `total_tax`,
`total_payment`. Với LLM, lược đồ được chuyển thành JSON schema để ép cấu trúc đầu ra (mục 3.7.3).

## 3.4. Gán nhãn

### 3.4.1. Nguồn nhãn

Đề tài cần nhãn đầy đủ (kể cả bảng hàng hóa) cho khoảng 200 hóa đơn. Chỉ 13 hóa đơn có XML, và không lấy được XML hàng loạt từ cổng
của cơ quan thuế, nên nhãn được xây dựng theo hai nguồn:

1. **Nhãn XML** (13 hóa đơn): sinh tự động bằng bộ phân tích XML TT78 (`src/ingest/xml_tt78.py`), không sửa tay.
2. **Nhãn nháp do mô hình gán, người duyệt** (197 hóa đơn): Claude (claude-opus-5-5, Anthropic) đọc lớp văn bản — và ảnh trang khi
   bảng khó đọc — rồi điền theo đúng lược đồ `Invoice` và bộ quy ước ở mục 3.4.2; sau đó người thực hiện đề tài duyệt từng hóa đơn
   trên công cụ gán nhãn (ứng dụng Streamlit `app/label_tool.py`) hiển thị song song ảnh hóa đơn và các trường. Nguồn gốc từng
   nhãn (nháp, người duyệt, trường bị sửa, thời gian duyệt, trường suy ra) được lưu trong tệp `.meta.json` đi kèm. Phiên bản đầu
   của công cụ không chuyển danh sách trường suy ra của nháp sang nhãn đã duyệt; lỗi được phát hiện khi kiểm tra và đã sửa, danh sách
   được bổ sung lại từ nháp cho các hóa đơn người duyệt không sửa trường nào (cả 197 hóa đơn).

Việc đưa dữ liệu cho Claude để gán nhãn được người thực hiện đề tài quyết định ngày 25/11/2026 (hóa đơn là chi tiêu thông thường,
không chứa bí mật kinh doanh); ngày 26/11/2026 giảng viên hướng dẫn xác nhận cho phép đưa dữ liệu lên dịch vụ đám mây. Cần nhấn mạnh:
**Claude chỉ dùng để gán nhãn, không phải phương pháp được đánh giá**; các phương pháp AI được đánh giá (M2 và thành phần LLM của M4)
dùng mô hình mở nhỏ chạy cục bộ, khác hẳn về quy mô.

### 3.4.2. Quy ước gán nhãn

Nhãn ghi **giá trị thật in trên hóa đơn**, với các quy ước cho trường hợp không hiển nhiên:

- Thuế suất chỉ in một lần cho cả hóa đơn → điền cho mọi dòng hàng (đánh dấu suy ra). Hóa đơn không in bảng tổng hợp thuế → cộng
  từ các dòng (đánh dấu suy ra).
- Chiết khấu in theo cột từng dòng → giữ thành tiền như in và ghi `total_discount`; chiết khấu in thành dòng riêng → dòng tính chất 3.
- Hàng tặng giá 0 → tính chất 2. Dòng **có số thứ tự** → tính chất 1 (kể cả giá 0); dòng **không có số thứ tự** (tiêu đề, thành phần,
  ghi chú) → tính chất 4. Bỏ mã hàng, số serial (lược đồ không có trường này).
- Số in lệch ràng buộc kế toán (làm tròn tiền thuế, giảm giá không ghi) → **giữ đúng số in**, không sửa cho khớp.
- Hóa đơn thu hộ vé máy bay → một dòng không kê khai nộp thuế (KKKNT); phí phục vụ khách sạn → dòng riêng, giá trị suy ra được đánh
  dấu; hóa đơn bán hàng có giảm thuế theo Nghị quyết 204 → dòng giảm trừ tính chất 3.
- Hóa đơn song ngữ lấy phần tiếng Việt; tên và địa chỉ người bán lấy theo **pháp nhân**, không lấy địa điểm kinh doanh.

Các quy ước về dòng hàng không ảnh hưởng tới bảy trường quan trọng. Khi tổng tiền chưa thuế không in trên hóa đơn, nhãn ghi giá trị
suy ra (tổng thanh toán − tiền thuế hoặc cộng các thành phần). Trong nhãn, 10 giá trị thuộc trường quan trọng (7 tiền chưa thuế, 3 tiền
thuế, trên 7 hóa đơn) không tìm thấy nguyên văn trong lớp văn bản (`reports/label_quality.md`, mục 3) — phần lớn là giá trị suy ra
kiểu này hoặc số của hóa đơn vé máy bay, khách sạn mẫu TT32. Đây là các trường hợp mà phương pháp "chép đúng số in" không thể đúng.

### 3.4.3. Chất lượng nhãn

Chất lượng nhãn nháp được kiểm chứng theo hai cách (`src/eval/label_quality.py`):

1. **Gán mù trên hóa đơn có XML**: Claude gán lại 12 hóa đơn có XML mà không xem XML (bỏ 1 hóa đơn đã xem XML trước đó), rồi chấm bằng
   chính bộ độ đo của đề tài với XML làm chuẩn. Kết quả **khớp 100% trên mọi độ đo** — mọi trường header, dòng hàng (row-F1 = cell-F1 = 1,000)
   và bảng tổng hợp thuế; khác biệt duy nhất là quy ước `total_discount` rỗng so với 0 trong XML, được coi là tương đương khi chấm.
2. **Duyệt bằng tay toàn bộ 197 nháp**: người duyệt **không sửa trường nào** (197/197 giữ nguyên nháp); thời gian duyệt trung vị 11
   giây/hóa đơn, tổng 1,4 giờ.

Cần nêu rõ giới hạn: vì không có trường nào bị sửa, nhãn của 197 hóa đơn trên thực tế là **nhãn nháp đã được người kiểm tra**, và
không ước lượng được tỉ lệ lỗi còn sót của nháp từ quá trình duyệt. Bằng chứng định lượng về độ tin cậy của nhãn là kết quả gán mù 12
hóa đơn ở trên; mẫu này nhỏ và lệch về một người bán (10/13 hóa đơn XML là của cùng một chuỗi siêu thị), nên được diễn giải thận trọng.
Ngoài ra, mọi nhãn đều được kiểm tra bằng các ràng buộc kế toán (mục 3.6): ba hóa đơn vi phạm ràng buộc đều do số in trên hóa đơn gốc
và được giữ nguyên theo quy ước.

### 3.4.4. Thống kê nhãn

Bảng 3.x thống kê bộ nhãn chuẩn theo tập (`reports/label_quality.md`, mục 4).

| Tập | Số HĐ | Nhãn XML | Nhãn duyệt | Dòng hàng | Dòng/HĐ (trung vị / max) | Khuyến mại | Chiết khấu | Ghi chú | HĐ 1 thuế suất | HĐ ≥ 2 thuế suất |
|---|---|---|---|---|---|---|---|---|---|---|
| Tất cả | 210 | 13 | 197 | 1.153 | 4 / 32 | 14 | 6 | 28 | 178 | 31 |
| dev | 89 | 3 | 86 | 419 | 3 / 18 | 4 | 0 | 4 | 77 | 12 |
| test_seen | 50 | 10 | 40 | 442 | 6 / 32 | 0 | 3 | 11 | 36 | 14 |
| test_unseen | 71 | 0 | 71 | 292 | 3 / 17 | 10 | 3 | 13 | 65 | 5 |

Tập test_seen có nhiều dòng hàng và nhiều hóa đơn hai thuế suất hơn hẳn, do 10 hóa đơn siêu thị có XML (nhiều dòng, nhiều thuế suất)
đều nằm ở tập này; ngược lại test_unseen có nhiều dòng khuyến mại và ghi chú hơn. Các khác biệt về độ khó này cần được tính đến khi so
sánh kết quả giữa các tập, đặc biệt với độ đo dòng hàng.

## 3.5. Chia tập theo người bán

Để đo khả năng tổng quát sang mẫu chưa gặp (RQ2), dữ liệu được chia **theo người bán** thay vì ngẫu nhiên (`src/split.py`, seed 42):

- Hóa đơn được nhóm theo MST gốc của người bán (gộp các chi nhánh vào cùng nhóm).
- Nhóm quá lớn (> 30 hóa đơn — chỉ có một chuỗi siêu thị) chỉ giữ 15 hóa đơn để không áp đảo tập đánh giá; 10 hóa đơn có XML của nhóm
  này vào test_seen, 5 vào dev, phần còn lại bị loại.
- **test_unseen** (khoảng 70 hóa đơn) được bốc từ các nhóm nhỏ (≤ 9 hóa đơn); người bán của test_unseen không xuất hiện trong dev.
- Với các nhóm còn lại (seen), ⌊25%⌋ số hóa đơn mỗi nhóm vào **test_seen**, phần còn lại vào **dev**; nhóm dưới 4 hóa đơn vì vậy
  nằm trọn trong dev (test_seen chỉ gồm 18 nhóm).
- Ba hóa đơn không hợp lệ (một hóa đơn khách lẻ không phải của người mua; hai hóa đơn không có số, mã cơ quan thuế và chữ ký) bị loại
  **sau** khi chia, để các hóa đơn khác giữ nguyên tập. Hai hóa đơn không xác định được MST người bán cũng bị loại; tổng cộng 71 hóa
  đơn bị loại = 66 vượt giới hạn nhóm lớn + 3 không hợp lệ + 2 không rõ người bán.

| Tập | Số hóa đơn | Số nhóm người bán | Nhãn XML | Nhãn duyệt |
|---|---|---|---|---|
| dev | 240 | 75 | 3 | 86 |
| test_seen | 50 | 18 | 10 | 40 |
| test_unseen | 71 | 31 | 0 | 71 |
| loại | 71 | 3 | — | — |

Không có nhóm người bán nào vừa thuộc seen vừa thuộc unseen (`reports/splits.md`). Toàn bộ hóa đơn test có nhãn; ở dev chỉ 89/240 hóa
đơn có nhãn (đủ để phát triển và chọn ví dụ few-shot). Một số đặc điểm cần lưu ý khi diễn giải: test_unseen không có hóa đơn của nền
tảng hilo và einvoice.com.vn, có ít hóa đơn Viettel (4) và gần như không có hóa đơn từ cổng tự vận hành của doanh nghiệp bán lẻ (1).

**Quy tắc phát triển.** Luật của phương pháp truyền thống, nội dung prompt và ví dụ few-shot chỉ được xây dựng, chỉnh sửa dựa trên lỗi
quan sát ở tập **dev**. Tập test chỉ chạy **một lần** sau khi phương pháp đã chốt, và không chỉnh phương pháp sau khi xem kết quả test.
(Việc duyệt nhãn buộc người duyệt nhìn hóa đơn test, nhưng không xem lỗi của phương pháp trên đó.)

## 3.6. Ràng buộc kế toán

Mô-đun `src/validation/rules.py` kiểm tra một bản ghi `Invoice` theo các ràng buộc sau; mọi ràng buộc số học cho phép sai số làm tròn
max(2 đồng, số dòng hàng):

1. **Chữ số kiểm tra MST**: với MST 10 chữ số $d_1 \dots d_{10}$, $d_{10} = 10 - \left(\sum_{i=1}^{9} w_i d_i \bmod 11\right)$ với trọng số
   $w = (31, 29, 23, 19, 17, 13, 7, 5, 3)$ (MST 12 chữ số của cá nhân chỉ kiểm tra độ dài).
2. **MST người mua**, nếu có, phải đúng MST của doanh nghiệp (người mua cố định); **ngày lập** nằm trong khoảng hợp lệ.
3. **Tổng thanh toán** = tổng tiền chưa thuế + tổng tiền thuế.
4. **Tổng thành tiền các dòng** (dòng chiết khấu mang dấu âm, bỏ dòng khuyến mại và ghi chú) = tổng tiền chưa thuế, hoặc bằng tổng tiền chưa
   thuế cộng tổng chiết khấu khi chiết khấu in theo cột.
5. Với mỗi thuế suất: **tiền thuế ≈ thuế suất × tiền chịu thuế**; tổng tiền thuế theo các thuế suất = tổng tiền thuế.
6. Với mỗi dòng: **số lượng × đơn giá ≈ thành tiền** (cho phép lệch 0,5% do đơn giá đã làm tròn).

Các ràng buộc được dùng cho ba mục đích: kiểm tra nhãn, đo tỉ lệ kết quả hợp lệ của mỗi phương pháp, và làm tín hiệu định tuyến
trong phương pháp kết hợp M4.

## 3.7. Các phương pháp trích xuất

### 3.7.1. M1b — Nhãn neo và biểu thức chính quy

M1b (`src/methods/anchor_regex/`) là phương pháp luật chung, không có mẫu riêng cho người bán nào, chạy trên lớp văn bản:

- **Nhãn neo theo trường**: mỗi trường có danh sách nhãn từ cụ thể đến chung ("Ký hiệu", "Mã số thuế", "MST", "Tax code", "Tổng tiền thanh toán"…).
  Phần tiếng Anh trong ngoặc hoặc sau dấu "/" và dấu hai chấm được bỏ qua, nhưng không vượt qua xuống dòng.
- **MST** được nhận dạng kể cả khi bị tách từng chữ số và có hậu tố chi nhánh. Vị trí nhãn "người mua" (Buyer, Khách hàng, Đơn vị
  mua…) chia văn bản thành khối người bán và khối người mua; MST người bán là MST đứng trước khối người mua (bỏ dòng ghi đơn vị cung
  cấp phần mềm), ưu tiên MST qua kiểm tra chữ số kiểm tra. Các trường thông tin chung chỉ đọc ở **trang 1**; ba tổng tiền đọc trên
  toàn văn bản (tổng thường in ở trang cuối).
- **Tên người bán** lấy dòng chữ in hoa đứng ngay trên MST người bán khi không có nhãn; **địa chỉ** nối thêm dòng tiếp theo nếu bị
  xuống dòng, dừng ở nhãn trường kế tiếp.
- **Ký hiệu, mẫu số, số, ngày, mã cơ quan thuế, hình thức thanh toán**: biểu thức chính quy theo cấu trúc quy định (mục 2.1.2).
- **Ba tổng tiền**: trước hết đọc giá trị sau các nhãn neo tổng ("Cộng tiền hàng", "Tiền thuế GTGT", "Tổng tiền thanh toán"…).
  Sau đó tìm **bộ ba** nhất quán: trên mỗi dòng có ít nhất ba số tiền, ba số cuối $(a, b, c)$ phải thỏa $|a + b - c| \le 1$, $a > 0$,
  $0 \le b \le 0{,}11a + 1$ (thuế không quá 10% cộng làm tròn) và $c \ge 1000$; nhiều dòng thỏa thì chọn $c$ lớn nhất (dòng hàng cũng
  có thể thỏa nhưng nhỏ hơn dòng tổng). Bộ ba chỉ được dùng khi khớp tổng thanh toán đọc theo nhãn neo (hoặc khi không đọc được tổng
  thanh toán), và khi đó thay cho cặp tiền chưa thuế – tiền thuế nếu cặp này không cộng ra tổng thanh toán. Thiếu một giá trị thì suy
  ra bằng phép cộng hoặc trừ từ hai giá trị kia; không tìm được thì **để trống thay vì đoán**.
- **Tổng hợp thuế** chỉ điền khi hóa đơn có một thuế suất. M1b **không trích dòng hàng** (nhiệm vụ của M1a và các phương pháp AI), nên
  độ đo dòng hàng của M1b bằng 0 theo định nghĩa.

Các luật được phát triển lặp trên tập dev: chạy, xem lỗi trên dev, sửa luật, chạy lại; sau đó **chốt luật** trước khi chạy tập test.

### 3.7.2. M1a — Mẫu bố cục ("cắt và gán khung")

M1a (`src/methods/template_based/`) là phương pháp truyền thống theo mẫu: một bộ máy dùng chung (`engine.py`, khoảng 340 dòng) và
**9 mẫu** khai báo bằng tệp YAML (`templates/*.yaml`, 30–45 dòng mỗi mẫu). Mỗi mẫu mô tả **một bố cục** của một nền tảng phát hành:

- **Nhận diện mẫu**: nền tảng phát hành (cột `platform` của bảng kê tài liệu), phần mềm tạo PDF (trường *Producer* trong siêu dữ liệu
  PDF, ví dụ "HiQPdf", "Apache FOP") và các cụm chữ bắt buộc hoặc bị cấm (ví dụ "Tổng hợp" so với "Cộng tiền hàng" để tách hai biến thể
  của cùng nền tảng). Mẫu đầu tiên khớp được dùng; **không mẫu nào khớp thì M1a trả về bản ghi rỗng**, đúng hành vi của một hệ
  thống theo mẫu khi gặp bố cục chưa định nghĩa.
- **Dòng và vùng**: các từ (kèm khung bao) được gom thành dòng theo trang và tâm dọc (lệch không quá 4 pt). Một nhãn neo riêng của mẫu
  (ví dụ "người mua") chia trang 1 thành khối người bán và khối người mua.
- **Trường thông tin chung**: mỗi trường gắn với **nhãn in sẵn của mẫu** (biểu thức chính quy, có thể khai báo nhiều cách viết để thử
  lần lượt) và một vùng giá trị: cụm chữ liền mạch ngay bên phải nhãn trên cùng dòng, dừng ở khoảng trống ngang lớn hơn 14 pt (sang cột
  khác); phần còn lại của từ chứa cuối nhãn cũng được lấy (nhãn dính giá trị, ví dụ "hàng:CÔNG TY…"). Các tùy chọn khác: lấy cả dòng
  (ngày lập), lấy dòng ngay trên một dòng khớp (tên người bán in không nhãn phía trên dòng MST), nối dòng tràn thẳng cột giá trị (địa
  chỉ), lấy giá trị in lệch lên dòng trên nhãn, bỏ chữ dọc ở lề phải trang (mẫu Thái Sơn).
- **Bảng hàng hóa**: dòng tiêu đề bảng được tìm theo nhãn ("STT"); vùng tiêu đề kéo dài một khoảng cố định của mẫu lên trên và xuống
  dưới (tiêu đề nhiều dòng, song ngữ). Các từ trong vùng này được gom thành cụm theo trục ngang, mỗi cụm khớp với một cột của mẫu
  (STT, tên hàng, đơn vị tính, số lượng, đơn giá, thành tiền, thuế suất; cột không thuộc lược đồ như tiền thuế, thành tiền sau thuế
  được khai báo để bỏ qua). **Biên cột là trung điểm khoảng trống giữa hai tiêu đề kề nhau**, tính lại trên từng hóa đơn vì vị trí
  dọc của bảng trôi theo độ dài phần đầu hóa đơn. Dòng có STT là số nguyên mở một mặt hàng; các dòng khác (tên hàng tràn dòng, đơn vị
  tính xuống dòng) gắn vào mặt hàng có STT gần nhất theo trục dọc; dòng đánh số cột ("1 2 3 … 6 = 4 x 5") bị bỏ qua. Bảng kết thúc ở
  nhãn phần tổng của mẫu.
- **Tổng tiền và thuế**: mỗi nhãn tổng của mẫu ánh xạ tới một hoặc nhiều trường; các số đứng bên phải nhãn được gán theo thứ tự trái
  sang phải, hoặc canh phải khi mẫu khai báo (dòng "Tổng cộng" có thêm cột chiết khấu), hoặc lấy ở dòng trên khi mẫu in số phía trên
  nhãn. Bảng tổng hợp thuế đọc theo các nhãn có thuế suất; nhiều nhãn cùng thuế suất được gộp thành một dòng. Theo cùng quy ước gán
  nhãn, thuế suất in một lần được điền cho mọi dòng hàng, và hóa đơn một thuế suất không in bảng tổng hợp thì dựng một dòng từ tổng tiền.

Chín mẫu phủ tám nền tảng hoặc biến thể có nhiều hóa đơn nhất trong dev: MISA meInvoice (2 biến thể phần tổng), Viettel, M-Invoice,
BKAV, Thái Sơn (2 biến thể), EasyInvoice. Không làm mẫu VNPT vì các hóa đơn dev của nền tảng này là mẫu riêng của một khách sạn, không
đại diện cho nền tảng. Mỗi mẫu được viết từ một đến ba hóa đơn dev bằng một công cụ in từng dòng chữ kèm hoành độ, rồi lặp: chạy trên
mọi hóa đơn dev khớp mẫu, so với nhãn, sửa mẫu hoặc bổ sung tùy chọn chung cho bộ máy. Trên dev, 46/89 hóa đơn khớp một mẫu. Mẫu được
**chốt ngày 03/12/2026** (nhật ký quyết định) rồi chạy tập test một lần. Bộ máy chỉ dùng mô-đun chuẩn hóa chung (mục 3.2.3), không dùng
luật của M1b.

### 3.7.3. M2 — LLM trên lớp văn bản

M2 (`src/methods/llm_text/`) đưa toàn bộ lớp văn bản của hóa đơn vào một LLM mở chạy cục bộ qua Ollama và yêu cầu sinh JSON theo lược
đồ `Invoice`.

**Mô hình.** Hai cỡ thuộc họ Qwen3 [25]: `qwen3:4b-instruct-2507-q4_K_M` (4B tham số, bản chỉ có chế độ không suy nghĩ [28], lượng tử
Q4_K_M, 2,5 GB) và `qwen3:8b` (bản lai có chế độ suy nghĩ, khoảng 5,2 GB). Với bản 8B, chế độ suy nghĩ được yêu cầu tắt bằng tham
số `think=false` cộng công tắc "/no_think" của Qwen3 ở lượt hỏi cuối, để hai cỡ được so sánh trong cùng điều kiện; độ dài chuỗi suy
nghĩ thực tế được ghi lại cho từng hóa đơn (`thinking_chars`) để kiểm chứng. <!-- cập nhật số thinking_chars sau lượt Kaggle --> Lựa chọn bản instruct
cho 4B xuất phát từ đo thử: bản lai `qwen3:4b` vẫn sinh chuỗi suy nghĩ dù đặt `think=false` và chậm khoảng 9 lần trên cùng hóa đơn.

**Prompt.** Prompt hệ thống (`prompt.py`) là **định nghĩa nhiệm vụ** gồm các quy tắc bám đúng quy ước gán nhãn: chỉ lấy giá trị có
trên hóa đơn, không suy đoán; cấu trúc ký hiệu 6 ký tự (không kèm chữ số mẫu số); số hóa đơn giữ nguyên như in; ngày dạng ISO; MST chỉ
gồm chữ số, MST người bán lấy trong khối người bán (không lấy MST người mua hay MST đơn vị cung cấp phần mềm in ở chân trang); số tiền
là số thuần, **chép đúng số in, không tự tính lại** (chỉ suy ra tiền chưa thuế khi hóa đơn không in); các mã thuế suất; định nghĩa
tính chất dòng hàng; tách đúng cột tên hàng – đơn vị tính – số lượng – đơn giá. Văn bản nhiều trang được ngăn bằng dấu "--- Trang i ---".

Prompt trải qua ba phiên bản trên **tập dev**: v1 → v2 bổ sung quy tắc tách tên hàng khỏi đơn vị tính (lỗi phổ biến nhất ở dòng hàng); v2 → v3 nhấn mạnh cấu trúc 6 ký tự của ký hiệu (ký hiệu dính chữ số mẫu số là lỗi
thường gặp), bổ sung quy tắc chép số in và vị trí MST người bán, sau khi phân tích lỗi của lượt chạy dev đầy đủ. **Phiên bản v3 được chốt** trước khi chạy tập test.

**Ép cấu trúc đầu ra.** JSON schema sinh từ lược đồ Pydantic (bỏ `format: date`, giá trị mặc định và tiêu đề để văn phạm đơn giản hơn;
mọi trường bắt buộc có mặt, giá trị có thể null) được truyền qua tham số `format` của Ollama [35]. Kích thước ngữ cảnh chọn theo độ dài
văn bản (8.192 đến 32.768 token) sao cho đủ chỗ cho cả prompt và JSON đầu ra; lượt sinh bị cắt do hết ngữ cảnh được ghi nhận riêng.

**Zero-shot và few-shot.** Bản few-shot thêm hai cặp ví dụ (văn bản hóa đơn → JSON đáp án) trước hóa đơn cần trích. Ví dụ được chọn
**tự động và cố định** từ dev: hai hóa đơn ngắn nhất có nhãn (≤ 2.500 ký tự, ≥ 2 dòng hàng), mỗi nhóm người bán tối đa một hóa đơn
(`select_shots`). Hai hóa đơn này bị loại khỏi phần chấm điểm của bản few-shot.

**Đọc kết quả.** Bước đọc kết quả của M2 (`src/methods/parse.py`, cũng dùng cho thành phần LLM của M4) chuyển JSON thành `Invoice`: mọi giá trị đi qua mô-đun chuẩn
hóa; giá trị không đọc được → rỗng (không đoán); một dòng hàng lỗi kiểu chỉ bỏ dòng đó. Có một bước hậu xử lý theo cấu trúc quy định:
nếu ký hiệu trả về khớp mẫu "[chữ số mẫu số] + 6 ký tự TT78" (ví dụ "1K26TUL"), tách thành mẫu số "1" (chỉ khi mô hình chưa trả mẫu số) và
ký hiệu "K26TUL"; ký tự thừa phía sau 6 ký tự cũng bị cắt ("K24TDAKHÊ" → "K24TDA"); mẫu cũ TT32 giữ nguyên. Bước này dựa trên quy định về ký hiệu, không dựa trên nhãn.

**Tái lập.** temperature = 0, seed = 42; tên mô hình, bản lượng tử, phiên bản Ollama, phần cứng và các hóa đơn few-shot được ghi kèm
mỗi lượt chạy (`_run.json`).

### 3.7.4. Chọn mô hình và tối ưu M2 (không cập nhật trọng số)

Mọi bước trong mục này chỉ dùng **tập dev**; số liệu lấy từ `reports/gd2.md` (sinh bởi `src/eval/gd2.py`). "Tối ưu" ở đây là tối ưu
**không cập nhật trọng số**: prompt, ví dụ few-shot, tham số suy luận và hậu xử lý.

**Tiêu chí loại trước.** Mô hình phải vừa GPU 6 GB khi lượng tử 4 bit, hỗ trợ tiếng Việt, là bản *instruct* không bật chế độ suy
nghĩ (bản suy nghĩ chậm khoảng 9 lần trên cùng hóa đơn), sinh được JSON theo lược đồ qua Ollama và có trọng số mở. Năm ứng viên cỡ
3–4B qua tiêu chí này được **sàng lọc zero-shot** với cùng prompt v3 trên 28 hóa đơn dev (bảng 3.x; tốc độ và bộ nhớ đo trên GPU T4).

| Mô hình | Tham số | HĐ đúng 7 trường | Trường header | row-F1 dòng hàng | Qua ràng buộc | p50 (s) | VRAM (GB) |
|---|---|---|---|---|---|---|---|
| Qwen3-4B-Instruct-2507 | 4,0B | **82,1%** | 96,4% | 0,309 | 64,3% | 14,6 | 3,88 |
| Qwen2.5-3B | 3,1B | 67,9% | 88,4% | 0,069 | 35,7% | 11,1 | 2,41 |
| Gemma 3 4B | 3,9B | 64,3% | 83,4% | 0,226 | 21,4% | 15,2 | 3,04 |
| Llama 3.2 3B | 3,2B | 7,1% | 74,6% | 0,164 | 14,3% | 10,6 | 3,12 |
| Phi-4-mini | 3,8B | 3,6% | 68,1% | 0,023 | 14,3% | 14,5 | 3,73 |

Các ứng viên đều vừa bộ nhớ và nhanh tương đương nhau, nên tiêu chí quyết định là độ chính xác: Qwen3-4B được chọn, hơn ứng viên thứ
hai 14 điểm; Llama 3.2 và Phi-4-mini sai chủ yếu ở MST người bán và các tổng tiền. Qwen3-8B cùng họ được thêm làm đối chứng về cỡ.

**Thang tối ưu.** Trên 87 hóa đơn dev (loại 2 hóa đơn ví dụ), tỉ lệ hóa đơn đúng 7 trường của Qwen3-4B tăng qua từng bước: bản gốc
zero-shot prompt v2 73,6% → thêm hậu xử lý tách mẫu số khỏi ký hiệu 79,3% → prompt v3 80,5% → thêm 2 ví dụ few-shot 89,7%; row-F1
dòng hàng tăng từ 0,308 lên 0,536, tỉ lệ qua ràng buộc từ 67,8% lên 81,6%.

**Quét tham số (phân tích độ nhạy).** Số ví dụ few-shot k = 0, 1, 2, 4 cho 82,4%, 87,1%, 89,4%, 90,6% (85 hóa đơn chung): lợi ích
lớn nhất ở 1–2 ví dụ. Lượng tử 8 bit (Q8_0) cho 84,3% so với 82,0% của Q4_K_M (zero-shot, 89 hóa đơn) nhưng cần 5,66 GB thay vì
3,88 GB — sát giới hạn 6 GB — và chậm hơn khoảng 30% (p50 19,0 s so với 14,7 s).

**Cấu hình chính** của M2 — Qwen3-4B, Q4_K_M, prompt v3, k = 2 — được **chốt trước khi chạy tập test**. Kết quả quét chỉ dùng để phân
tích độ nhạy, không dùng để chọn lại cấu hình rồi chạy lại test.

### 3.7.5. M4 — Kết hợp luật, ràng buộc kế toán và LLM

M4 (`src/methods/hybrid/`) là phương pháp đề xuất. Với mỗi hóa đơn, M4 chạy M1b và M2 (cấu hình chính) rồi dùng ràng buộc kế toán làm
"trọng tài" cho phần thông tin chung:

1. **Kiểm tra kết quả của luật**: M1b phải có đủ 7 trường quan trọng và không vi phạm ràng buộc nào ở mục 3.6 (chữ số kiểm tra MST,
   MST người mua, khoảng ngày, tổng thanh toán, tiền thuế theo thuế suất).
2. **Qua kiểm tra** → giữ nguyên thông tin chung của luật (nhánh "luật").
3. **Không qua** → hợp nhất (nhánh "LLM"): trường rỗng ở M1b hoặc thuộc ràng buộc bị vi phạm lấy giá trị của LLM; nếu một trong ba tổng
   tiền bị thay thì thay cả bộ ba để giữ quan hệ cộng; nếu bản hợp nhất vẫn vi phạm nhiều ràng buộc hơn bản LLM nguyên vẹn thì dùng
   nguyên bản LLM.
4. **Dòng hàng luôn lấy từ LLM** (M1b không trích dòng hàng); bảng tổng hợp thuế giữ của luật nếu có và không vi phạm, ngược lại lấy
   từ LLM.

Thiết kế ban đầu (chỉ gọi LLM cho hóa đơn không qua kiểm tra) được so với bản trên **trên dev**: hai bản đạt cùng tỉ lệ hóa đơn đúng 7
trường, nhưng bản chỉ gọi LLM khi cần gần như không có dòng hàng (row-F1 0,02, vì khoảng 91% hóa đơn đi nhánh luật). Bản luôn lấy dòng
hàng từ LLM được **chốt ngày 03/12/2026** (nhật ký quyết định); đổi lại, M4 luôn tốn chi phí một lượt LLM. Khi chấm, M4 đọc lại dự đoán
M2 đã lưu (`CachedLLM`) thay vì gọi lại mô hình: M2 chạy với temperature 0 và seed cố định nên kết quả tương đương gọi lại, và tập test
không phải chạy lại mô hình. Ứng dụng minh họa gọi LLM thật (`m4_live`).

## 3.8. Độ đo và quy ước chấm điểm

Bộ độ đo (`src/eval/metrics.py`) áp dụng như nhau cho mọi phương pháp và cho việc đo chất lượng nhãn:

- **Theo trường**: mỗi cặp (nhãn, dự đoán) sau chuẩn hóa được xếp vào một trong các trạng thái đúng có giá trị, đúng rỗng, dự đoán thừa,
  bỏ sót, hoặc **sai** (cả hai có giá trị nhưng khác nhau — tính đồng thời là một dương tính giả và một âm tính giả). Từ đó tính độ chính
  xác, precision, recall, F1; ANLS (τ = 0,5) cho tên, địa chỉ, hình thức thanh toán.
- **Theo hóa đơn**: tỉ lệ hóa đơn đúng **toàn bộ** bảy trường quan trọng — độ đo chính, gần nhất với nhu cầu hạch toán.
- **Bảng hàng hóa và bảng tổng hợp thuế**: ghép dòng dự đoán với dòng nhãn bằng thuật toán Hungarian [44] trên ma trận chi phí
  1 − độ giống dòng; cặp có độ giống < 0,5 không được ghép. Dòng hàng so 7 cột (bỏ số thứ tự); *row-F1* đếm dòng đúng mọi cột,
  *cell-F1* đếm từng ô.
- **Độ tin cậy**: tỉ lệ kết quả qua toàn bộ ràng buộc kế toán; **tỉ lệ ảo giác** = tỉ lệ giá trị dự đoán ở các trường thông tin chung
  (không tính ô dòng hàng và bảng thuế) không tìm thấy trong lớp văn bản của hóa đơn (tên, địa chỉ so theo từ; số tiền thử cả hai quy ước dấu thập phân; ngày theo các định dạng phổ biến).
- **Chi phí**: thời gian mỗi hóa đơn (p50, p95), số token vào/ra, phần cứng; thời gian của các phần cứng khác nhau được báo cáo tách
  riêng (`src/eval/compare.py`).

Quy ước chấm (chốt trước khi chạy test): bỏ dòng tổng hợp thuế toàn số 0 ở cả hai phía; `total_discount` bằng 0 tương đương rỗng; số
hóa đơn bỏ số 0 ở đầu ("00002195" ≡ "2195"); số tiền ở trường thông tin chung so tới 2 chữ số thập phân, số lượng – đơn giá – thành tiền ở dòng
hàng so tới 3 chữ số; dự đoán bị thiếu (phương pháp lỗi) tính là mọi trường
rỗng. Tỉ lệ ảo giác tính cả trường suy ra hợp lệ (ví dụ tiền chưa thuế không in), nên cần đọc kèm nhãn.

Bộ độ đo được kiểm chứng bằng hai phép thử: chấm XML với chính nó cho 100% mọi độ đo, và thuật toán Hungarian tự cài đặt cho kết quả
trùng vét cạn trên các ma trận nhỏ ngẫu nhiên (`tests/test_metrics.py`).

## 3.9. Thiết lập thực nghiệm và tái lập

- **Phần mềm**: Python 3.14 (máy cá nhân), PyMuPDF, Pydantic, RapidFuzz; Ollama 0.40.18. Mã nguồn đã được chạy thử với Python 3.11
  và pandas 2 (môi trường tương tự Kaggle). <!-- cập nhật phiên bản Python thực tế trên Kaggle từ log -->
- **Phần cứng**: máy cá nhân dùng GPU NVIDIA RTX 3060 Laptop 6 GB (driver 621.40); khi chạy lâu GPU quá nhiệt (khoảng 90°C) và hạ xung,
  làm thời gian mỗi hóa đơn tăng nhiều lần. Các lượt chạy LLM còn lại (M2 trên tập test, bản 8B, sàng lọc và quét tham số) được thực
  hiện trên GPU NVIDIA T4 16 GB của Kaggle, dùng cùng mã
  nguồn, cùng mô hình, cùng phiên bản Ollama và cùng tham số. Độ chính xác được so sánh trực tiếp giữa hai môi trường (có thể lệch nhỏ do
  khác GPU); tốc độ luôn được báo cáo kèm phần cứng.
- **Tham số sinh**: temperature 0, seed 42, không suy nghĩ; ép JSON schema.
- **Kiểm thử phần mềm**: 309 kiểm thử đơn vị (pytest) cho chuẩn hóa, ràng buộc kế toán, phân tích XML, chia tập, độ đo, các phương pháp
  (với mô hình giả lập, bộ máy mẫu và định tuyến M4) và công cụ đóng gói chạy trên Kaggle.
- **Số liệu báo cáo** đều sinh bằng script trong `reports/`, không chép tay.
