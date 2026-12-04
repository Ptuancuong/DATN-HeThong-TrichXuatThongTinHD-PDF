<!--
Bản nháp Chương 2. Trích dẫn [n] theo thesis/tai_lieu_tham_khao.md. Con số của các công trình liên quan lấy từ tóm tắt
(abstract) do agent researcher kiểm chứng; số liệu của bộ dữ liệu đề tài lấy từ invoice-extraction/reports/ (do script sinh).
Mục đánh dấu CẦN KIỂM: đối chiếu bản gốc trước khi nộp.
-->

# CHƯƠNG 2. CƠ SỞ LÝ THUYẾT VÀ NGHIÊN CỨU LIÊN QUAN

Chương này trình bày các kiến thức nền cần cho bài toán: đặc điểm của hóa đơn GTGT điện tử Việt Nam (mục 2.1) và của tệp PDF
số (mục 2.2); ba thế hệ phương pháp trích xuất thông tin từ tài liệu — dựa trên luật và mẫu (mục 2.3), học máy hiểu tài liệu
(mục 2.4), mô hình ngôn ngữ lớn (mục 2.5); các bộ dữ liệu và độ đo chuẩn (mục 2.6). Mục 2.7 tổng
hợp khoảng trống nghiên cứu mà đề tài hướng tới.

## 2.1. Hóa đơn GTGT điện tử theo quy định Việt Nam

### 2.1.1. Nội dung bắt buộc

Theo Nghị định 123/2020/NĐ-CP [1] và Thông tư 78/2021/TT-BTC [2], một hóa đơn GTGT điện tử gồm các nhóm nội dung chính:

- **Định danh hóa đơn**: ký hiệu mẫu số, ký hiệu hóa đơn, số hóa đơn, ngày lập; với hóa đơn có mã thì có thêm mã của cơ quan
  thuế.
- **Người bán và người mua**: tên, địa chỉ, mã số thuế (MST). MST doanh nghiệp gồm 10 chữ số, đơn vị phụ thuộc (chi nhánh) có
  thêm 3 chữ số sau dấu gạch ngang (ví dụ `0313168515-003`); chữ số thứ 10 là chữ số kiểm tra.
- **Hàng hóa, dịch vụ**: số thứ tự, tên, đơn vị tính, số lượng, đơn giá, thành tiền, thuế suất; các dòng chiết khấu thương
  mại, hàng khuyến mại hoặc ghi chú.
- **Tổng hợp**: tổng tiền chưa thuế, tiền thuế GTGT theo từng thuế suất, tổng tiền thanh toán (bằng số và bằng chữ).
- **Chữ ký số** của người bán (và của cơ quan thuế với hóa đơn có mã).

Thuế suất GTGT phổ biến là 0%, 5%, 10%, cùng các trường hợp không chịu thuế (KCT) và không kê khai, tính nộp thuế (KKKNT).
Từ năm 2022, Quốc hội nhiều lần ban hành nghị quyết giảm thuế suất 10% xuống 8% cho một số nhóm hàng hóa, dịch vụ (Nghị quyết
43/2022/QH15 đến Nghị quyết 204/2025/QH15, áp dụng đến hết năm 2026) [7]. Vì vậy cùng một người bán có thể xuất hóa đơn 8% và
10% ở các thời điểm khác nhau, thậm chí trên cùng một hóa đơn — một nguồn biến thiên mà hệ thống trích xuất phải xử lý đúng.

### 2.1.2. Ký hiệu hóa đơn

