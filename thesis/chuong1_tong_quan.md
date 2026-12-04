<!--
Bản nháp Chương 1. Số liệu dữ liệu lấy từ invoice-extraction/reports/eda.md và reports/splits.md (do script sinh).
Trích dẫn [n] theo thesis/tai_lieu_tham_khao.md (văn bản pháp lý: đối chiếu bản gốc trước khi nộp). Không đưa kết quả thực nghiệm vào chương này.
Tên đề tài (GV chốt): "Xây dựng hệ thống trích xuất thông tin hóa đơn PDF". Từ 03/12/2026 đề tài gồm 4 phương pháp M1a, M1b, M2, M4
(bỏ phương pháp đọc ảnh trang theo góp ý GV).
-->

# CHƯƠNG 1. TỔNG QUAN

## 1.1. Bối cảnh

### 1.1.1. Hóa đơn điện tử tại Việt Nam

Hóa đơn giá trị gia tăng (GTGT) là chứng từ trung tâm trong kế toán doanh nghiệp: mỗi hóa đơn đầu vào là căn cứ để hạch
toán chi phí, kê khai và khấu trừ thuế GTGT. Khung pháp lý hiện hành của hóa đơn điện tử tại Việt Nam được xác lập
bởi Nghị định 123/2020/NĐ-CP [1] và Thông tư 78/2021/TT-BTC [2], áp dụng từ ngày 01/7/2022. Khung này sau đó được sửa đổi,
thay thế: Nghị định 70/2025/NĐ-CP [3] và Thông tư 32/2025/TT-BTC [4] (hiệu lực từ 01/6/2025, thay Thông tư 78), rồi Nghị
định 254/2026/NĐ-CP và Thông tư 91/2026/TT-BTC [5] (hiệu lực từ 01/7/2026). Theo các bản tóm tắt [3]–[5], những lần sửa đổi này
chủ yếu bổ sung trường hợp và thời điểm lập hóa đơn cùng thủ tục; các nội dung bắt buộc mà đề tài trích xuất (ký hiệu, số,
ngày, thông tin người bán – người mua, hàng hóa, thuế suất, tổng tiền) vẫn giữ nguyên. <!-- CẦN KIỂM với bản gốc TT32/2025, NĐ254/2026 -->
 Đến tháng 9/2025, cơ quan
thuế đã tiếp nhận và xử lý hơn 17,5 tỷ hóa đơn điện tử [8]. Các văn bản này quy định nội dung bắt buộc của hóa đơn (ký hiệu mẫu số, ký hiệu hóa đơn, số hóa đơn, ngày lập, tên – địa
chỉ – mã số thuế của người bán và người mua, danh sách hàng hóa dịch vụ, thuế suất, tiền thuế, tổng tiền thanh toán…), đồng
thời chuẩn hóa định dạng dữ liệu XML mà mọi hóa đơn phải tuân theo khi truyền lên hệ thống của cơ quan thuế [6].

Tuy dữ liệu gốc của hóa đơn điện tử là tệp XML có cấu trúc, trên thực tế doanh nghiệp mua hàng thường **chỉ nhận được bản
thể hiện PDF**: hóa đơn được gửi qua email dưới dạng tệp PDF đính kèm, được tải từ cổng tra cứu của nhà cung cấp dịch vụ hóa
đơn điện tử, hoặc được lưu trữ dưới dạng PDF trong hồ sơ kế toán. Bản XML chỉ có khi người bán chủ động gửi kèm hoặc khi
doanh nghiệp tra cứu lại trên cổng thông tin của cơ quan thuế. Trong bộ dữ liệu của đề tài, chỉ 13 trong 432 hóa đơn có tệp
XML đi kèm (mục 1.3).

### 1.1.2. Vì sao cần trích xuất tự động

Để hạch toán, kế toán phải nhập lại thông tin từ bản PDF vào phần mềm kế toán: số hóa đơn, ngày, mã số thuế người bán, các
khoản tiền và từng dòng hàng hóa. Công việc này lặp lại, tốn thời gian và dễ sai sót (nhầm chữ số trong mã số thuế, gõ sai số
tiền, bỏ sót dòng hàng). Sai sót có hậu quả trực tiếp: kê khai sai thuế GTGT đầu vào được khấu trừ, chênh lệch sổ sách khi
đối chiếu công nợ, hoặc phải lập lại tờ khai.

