# Hệ thống trích xuất thông tin hóa đơn GTGT điện tử (PDF)

Đồ án tốt nghiệp ngành Trí tuệ nhân tạo. Đề tài so sánh các cách trích xuất thông tin từ hóa đơn GTGT đầu vào
dạng **PDF số theo Thông tư 78 (TT78)** và đưa về một JSON chuẩn:

| Ký hiệu | Phương pháp | Đầu vào |
|---|---|---|
| M1a | Template theo mẫu bố cục (9 mẫu YAML) | text layer + bbox |
| M1b | Anchor + regex | text layer |
| M2 | LLM chạy local (Qwen3-4B-Instruct-2507 / Qwen3-8B qua Ollama), zero-shot và few-shot | text layer |
| M4 | Hybrid (phương pháp đề xuất): M1b + ràng buộc kế toán + M2; header của luật khi qua ràng buộc, ngược lại hợp nhất với LLM | text layer |

Mọi phương pháp cùng trả về một schema `Invoice` bám XML TT78 (`invoice-extraction/src/schema.py`),
nên so sánh được trên cùng bộ nhãn và bộ độ đo.

## Bài toán và dữ liệu

- Người mua cố định, hóa đơn từ hơn 100 người bán và khoảng 30 nền tảng HĐĐT khác nhau, bố cục rất đa dạng.
- 432 hóa đơn dùng được. 210 hóa đơn có nhãn (197 nhãn gán tay có người duyệt, 13 nhãn sinh từ XML).
- Chia tập **theo người bán** (dev / test_seen / test_unseen) để đo khả năng tổng quát hóa sang người bán chưa gặp.
- Ràng buộc kế toán (checksum MST, tổng tiền, thuế suất × tiền, Σ dòng hàng) dùng chung cho kiểm tra nhãn và định tuyến M4.

> **Repo private, có dữ liệu hóa đơn thật** (MST, tên công ty, số tiền) trong `Hoadondauvaocac nam/` và
> `invoice-extraction/data/`. Không chuyển repo sang public. Đổi thư mục dữ liệu gốc bằng biến môi trường `INVOICE_RAW_DIR`.

## Kết quả chính

Tỉ lệ hóa đơn đúng toàn bộ trường quan trọng (nhãn đã duyệt; số liệu sinh bằng `src.eval.compare`):

| Phương pháp | dev | test_seen | test_unseen |
|---|---|---|---|
| M1a template | 43,8% | 16,0% | 23,9% |
| M1b anchor + regex | 89,9% | 84,0% | 78,9% |
| M2 Qwen3-4B few-shot | 89,7% | 80,0% | 88,7% |
| M2 Qwen3-8B few-shot | 90,8% | 82,0% | 87,3% |
| **M4 hybrid** | **94,3%** | **90,0%** | **87,3%** |

Nhận xét ngắn: M1b nhanh (khoảng 4 ms/HĐ) và chính xác trên người bán đã gặp nhưng giảm khoảng 11 điểm trên người bán mới.
M2 few-shot ổn định hơn trên người bán mới nhưng chậm (13–39 s/HĐ trên GPU T4). M1a chỉ khớp được khoảng một nửa hóa đơn
và tụt mạnh khi người bán đổi cách trình bày. M4 tốt nhất trên dev và test_seen, ngang M2 trên test_unseen.
Chỉ tập dev được dùng để viết luật, chọn few-shot và chỉnh prompt; tập test chạy một lần sau khi chốt cấu hình.

## Cấu trúc repo

| Đường dẫn | Nội dung |
|---|---|
| `invoice-extraction/` | Toàn bộ code Python (package `src`), app gán nhãn, notebook Kaggle, test. Xem [README riêng](invoice-extraction/README.md) |
| `thesis/` | Bản nháp báo cáo dạng Markdown (chương 1 đến 4 và tài liệu tham khảo) |
| `PLAN.md` | Kế hoạch: câu hỏi nghiên cứu, phương pháp, độ đo, lộ trình 12 tuần |

## Cài đặt và chạy nhanh

Yêu cầu Python 3.14 (hoặc gần đó), Ollama nếu chạy M2/M4 local. GPU 6 GB VRAM là đủ cho bản 4B.

```bash
cd invoice-extraction
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt

.venv/Scripts/python -m pytest                                  # unit test
.venv/Scripts/python -m src.ingest.build_manifest               # ingest, loại trùng, phân loại (cần dữ liệu gốc)
.venv/Scripts/python -m src.split                               # chia tập theo người bán
.venv/Scripts/python -m src.methods.run --method m1b --split dev    # chạy M1b và chấm điểm
.venv/Scripts/python -m src.eval.compare                        # bảng so sánh mọi phương pháp
.venv/Scripts/python -m src.webapp                              # web app: http://127.0.0.1:8000
```

Danh sách lệnh đầy đủ (gán nhãn, M2, M4, chạy trên Kaggle, giai đoạn 2) nằm trong
[invoice-extraction/README.md](invoice-extraction/README.md).

## Tái lập

Temperature = 0, seed cố định; kết quả lưu kèm tên model, bản lượng tử hóa và phần cứng.
Số liệu trong báo cáo đều do script sinh ra, không chép tay.

## Giới hạn

- Chỉ xử lý PDF có text layer (khoảng 99% dữ liệu); hóa đơn scan cần OCR là hướng phát triển.
- Nhãn gán tay xuất phát từ nháp của Claude rồi được người kiểm tra; báo cáo nêu rõ nguồn nhãn này.
- Không fine-tune; model là bản mở chạy được trên GPU laptop.