Ký hiệu hóa đơn theo TT78 gồm một chữ số chỉ loại hóa đơn (1 = hóa đơn GTGT) và sáu ký tự: chữ **C** (có mã của cơ quan thuế)
hoặc **K** (không có mã), hai chữ số cuối của năm lập, một chữ cái chỉ loại hóa đơn điện tử (ví dụ **T** – doanh nghiệp đăng ký
sử dụng với cơ quan thuế, **M** – khởi tạo từ máy tính tiền) và hai chữ cái do người bán tự đặt. Ví dụ `1C24TVV` là hóa đơn
GTGT có mã, lập năm 2024, loại T. Mẫu cũ theo Thông tư 32/2011/TT-BTC dùng ký hiệu mẫu số dạng `01GTKT0/001` và ký hiệu dạng
`AA/22E`. Cấu trúc chặt chẽ này cho phép kiểm tra tính hợp lệ của giá trị trích xuất (ví dụ ký hiệu phải đúng 6 ký tự theo mẫu
`[CK]\d{2}[A-Z]{3}`). <!-- CẦN KIỂM danh sách chữ cái loại HĐ (T, D, L, M, N, B, G, H) với Điều 4 TT78 -->

### 2.1.3. Dữ liệu XML và bản thể hiện PDF

Hóa đơn điện tử về bản chất là một tệp XML theo định dạng do Tổng cục Thuế quy định tại Quyết định 1450/QĐ-TCT [6]: phần
`TTChung` (thông tin chung), `NDHDon` gồm `NBan` (người bán), `NMua` (người mua), `DSHHDVu` (danh sách hàng hóa, dịch vụ) và
`TToan` (thanh toán, gồm bảng tổng hợp thuế suất), cùng phần chữ ký số. Lược đồ đầu ra `Invoice` của đề tài được thiết kế bám
sát cấu trúc này để nhãn sinh từ XML và kết quả của mọi phương pháp có cùng định dạng.

Bản PDF chỉ là **bản thể hiện** của XML: mỗi nhà cung cấp dịch vụ hóa đơn tự thiết kế giao diện, không có chuẩn chung về bố cục.
Trong bộ dữ liệu của đề tài có khoảng 30 nền tảng phát hành (MISA, Thái Sơn, BKAV, Viettel, M-Invoice, VNPT…), cùng nhiều
doanh nghiệp bán lẻ tự vận hành cổng hóa đơn với mẫu riêng (reports/eda.md). Sự đa dạng bố cục này là thách thức trung tâm của
bài toán.

## 2.2. Tệp PDF số và lớp văn bản

PDF mô tả trang bằng các lệnh vẽ trong *content stream*: đặt phông, di chuyển tới tọa độ, vẽ chuỗi glyph, vẽ đường kẻ và hình
ảnh. Với PDF **số** (sinh từ phần mềm), mỗi glyph gắn với mã ký tự Unicode nên có thể trích ra văn bản kèm tọa độ khung bao
(bounding box) của từng từ — gọi là *lớp văn bản* (text layer). Thư viện PyMuPDF cung cấp văn bản theo khối và theo từ kèm tọa
độ; đề tài dùng nó cho mọi bước đọc PDF.

Lớp văn bản không đồng nghĩa với văn bản "sạch". Thứ tự lệnh vẽ do phần mềm tạo hóa đơn quyết định nên thứ tự chữ trích ra có
thể khác thứ tự đọc: nhãn và giá trị bị tách xa, hai cột bị trộn, bảng hàng bị xé theo cột. Ngoài ra còn các lỗi mã hóa thường
gặp: chữ số MST được vẽ từng ô nên bị tách bởi khoảng trắng ("0 1 0 2 7 7 5 2 4 6"), chữ tiếng Việt ở dạng tổ hợp (NFD) thay
vì dựng sẵn (NFC), ký tự gạch nối mềm, khoảng trắng không ngắt. Trong dữ liệu của đề tài, MST bị tách chữ số xuất hiện ở 123
hóa đơn, chữ NFD ở 44 hóa đơn, gạch nối mềm ở 26 hóa đơn (reports/preprocessing.md) — đây là lý do mọi phương pháp và mọi phép
so sánh với nhãn đều phải đi qua cùng một bước chuẩn hóa (Chương 3).

