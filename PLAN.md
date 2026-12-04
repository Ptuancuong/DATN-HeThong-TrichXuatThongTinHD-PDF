> Plan chốt ngày 2026-10-17. Số liệu dữ liệu mới nhất xem `invoice-extraction/reports/eda.md`.
>
> **Cập nhật 2026-12-03:** tên đề tài là **"Xây dựng hệ thống trích xuất thông tin hóa đơn PDF"**, gồm
> **4 phương pháp: M1a, M1b, M2, M4**, đều làm việc trên text layer của PDF số.

# Plan đồ án: Hệ thống trích xuất thông tin hóa đơn GTGT điện tử (PDF-based) — So sánh phương pháp truyền thống và AI end-to-end

## Context

- Đề tài tốt nghiệp ngành AI. Dữ liệu GV cấp: `Hoadondauvaocac nam/` — hóa đơn đầu vào GTGT 2022–2026 của 1 công ty (người mua cố định: CÔNG TY TNHH TIN HỌC NHẤT NAM, MST 0102775246).
- Khảo sát dữ liệu: 456 PDF (442 unique, 14 trùng); **452/456 là PDF số có text layer**, chỉ 2 file scan; 330 file 1 trang / 118 file 2 trang / 6 file 3 trang; >30 PDF generator, ≥8 nhà cung cấp HĐĐT (FPT, MISA, BKAV, Viettel, EasyInvoice, VNPT…); ~116 người bán, 61 người bán chỉ có 1 hóa đơn (long-tail); ~15 file ZIP/XML theo chuẩn TT78 (`HDon/NBan/NMua/DSHHDVu/TToan`) = ground truth sẵn; vài file không phải hóa đơn (sao kê ngân hàng mã hóa, vận đơn).
- Chốt với người dùng: **PDF-based**, độ phức tạp vừa phải; **< 3 tháng**; **laptop GPU ≤ 8GB** (Colab/Kaggle dự phòng); XML từ cổng thuế: **chưa biết, sẽ hỏi GV**.
- Yêu cầu của GV: so sánh PP truyền thống ("cắt và gán frame") vs AI end-to-end (bỏ bớt 1 giai đoạn — nhưng đổi lại gì?); đánh giá bằng số đo (accuracy + performance device), không cảm tính; nhiều kịch bản, đặc biệt **hóa đơn mới chưa từng xuất hiện**; chỉ ra research gap và trade-off.

## Câu hỏi nghiên cứu

- **RQ1**: Trên HĐĐT dạng PDF số, AI end-to-end có chính xác hơn PP truyền thống không — ở trường nào (header vs bảng hàng hóa)?
- **RQ2**: Với hóa đơn có mẫu/người bán chưa từng gặp, mỗi PP suy giảm bao nhiêu?
- **RQ3**: Đổi lại việc bỏ bước "cắt & gán frame", AI end-to-end tốn gì (độ trễ, VRAM/RAM, hallucination, tính tất định, khả năng truy vết)?
- **RQ4**: Kết hợp (hybrid) rule + kiểm tra ràng buộc kế toán + LLM fallback có cho trade-off tốt nhất không?
- **Gap**: nghiên cứu VN chủ yếu về ảnh hóa đơn bán lẻ chụp (MC-OCR 2021, SROIE/CORD quốc tế); thiếu benchmark trên **HĐĐT GTGT PDF số theo TT78**, có đánh giá **seen/unseen template** và **chi phí phần cứng phổ thông (≤8GB VRAM)**.

## Schema đầu ra (bám XML TT78 — dùng chung cho mọi PP)

- Header: ký hiệu mẫu số, ký hiệu HĐ, số HĐ, ngày lập, tên/MST/địa chỉ người bán, tên/MST người mua, hình thức TT, tổng tiền trước thuế, tiền thuế, tổng thanh toán, thuế suất.
- Bảng hàng hóa: STT, tên hàng, ĐVT, số lượng, đơn giá, thành tiền, thuế suất.
- Định nghĩa bằng Pydantic → dùng làm JSON schema ép output cho LLM.

## Các phương pháp so sánh