Khác với ảnh chụp hóa đơn bán lẻ — đối tượng của phần lớn nghiên cứu trích xuất thông tin hóa đơn hiện nay [9], [10],
[16] — hóa đơn điện tử dạng PDF **số** (sinh trực tiếp từ phần mềm, không qua máy quét) đã có sẵn lớp văn bản (text
layer). Bài toán vì vậy không còn là nhận dạng ký tự (OCR) mà là **hiểu bố cục và gán đúng giá trị vào đúng trường**. Khó khăn
nằm ở chỗ mỗi nhà cung cấp dịch vụ hóa đơn điện tử (MISA, BKAV, Viettel, VNPT, Thái Sơn…) và nhiều doanh nghiệp lớn tự vận
hành (siêu thị, chuỗi bán lẻ) dùng mẫu thể hiện riêng: vị trí, nhãn trường (“Mã số thuế”, “MST”, “Tax code”), cách in song
ngữ, cách trình bày bảng hàng và bảng tổng hợp thuế đều khác nhau. Thứ tự chữ trong text layer cũng thường không trùng với
thứ tự đọc của con người.

### 1.1.3. Hai hướng tiếp cận

Có hai hướng chính để giải bài toán này:

- **Hướng truyền thống**: lấy văn bản cùng tọa độ từ PDF, sau đó dùng mẫu (template) định nghĩa vùng tọa độ cho từng trường
  của từng mẫu hóa đơn (“cắt và gán khung”), hoặc dùng luật chung dựa trên nhãn neo và biểu thức chính quy (anchor + regex).
  Cách làm này nhanh, tất định, truy vết được, chạy trên máy cấu hình thấp, nhưng phải viết và bảo trì luật cho từng mẫu và
  dễ hỏng khi gặp mẫu mới.
- **Hướng AI đầu-cuối (end-to-end)**: đưa toàn bộ văn bản của hóa đơn vào một mô hình ngôn ngữ lớn (LLM), yêu cầu sinh
  trực tiếp kết quả có cấu trúc (JSON). Cách làm này bỏ được bước thiết kế luật theo
  mẫu và hứa hẹn tổng quát hóa tốt hơn cho mẫu chưa gặp, nhưng đổi lại là chi phí tính toán lớn hơn nhiều, độ trễ cao, khó
  truy vết và có nguy cơ “ảo giác” (sinh giá trị không có trên hóa đơn) [38].

Câu hỏi thực tiễn đặt ra cho một doanh nghiệp vừa và nhỏ là: **bỏ đi bước thiết kế luật thì được gì và mất gì**, khi chỉ có
phần cứng phổ thông (máy tính xách tay có GPU dưới 8 GB) và không muốn gửi dữ liệu kế toán ra dịch vụ đám mây.

## 1.2. Phát biểu bài toán

**Đầu vào**: một tệp PDF hóa đơn GTGT điện tử đầu vào (PDF số, có text layer, 1–3 trang), lập theo Thông tư 78/2021/TT-BTC
(và Thông tư 32/2025/TT-BTC thay thế từ 6/2025, cùng nội dung bắt buộc), hoặc mẫu cũ theo Thông tư 32/2011/TT-BTC (ký hiệu
dạng "AA/22E", còn gặp trong dữ liệu năm 2022). Trong báo cáo, "mẫu TT32" luôn chỉ mẫu cũ theo Thông tư 32/2011.

**Đầu ra**: một bản ghi có cấu trúc theo lược đồ `Invoice` bám sát định dạng XML của hóa đơn điện tử, gồm:

- *Thông tin chung (header)*: ký hiệu mẫu số, ký hiệu hóa đơn, số hóa đơn, mã của cơ quan thuế, ngày lập, đơn vị tiền tệ,
  hình thức thanh toán; tên, địa chỉ, mã số thuế của người bán và người mua.
- *Tổng tiền*: tổng tiền chưa thuế, tổng tiền thuế GTGT, tổng chiết khấu thương mại, tổng tiền thanh toán.
- *Bảng hàng hóa, dịch vụ*: với mỗi dòng – số thứ tự, tính chất dòng (hàng hóa, khuyến mại, chiết khấu, ghi chú), tên hàng,
  đơn vị tính, số lượng, đơn giá, thành tiền, thuế suất.