Khi không có lớp văn bản (tài liệu quét, ảnh chụp), cần nhận dạng ký tự quang học (OCR) trước — đây là trọng tâm của phần lớn
nghiên cứu về hóa đơn bán lẻ [9], [10], [16], nhưng nằm ngoài phạm vi chính của đề tài.

## 2.3. Trích xuất dựa trên luật và mẫu

### 2.3.1. Trích xuất theo mẫu ("cắt và gán khung")

Cách tiếp cận lâu đời nhất là định nghĩa cho mỗi bố cục một **mẫu** (template): tập vùng tọa độ hoặc quan hệ không gian, mỗi
vùng ứng với một trường. Khi có tài liệu mới, hệ thống nhận diện mẫu (qua từ khóa, logo, tên nhà cung cấp) rồi đọc văn bản trong
từng vùng. Thư viện mã nguồn mở invoice2data [43] là ví dụ điển hình: mỗi nhà cung cấp có một tệp mẫu YAML gồm từ khóa nhận
diện và biểu thức chính quy cho từng trường. Hệ thống Intellix [40] tiến thêm một bước, cho người dùng gán nhãn vài tài liệu để
hệ thống tự học mẫu thay vì viết tay.

Ưu điểm của trích xuất theo mẫu là độ chính xác rất cao trên mẫu đã định nghĩa, tốc độ tính bằng mili giây, kết quả tất định và
truy vết được (biết chính xác giá trị lấy từ vùng nào). Nhược điểm là chi phí tăng tuyến tính theo số mẫu và **không hoạt động
với mẫu chưa định nghĩa** — điều kiện thường gặp với hóa đơn đầu vào có phân bố người bán đuôi dài.

### 2.3.2. Trích xuất dựa trên nhãn neo và biểu thức chính quy

Thay vì mẫu theo tọa độ, có thể viết **luật chung** dựa trên tri thức miền: giá trị thường đứng ngay sau nhãn neo ("Mã số thuế:",
"Tổng tiền thanh toán:", "Ký hiệu (Serial):") và có định dạng xác định (MST 10 hoặc 13 chữ số, ngày dạng "ngày … tháng … năm …",
số tiền dạng "1.024.873"). Luật chung không phụ thuộc mẫu nên có thể dùng cho người bán mới, nhưng phải bao quát rất nhiều biến
thể nhãn (song ngữ, viết tắt, lỗi chính tả), cách xuống dòng và thứ tự chữ trong lớp văn bản. Hóa đơn GTGT có lợi thế là các trường
tiền tuân theo ràng buộc số học (tổng thanh toán = tiền chưa thuế + tiền thuế), cho phép chọn bộ ba giá trị nhất quán thay vì tin
vào một nhãn neo duy nhất.

## 2.4. Học máy cho hiểu tài liệu

Thế hệ thứ hai học quy tắc từ dữ liệu có nhãn. CloudScan [41] huấn luyện mạng hồi quy trên 326.471 hóa đơn để trích 8 trường mà
không cần cấu hình theo mẫu; đáng chú ý, F1 trung bình giảm từ 0,891 trên bố cục đã gặp xuống 0,840 trên bố cục chưa gặp — một
trong những bằng chứng sớm về khoảng cách tổng quát hóa giữa mẫu đã biết và mẫu mới. Majumder và cộng sự [42] sinh ứng viên theo
kiểu trường (ngày, số tiền…) rồi học biểu diễn từ ngữ cảnh lân cận, cho thấy khả năng tổng quát sang mẫu chưa gặp trên hai miền
tài liệu. Chargrid [24] biểu diễn trang thành lưới ký tự hai chiều và dùng mạng tích chập, áp dụng cho trích xuất hóa đơn.