| Mã      | Nhóm                                        | Mô tả                                                                                                                                                                    | Ưu tiên                  |
| ------- | ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------ |
| M1a     | Truyền thống – template ("cắt & gán frame") | PyMuPDF lấy text+bbox; mỗi layout phổ biến (~8–10 mẫu) có file YAML định nghĩa vùng tọa độ cho từng trường; nhận diện mẫu qua từ khóa/nhà cung cấp                       | P1                       |
| M1b     | Truyền thống – anchor + regex               | Luật chung không phụ thuộc mẫu: tìm nhãn ("Mã số thuế", "Tổng tiền thanh toán"…) → lấy giá trị theo vị trí tương đối; pdfplumber cho bảng                                | P1                       |
| M2      | AI end-to-end (text)                        | Text layer → LLM local (Ollama, Qwen ~3–4B và ~7–8B bản Q4) → JSON theo schema; zero-shot vs few-shot                                                                    | P1                       |
| M4      | Hybrid (đóng góp đề xuất)                   | Chạy M1 → kiểm tra ràng buộc (Σ thành tiền = tiền trước thuế; thuế = thuế suất × tiền; tổng = trước thuế + thuế; checksum MST; ngày hợp lệ) → trường nào fail thì gọi M2 | P1 (từ 03/12)            |

Chọn model cụ thể mới nhất vừa 8GB VRAM tại thời điểm làm; model lớn hơn chạy trên Colab/Kaggle làm tham chiếu. API cloud (Gemini/GPT) chỉ dùng nếu GV cho phép gửi dữ liệu thật lên cloud.

## Dữ liệu & gán nhãn

1. Tiền xử lý: dedup theo MD5, loại tài liệu không phải hóa đơn (sao kê, vận đơn), giải nén ZIP lấy cặp PDF+XML, chuẩn hóa Unicode NFC/nbsp.
2. Ground truth:
   - Nếu lấy được XML từ cổng hoadondientu.gdt.gov.vn → parse XML làm nhãn cho toàn bộ (gần như không gán tay).
   - Nếu không: **bán tự động** — chạy M1b + M2 pre-label; trường nào 2 PP khớp nhau và qua ràng buộc số học → chấp nhận; còn lại sửa tay (JSON + script review đơn giản). 15 cặp XML sẵn có dùng để kiểm chứng chất lượng nhãn. Bảng hàng hóa chỉ gán đầy đủ cho tập test.
3. Chia tập **theo người bán** (không chia ngẫu nhiên): `dev` (viết luật/template, chọn few-shot), `test_seen` (người bán đã có trong dev), `test_unseen` (người bán chưa từng gặp, gồm phần lớn 61 người bán xuất hiện 1 lần); thêm `test_unseen_provider` (leave-one-provider-out) nếu đủ mẫu.

## Kịch bản đánh giá

Seen seller · unseen seller cùng nhà cung cấp · unseen nhà cung cấp · nhiều trang (bảng tràn trang) · nhiều thuế suất/KCT/8% giảm thuế · HĐ điều chỉnh/thay thế, chiết khấu, số âm · nhãn song ngữ/biến thể nhãn · lỗi text layer (ký tự tách rời, nbsp) · tài liệu không phải hóa đơn (phải từ chối). Gắn tag kịch bản cho từng hóa đơn để báo cáo kết quả theo nhóm.

## Độ đo

- **Accuracy**: exact match sau chuẩn hóa (MST, số HĐ, ngày, số tiền); ANLS/similarity cho tên & địa chỉ; P/R/F1 theo trường; tỉ lệ hóa đơn đúng toàn bộ trường quan trọng; bảng hàng: ghép dòng bằng Hungarian → row-F1 & cell accuracy; **tỉ lệ hallucination** (giá trị dự đoán không xuất hiện trong text gốc); tỉ lệ qua ràng buộc số học.
- **Performance device**: thời gian/hóa đơn (p50/p95), throughput, peak RAM/VRAM, thời gian nạp model, dung lượng model, CPU-only vs GPU; công sức thêm 1 mẫu mới (M1a).
- Trình bày: bảng theo PP × kịch bản, biểu đồ Pareto accuracy–latency, phân tích lỗi định tính.