- *Bảng tổng hợp thuế*: với mỗi thuế suất – tiền chịu thuế và tiền thuế.

Bảy trường được coi là **quan trọng** vì đủ để định danh hóa đơn và hạch toán: ký hiệu, số hóa đơn, ngày lập, mã số thuế
người bán, tổng tiền chưa thuế, tổng tiền thuế, tổng tiền thanh toán. Một hóa đơn được xem là trích xuất đúng khi cả bảy
trường này đều đúng sau chuẩn hóa.

Ngoài độ chính xác, kết quả trích xuất còn phải **nhất quán về kế toán**: tổng thanh toán bằng tiền chưa thuế cộng tiền thuế;
tổng thành tiền các dòng bằng tiền chưa thuế; tiền thuế xấp xỉ thuế suất nhân tiền chịu thuế; mã số thuế đúng thuật toán kiểm
tra. Các ràng buộc này vừa dùng để đánh giá, vừa là cơ sở cho phương pháp kết hợp (mục 1.4).

## 1.3. Dữ liệu

Dữ liệu do giảng viên hướng dẫn cung cấp: toàn bộ hóa đơn GTGT đầu vào giai đoạn 2022–2026 của một doanh nghiệp (người mua cố
định: Công ty TNHH Tin học Nhất Nam). Sau khi giải nén, loại trùng và phân loại:

- 468 tệp PDF (kể cả trong tệp nén) → 443 tệp sau khi loại trùng → **432 hóa đơn** dùng được; phần còn lại là thông báo sai
  sót, tài liệu quét, tệp bị mã hóa, vận đơn và biên bản.
- 71,3% hóa đơn có 1 trang, 27,3% có 2 trang, 1,4% có 3 trang.
- Khoảng 30 nền tảng phát hành hóa đơn điện tử; **113 người bán**, trong đó 58 người bán chỉ xuất hiện một lần và 10 người bán
  lớn nhất chiếm 50,5% số hóa đơn — phân bố đuôi dài điển hình của hóa đơn đầu vào doanh nghiệp.
- Chỉ **13 hóa đơn** có tệp XML đi kèm (làm nhãn chuẩn), nên 197 hóa đơn còn lại cần gán nhãn (Chương 3).

Phân bố đuôi dài này là lý do đề tài chia tập **theo người bán** thay vì chia ngẫu nhiên: một hệ thống thực tế luôn gặp người
bán mới, và câu hỏi quan trọng là phương pháp suy giảm bao nhiêu với mẫu hóa đơn chưa từng gặp.

## 1.4. Mục tiêu và câu hỏi nghiên cứu

**Mục tiêu tổng quát**: xây dựng hệ thống trích xuất thông tin từ hóa đơn GTGT điện tử dạng PDF số, chạy được trên phần
cứng phổ thông và có giao diện sử dụng; trong quá trình đó so sánh có định lượng các phương pháp truyền thống và AI đầu-cuối
để chọn phương pháp cho hệ thống và chỉ ra đánh đổi giữa chúng.

Các phương pháp được so sánh:

| Mã | Nhóm | Mô tả ngắn |
|---|---|---|
| M1a | Truyền thống – mẫu | Định nghĩa vùng tọa độ cho các mẫu hóa đơn phổ biến |
| M1b | Truyền thống – anchor + regex | Luật chung dựa trên nhãn neo, không phụ thuộc mẫu |
| M2 | AI đầu-cuối trên văn bản | LLM mở cỡ nhỏ (4B, 8B tham số, lượng tử 4 bit) đọc text layer, sinh JSON theo lược đồ; zero-shot và few-shot |
| M4 | Kết hợp | Chạy phương pháp luật và LLM; giữ thông tin chung của luật khi qua ràng buộc kế toán, ngược lại lấy giá trị của LLM cho trường thiếu hoặc vi phạm; dòng hàng lấy từ LLM |

Bốn câu hỏi nghiên cứu:

- **RQ1** – Trên hóa đơn điện tử PDF số, AI đầu-cuối có chính xác hơn phương pháp truyền thống không, và ở nhóm trường nào
  (thông tin chung, tổng tiền hay bảng hàng hóa)?