Bước ngoặt tiếp theo là **mô hình tiền huấn luyện kết hợp văn bản và bố cục**. LayoutLM [17] bổ sung tọa độ 2D của từng từ vào
BERT, nâng kết quả hiểu biểu mẫu (FUNSD) từ 70,72 lên 79,27 và hiểu biên lai (SROIE) từ 94,02 lên 95,24. LayoutLMv2 [18] thêm
đặc trưng ảnh và cơ chế chú ý theo không gian (SROIE 97,81; CORD 96,01; FUNSD 84,20); LayoutLMv3 [19] thống nhất việc che văn
bản và che ảnh khi tiền huấn luyện; LayoutXLM [20] mở rộng sang đa ngôn ngữ (bộ XFUND 7 ngôn ngữ, không có tiếng Việt). Hướng
**không dùng OCR** như Donut [21] và Pix2Struct [22] đọc thẳng ảnh và sinh chuỗi có cấu trúc. DocLLM [23] đưa thông tin bố cục
(khung bao) vào mô hình ngôn ngữ sinh mà không cần bộ mã hóa ảnh.

Điểm chung của nhóm phương pháp này là cần **tinh chỉnh trên dữ liệu có nhãn của miền đích** (hàng trăm đến hàng nghìn tài liệu)
để đạt kết quả cao. Với 210 hóa đơn có nhãn, phần lớn dành cho đánh giá, và phần cứng 6–8 GB VRAM, đề tài không chọn hướng tinh
chỉnh; LayoutXLM/Donut được nêu như hướng phát triển (Chương 6).

## 2.5. Mô hình ngôn ngữ lớn cho trích xuất có cấu trúc

### 2.5.1. LLM và học trong ngữ cảnh

Mô hình ngôn ngữ lớn (LLM) dạng Transformer giải mã được huấn luyện trên lượng văn bản rất lớn rồi tinh chỉnh theo chỉ dẫn, có
khả năng làm tác vụ mới chỉ từ mô tả bằng ngôn ngữ tự nhiên (**zero-shot**) hoặc từ vài ví dụ đầu vào – đầu ra đặt trong prompt
(**few-shot**, học trong ngữ cảnh), không cập nhật trọng số. Với trích xuất thông tin, điều này nghĩa là có thể thay luật viết tay
bằng một bản mô tả nhiệm vụ và lược đồ đầu ra.

Họ mô hình Qwen3 [25] gồm các cỡ từ 0,6B đến 235B tham số, hỗ trợ 119 ngôn ngữ và phương ngữ, có hai chế độ: *suy nghĩ*
(sinh chuỗi lập luận trước khi trả lời) và *không suy nghĩ*. Bản Qwen3-4B-Instruct-2507 [28] (4,0B tham số) chỉ có chế độ không
suy nghĩ, ngữ cảnh 262.144 token. Đề tài dùng bản này và Qwen3-8B làm hai cỡ của phương pháp M2; bản 4B cũng là thành phần
LLM của phương pháp kết hợp M4.

### 2.5.2. Hướng đọc ảnh tài liệu (ngoài phạm vi đề tài)

Song song với LLM đọc văn bản, mô hình thị giác – ngôn ngữ (VLM) như Qwen2.5-VL [26] và Qwen3-VL [27] đọc trực tiếp ảnh trang
tài liệu; hướng này cần thiết khi tài liệu là bản quét hoặc ảnh chụp, không có lớp văn bản. Với hóa đơn điện tử PDF số — đối tượng
của đề tài — lớp văn bản đã có sẵn và chính xác, nên mọi phương pháp của đề tài đều làm việc trên lớp văn bản, không dùng ảnh trang.

### 2.5.3. LLM cho trích xuất thông tin tài liệu