## Cấu trúc code (Python)

```
invoice-extraction/
  data/            raw (trỏ tới Hoadondauvaocac nam), processed/, labels/, splits/
  src/ingest/      dedup, phân loại, extract text+bbox (PyMuPDF), parse XML TT78
  src/schema.py    Pydantic schema + chuẩn hóa giá trị
  src/methods/     template_based/ (YAML), anchor_regex/, llm_text/, hybrid/
  src/validation/  ràng buộc kế toán, checksum MST
  src/eval/        metrics, runner theo split/kịch bản, benchmark hiệu năng
  app/             Streamlit demo: upload PDF → chọn PP → JSON + highlight bbox + xuất Excel bảng kê
  notebooks/       EDA, phân tích kết quả
```

Thư viện: PyMuPDF, pdfplumber, pydantic, rapidfuzz, scipy, pandas, ollama, streamlit, openpyxl.

## Lộ trình ~11–12 tuần (17/10/2026 → giữa 1/2027)

| Tuần  | Việc                                                                                                                                    |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------- |
| 1     | Gửi GV hướng đề tài + RQ + kịch bản để chốt; hỏi XML cổng thuế & quyền dùng API cloud; đọc tài liệu liên quan; setup môi trường, Ollama |
| 2     | Ingest + EDA (thống kê nhà cung cấp, người bán, số trang, thuế suất); schema Pydantic; parse 15 XML                                     |
| 3     | Gán nhãn (XML hoặc bán tự động); chia split theo người bán; viết Chương 1–2 song song                                                   |
| 4–5   | M1b anchor+regex, M1a template cho ~8–10 mẫu phổ biến; chuẩn hóa giá trị                                                                |
| 5–6   | M2 LLM-text (2 kích cỡ model, zero/few-shot)                                                                                            |
| 7     | Framework đánh giá + benchmark hiệu năng; chạy toàn bộ PP × kịch bản                                                                    |
| 8     | M4 hybrid + validation; phân tích lỗi, hallucination, trade-off                                                                         |
| 9     | M1a template; demo Streamlit                                                                                                            |
| 10–11 | Viết Chương 3–6, hoàn thiện bảng biểu                                                                                                   |
| 12    | Dự phòng, slide, tập bảo vệ                                                                                                             |

Mốc an toàn: hết tuần 7 phải có kết quả M1 vs M2 trên seen/unseen — đủ trả lời RQ1–RQ3 dù M4 chưa xong (đã đạt 26/11).

## Khung báo cáo

1. Tổng quan (HĐĐT VN – NĐ 123/2020, TT 78/2021; bài toán; mục tiêu; phạm vi PDF số)
2. Cơ sở lý thuyết & nghiên cứu liên quan (cấu trúc PDF, rule-based IE, LayoutLM/Donut, LLM structured extraction, SROIE/CORD/MC-OCR; gap)
3. Dữ liệu & phương pháp (dataset, gán nhãn, schema, M1a, M1b, M2, M4)
4. Thực nghiệm & đánh giá (setup phần cứng, độ đo, kết quả theo kịch bản, trade-off, phân tích lỗi)
5. Hệ thống demo
6. Kết luận & hướng phát triển (mở rộng mẫu, fine-tune mô hình nhỏ; scan/OCR chỉ nêu một câu nếu GV đồng ý)

## Kiểm chứng (verification)

- Unit test cho chuẩn hóa (số tiền "1.024.873" → 1024873, ngày, MST) và ràng buộc kế toán.
- Chạy từng PP trên 15 cặp PDF+XML trước → so khớp với XML để xác nhận pipeline + metrics đúng.
- `python -m src.eval.run --method all --split test_unseen` sinh bảng kết quả + log hiệu năng; kiểm tra số liệu tái lập được (cố định seed/temperature=0).
- Demo: upload vài hóa đơn của dev/test_unseen + 1 file không phải hóa đơn, kiểm tra JSON, highlight và file Excel xuất ra.