- **RQ2** – Với hóa đơn của người bán chưa từng gặp khi phát triển, mỗi phương pháp suy giảm bao nhiêu?
- **RQ3** – Đổi lại việc bỏ bước thiết kế luật, AI đầu-cuối tốn thêm gì: độ trễ, bộ nhớ GPU, tỉ lệ ảo giác, tính tất định và
  khả năng truy vết?
- **RQ4** – Phương pháp kết hợp luật + kiểm tra ràng buộc kế toán + LLM có chính xác hơn từng phương pháp đơn lẻ không, và
  với chi phí nào?

## 1.5. Phạm vi và giới hạn

- **PDF số**: đề tài chỉ xử lý hóa đơn có text layer (chiếm gần như toàn bộ dữ liệu; chỉ 2 tài liệu quét bị loại); mọi
  phương pháp đều đọc lớp văn bản, không dùng ảnh trang.
- **Hóa đơn GTGT đầu vào** của một doanh nghiệp; không xét hóa đơn bán hàng, phiếu xuất kho kiêm vận chuyển, tem/vé.
- **Mô hình mở, cỡ nhỏ, không tinh chỉnh (fine-tune)**: mô hình chạy cục bộ qua Ollama, vừa với GPU ≤ 8 GB (thực tế 6 GB),
  không huấn luyện thêm. Một phần lượt chạy được thực hiện trên GPU T4 (16 GB) của Kaggle khi máy cá nhân quá nhiệt; tốc độ
  luôn được báo cáo kèm phần cứng.
- **Nhãn**: nhãn chuẩn gồm 13 hóa đơn có XML và 197 hóa đơn do Claude (Anthropic) gán nháp rồi người thực hiện đề tài duyệt
  lại trên công cụ gán nhãn; Claude chỉ dùng để gán nhãn, không phải phương pháp được đánh giá.
- **Tính đúng đắn nghiên cứu**: luật, prompt và ví dụ few-shot chỉ được xây dựng trên tập phát triển; tập kiểm thử chỉ được
  chạy một lần sau khi đã chốt phương pháp.

## 1.6. Đóng góp của đề tài

1. **Bộ dữ liệu đánh giá** gồm 210 hóa đơn GTGT điện tử PDF số theo TT78 (và mẫu cũ TT32) có nhãn đầy đủ thông tin chung,
   bảng hàng hóa và bảng tổng hợp thuế, chia theo người bán thành tập phát triển, tập kiểm thử người bán đã gặp và tập kiểm
   thử người bán chưa gặp; kèm bộ quy ước gán nhãn và độ đo chất lượng nhãn.
2. **Khung đánh giá thống nhất** cho mọi phương pháp: một lược đồ đầu ra chung bám XML TT78, chuẩn hóa giá trị dùng chung, độ
   đo theo trường, ghép dòng bảng bằng thuật toán Hungarian [44], ANLS cho tên và địa chỉ [45], tỉ lệ qua ràng buộc
   kế toán và tỉ lệ ảo giác.
3. **So sánh định lượng** phương pháp truyền thống và AI đầu-cuối trên cả độ chính xác lẫn chi phí phần cứng phổ thông, đặc
   biệt với người bán chưa từng gặp.
4. **Phương pháp kết hợp** dùng ràng buộc kế toán làm "trọng tài" giữa kết quả của luật và của mô hình ngôn ngữ, và một ứng
   dụng web cho phép tải PDF lên, xem kết quả trích xuất cùng các cảnh báo ràng buộc.

## 1.7. Cấu trúc báo cáo

- **Chương 1** giới thiệu bối cảnh, bài toán, mục tiêu, câu hỏi nghiên cứu và phạm vi.
- **Chương 2** trình bày cơ sở lý thuyết (cấu trúc PDF, trích xuất thông tin dựa trên luật, mô hình hiểu tài liệu, LLM
  và sinh đầu ra có cấu trúc) cùng các nghiên cứu liên quan, từ đó chỉ ra khoảng trống nghiên cứu.
- **Chương 3** mô tả dữ liệu, quy trình tiền xử lý, gán nhãn, chia tập và bốn phương pháp M1a, M1b, M2, M4.
- **Chương 4** trình bày thiết lập thực nghiệm, độ đo, kết quả theo từng câu hỏi nghiên cứu và phân tích lỗi.
- **Chương 5** giới thiệu hệ thống minh họa.
- **Chương 6** kết luận và nêu hướng phát triển.