LMDX [29] đưa văn bản OCR kèm tọa độ vào LLM (PaLM 2, Gemini) để vừa trích xuất vừa định vị giá trị, đánh giá trên VRDU và CORD.
BLOCKIE [30] chia tài liệu thành các khối ngữ nghĩa độc lập rồi xử lý bằng LLM, vượt các phương pháp tốt nhất 1–3 điểm F1 và xử
lý được định dạng chưa gặp. Gần nhất với đề tài, Berghaus và cộng sự [31] so sánh tám LLM đa phương thức (GPT-5, Gemini 2.5,
Gemma 3) trên ba bộ hóa đơn công khai ở chế độ zero-shot và kết luận xử lý trực tiếp ảnh nhìn chung tốt hơn chuyển tài liệu sang
văn bản trước — nhưng các mô hình được đánh giá là mô hình lớn chạy trên đám mây, không phải mô hình nhỏ chạy cục bộ.

### 2.5.4. Sinh đầu ra có cấu trúc

Để dùng được trong hệ thống, đầu ra của LLM phải đúng định dạng (JSON hợp lệ, đúng tên trường, đúng kiểu). Kỹ thuật **giải mã có
ràng buộc** (constrained decoding) giới hạn tập token được sinh ở mỗi bước sao cho chuỗi luôn khớp một biểu thức chính quy hoặc
văn phạm phi ngữ cảnh; Willard và Louf [32] mô tả việc này như chuyển trạng thái trên máy hữu hạn với chi phí phụ thấp.
JSONSchemaBench [33] đánh giá sáu framework sinh theo JSON schema (Guidance, Outlines, llama.cpp, XGrammar, OpenAI, Gemini) về hiệu
quả, độ phủ và chất lượng. Ollama — nền tảng chạy mô hình cục bộ mà đề tài sử dụng — cho phép truyền JSON schema qua tham số
`format` để ép cấu trúc đầu ra [35]. Mặt trái là ép định dạng có thể làm giảm chất lượng suy luận, và ràng buộc càng chặt thì
mức giảm càng lớn [34]; đây là một đánh đổi cần lưu ý khi diễn giải kết quả.

### 2.5.5. Lượng tử hóa và chạy mô hình cục bộ

Để mô hình hàng tỷ tham số vừa bộ nhớ GPU phổ thông, trọng số được **lượng tử hóa** xuống 4–8 bit. GPTQ [36] cho thấy lượng tử
hóa sau huấn luyện xuống 3–4 bit gần như không làm giảm độ chính xác. Định dạng GGUF của llama.cpp [37] — được Ollama sử dụng —
có các kiểu lượng tử "K-quant" như Q4_K_M, dùng độ chính xác khác nhau cho từng nhóm trọng số. Nhờ vậy một mô hình 4B ở Q4_K_M
chỉ chiếm khoảng 2,5 GB, chạy được hoàn toàn trên GPU 6 GB; mô hình 8B (khoảng 5 GB) thì phải chia một phần sang CPU, làm chậm
đáng kể — một yếu tố chi phí phần cứng mà RQ3 cần đo.

### 2.5.6. Ảo giác trong trích xuất

"Ảo giác" (hallucination) là hiện tượng mô hình sinh nội dung trôi chảy nhưng không đúng hoặc không có căn cứ trong đầu vào [38].
Trong trích xuất, ảo giác thể hiện qua giá trị không xuất hiện trên tài liệu: tự tính lại tổng tiền thay vì chép số in, bịa MST,
"sửa" tên công ty. Barrow và cộng sự [39] cho thấy thông tin trích bởi LLM không đảm bảo bám nguồn và đề xuất đối chiếu từng giá
trị với bằng chứng trong tài liệu, giảm ảo giác tới 85%. Đề tài áp dụng ý tưởng tương tự ở dạng độ đo: tỉ lệ giá trị dự đoán
không tìm thấy trong lớp văn bản (Chương 3). Ngược lại, phương pháp luật không thể "bịa" giá trị nằm ngoài văn bản, nhưng có thể
gán nhầm giá trị đúng vào sai trường.

## 2.6. Bộ dữ liệu và độ đo chuẩn

### 2.6.1. Bộ dữ liệu

| Bộ dữ liệu | Năm | Loại tài liệu | Quy mô | Ghi chú |
|---|---|---|---|---|
| SROIE [9] | 2019 | Biên lai quét | 1.000 ảnh | 4 trường: công ty, ngày, địa chỉ, tổng tiền |
| CORD [10] | 2019 | Biên lai (Indonesia) | 1.000 mẫu | Nhãn nhiều cấp, gồm dòng hàng |
| FUNSD [11] | 2019 | Biểu mẫu quét | 199 tài liệu | Cặp khóa – giá trị |
| DocVQA [12] | 2021 | Ảnh tài liệu | > 12.000 ảnh, 50.000 câu hỏi | Độ đo ANLS |
| Kleister [13] | 2021 | Tài liệu dài (NDA, báo cáo tài chính) | 540 + 2.788 tài liệu | Bố cục phức tạp |
| DocILE [14] | 2023 | Hóa đơn và chứng từ kinh doanh | ~6.700 tài liệu có nhãn | Chia zero-/few-/many-shot theo bố cục |
| VRDU [15] | 2023 | Tài liệu nhiều bố cục | 2 bộ | Đánh giá tổng quát sang mẫu mới |
| MC-OCR [16] | 2021 | Biên lai Việt Nam chụp điện thoại | 2.436 ảnh | Chất lượng ảnh + trích xuất |

Hai điểm đáng chú ý. Thứ nhất, các bộ dữ liệu phổ biến chủ yếu là **ảnh** quét hoặc chụp, và với Việt Nam là **biên lai bán lẻ**
[16], [46], [48] — không phải hóa đơn GTGT điện tử PDF số. Thứ hai, các benchmark gần đây đã đưa **khả năng tổng quát sang bố cục
chưa gặp** thành tiêu chí trung tâm: DocILE [14] chia tập kiểm thử thành 25% bố cục chưa gặp, 25% ít gặp và 50% đã gặp nhiều; VRDU
[15] kết luận tổng quát hóa sang mẫu mới là khó khăn chính và mô hình yếu nhất ở các trường phân cấp như dòng hàng. Cách chia tập
theo người bán của đề tài (seen/unseen) đi theo hướng này.

### 2.6.2. Độ đo

**Khớp chính xác sau chuẩn hóa.** Với trường có định dạng xác định (MST, số hóa đơn, ngày, số tiền, ký hiệu), giá trị dự đoán
đúng khi trùng nhãn sau chuẩn hóa (bỏ khoảng trắng thừa, NFC, đưa số tiền về số, ngày về ISO). Từ đó tính precision, recall và
F1 theo trường: dự đoán có giá trị mà sai được tính đồng thời là một dương tính giả và một âm tính giả.

**ANLS** (Average Normalized Levenshtein Similarity) [45], [12] dùng cho trường văn bản tự do (tên, địa chỉ), chấp nhận sai khác
nhỏ:

$$ s(g, p) = \begin{cases} 1 - \mathrm{NL}(g, p) & \text{nếu } \mathrm{NL}(g, p) < \tau \\ 0 & \text{ngược lại} \end{cases},
\qquad \mathrm{ANLS} = \frac{1}{N}\sum_{i=1}^{N} s(g_i, p_i) $$

trong đó $\mathrm{NL}$ là khoảng cách Levenshtein chuẩn hóa theo độ dài chuỗi dài hơn và $\tau = 0{,}5$.

**Ghép dòng bảng bằng thuật toán Hungarian.** Để chấm bảng hàng hóa khi số dòng dự đoán khác số dòng nhãn hoặc thứ tự bị đảo,
cần ghép mỗi dòng dự đoán với nhiều nhất một dòng nhãn sao cho tổng độ giống lớn nhất — bài toán gán, giải tối ưu bằng thuật toán
Hungarian [44] (các cài đặt hiện đại chạy trong thời gian $O(n^3)$; đề tài tự cài đặt, kiểm chứng bằng vét cạn trên ma trận nhỏ). Sau khi ghép, tính *row-F1* (dòng đúng mọi cột) và *cell-F1* (từng ô). DocILE [14] dùng
cách ghép cực đại tương tự cho tác vụ nhận dạng dòng hàng.

**Độ đo cấp tài liệu và độ tin cậy.** Bên cạnh độ đo theo trường, đề tài đo tỉ lệ hóa đơn đúng toàn bộ trường quan trọng (thước đo
gần với nhu cầu hạch toán), tỉ lệ kết quả qua ràng buộc kế toán và tỉ lệ ảo giác (mục 2.5.6), cùng chi phí: thời gian mỗi hóa đơn
(p50, p95), bộ nhớ GPU, phần cứng.

## 2.7. Khoảng trống nghiên cứu

Từ các công trình trên, có thể rút ra năm khoảng trống mà đề tài hướng tới:

1. **Dữ liệu Việt Nam.** Dữ liệu công khai về tài liệu tài chính tiếng Việt chủ yếu là biên lai chụp ảnh [16] hoặc tập tổng hợp
   trong miền hẹp [47]; khảo sát gần đây về phân tích tài liệu tiếng Việt cũng chỉ ra sự thiếu hụt dữ liệu có chú thích [48].
   Chưa có bộ đánh giá công khai cho hóa đơn GTGT điện tử PDF số theo TT78, dù quy mô hóa đơn điện tử đã vượt 17,5 tỷ [8].
2. **PDF số.** Các benchmark quốc tế [9], [10], [14], [15] tập trung vào ảnh; với PDF có lớp văn bản sạch, câu hỏi "luật hay mô
   hình" có câu trả lời khác hẳn vì không còn lỗi OCR — nhưng ít được nghiên cứu trực tiếp.
3. **Mẫu chưa gặp.** CloudScan [41], DocILE [14] và VRDU [15] đều cho thấy hiệu năng giảm khi gặp bố cục mới, đặc biệt ở dòng hàng.
   Chưa có đánh giá tương ứng trên hóa đơn Việt Nam so sánh phương pháp luật với LLM nhỏ.
4. **Chi phí phần cứng phổ thông.** Các so sánh LLM trên hóa đơn [29], [31] dùng mô hình lớn trên đám mây. Thiếu đánh giá mô
   hình mở lượng tử hóa chạy trên GPU ≤ 8 GB, không tinh chỉnh — điều kiện thực tế của doanh nghiệp vừa và nhỏ và của dữ liệu kế
   toán không muốn đưa ra ngoài.
5. **Độ tin cậy.** Ép cấu trúc có thể giảm chất lượng suy luận [34], LLM có thể sinh giá trị không bám nguồn [38], [39], trong khi
   hóa đơn GTGT có sẵn ràng buộc kế toán để kiểm tra chéo. Kết hợp luật, ràng buộc kế toán và LLM (M4) là hướng đóng
   góp tự nhiên.

## 2.8. Tóm tắt chương

Hóa đơn GTGT điện tử Việt Nam có nội dung chuẩn hóa theo quy định và dữ liệu gốc XML, nhưng bản PDF mà doanh nghiệp nhận được lại
đa dạng về bố cục. Phương pháp luật và mẫu chính xác, nhanh, truy vết được nhưng kém với mẫu mới; học máy hiểu tài liệu cần dữ
liệu tinh chỉnh; LLM hứa hẹn tổng quát hóa tốt mà không cần huấn luyện nhưng tốn tài nguyên và có nguy cơ ảo giác. Đề tài so
sánh trực tiếp các hướng này trên dữ liệu hóa đơn thật, với chia tập theo người bán, phần cứng phổ thông và độ đo cả độ chính xác
lẫn chi phí — trình bày ở Chương 3 (dữ liệu và phương pháp) và Chương 4 (thực nghiệm).
