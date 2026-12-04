# Trích xuất thông tin hóa đơn GTGT điện tử (PDF)

Đồ án tốt nghiệp: so sánh phương pháp truyền thống (template/anchor + regex trên text layer)
và AI end-to-end (LLM trên text) cho hóa đơn đầu vào dạng PDF số.

## Cài đặt

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

Dữ liệu gốc mặc định ở `../Hoadondauvaocac nam` (đổi bằng biến môi trường `INVOICE_RAW_DIR`).

## Chạy

```bash
.venv/Scripts/python -m src.ingest.build_manifest   # giải nén ZIP, loại trùng, phân loại, ghép PDF↔XML
.venv/Scripts/python -m src.eda                     # thống kê → reports/eda.md
.venv/Scripts/python -m src.profiling               # lỗi ký tự, trường thiếu, mã hóa → data/processed/doc_features.csv, reports/preprocessing.md
.venv/Scripts/python -m src.viz                     # biểu đồ + sơ đồ luồng → reports/figures/*.png
.venv/Scripts/python -m src.report_docx             # báo cáo Word gửi GV → reports/bao_cao_lan1_tien_xu_ly.docx
.venv/Scripts/python -m src.split                   # chia tập theo người bán → data/splits/splits.csv, reports/splits.md
.venv/Scripts/python -m streamlit run app/label_tool.py   # app gán nhãn tay → data/labels/manual/ (nạp nháp Claude nếu có)
.venv/Scripts/python -m src.webapp [--port 8000]          # WEB APP (sản phẩm): http://127.0.0.1:8000 — tải PDF → M4/M1a/M1b/M2, so sánh 4 PP, benchmark; giao diện app/web/
.venv/Scripts/python -m streamlit run app/demo.py         # bản Streamlit (dự phòng): tải PDF → M4/M1a/M1b/M2 → JSON, dòng hàng, cảnh báo ràng buộc, Excel; tab so sánh PP
.venv/Scripts/python -m src.labeling.claude_import <batch.json> [--check]   # nhập nhãn nháp Claude → data/labels/claude/
.venv/Scripts/python -m src.labeling.claude_import --review   # HĐ nháp cần duyệt kỹ → reports/labeling_review.md
.venv/Scripts/python -m src.methods.run --method m1b --split dev [--allow-draft]   # chạy PP + chấm → reports/eval_m1b_dev.md
.venv/Scripts/python -m src.methods.run --method m2_4b_zs --split dev --allow-draft --limit 10 --resume   # M2 (Ollama phải đang chạy); xem METHODS trong run.py
.venv/Scripts/python -m src.methods.run --method m4 --split dev   # M4 = M1b + ràng buộc + M2 4B fs; đọc dự đoán M2 đã lưu (không cần GPU); `m4_live` gọi Ollama
.venv/Scripts/python -m src.methods.run --method m1a --split dev   # M1a mẫu bố cục: 9 mẫu YAML ở src/methods/template_based/templates/
.venv/Scripts/python -m src.eval.label_quality            # chất lượng nhãn (Claude vs XML, nháp vs duyệt) → reports/label_quality.md
.venv/Scripts/python -m src.cloud_bundle pack | unpack <results.zip>   # gói chạy trên Kaggle (notebooks/kaggle_m2.ipynb, kaggle_gd2.ipynb) / gộp kết quả về
.venv/Scripts/python -m src.methods.run --model gemma3:4b [--shots 2] --split dev --limit 30 --resume   # sàng lọc/quét, chỉ dev → data/predictions/gd2_*
.venv/Scripts/python -m src.slide_figures                # biểu đồ chữ to cho slide → reports/figures/slides/
.venv/Scripts/python -m src.eval.gd2                     # sàng lọc + quét + thang tối ưu → reports/gd2.md, figures/gd2_*.png (Kaggle: notebooks/kaggle_gd2.ipynb)
.venv/Scripts/python -m src.eval.compare                 # bảng so sánh mọi PP × dev/seen/unseen + tốc độ theo phần cứng → reports/compare_methods.md
.venv/Scripts/python -m src.eval.metrics --pred <dir> --name <pp> [--split ...] [--allow-draft]   # chấm dự đoán → reports/eval_<pp>.md
.venv/Scripts/python -m pytest                      # unit test
```

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `src/schema.py` | Schema `Invoice` bám XML TT78, dùng chung cho mọi phương pháp |
| `src/normalize.py` | Chuẩn hóa số tiền, ngày, MST, thuế suất trước khi so sánh |
| `src/validation/` | Ràng buộc kế toán (tổng tiền, thuế suất × tiền, checksum MST) |
| `src/ingest/` | Đọc PDF (PyMuPDF), parse XML TT78, nhận diện loại tài liệu/nền tảng HĐĐT, build manifest |
| `src/profiling.py` | Hồ sơ dữ liệu: lỗi ký tự text layer, có/thiếu trường, giải mã ký hiệu TT78, one-hot biến phân loại |
| `src/viz.py`, `src/report_docx.py` | Biểu đồ, sơ đồ luồng; báo cáo Word (số liệu đọc từ CSV) |
| `src/split.py` | Chia dev / test_seen / test_unseen theo nhóm người bán (MST gốc), chọn 200 HĐ cần gán nhãn tay |
| `src/labeling/store.py`, `app/label_tool.py` | Logic và app Streamlit gán nhãn tay (chuẩn hóa + kiểm tra ràng buộc khi lưu) |
| `src/methods/base.py`, `src/methods/run.py` | Interface phương pháp (`Document` → `Invoice`) và runner (dự đoán + thời gian + chấm điểm) |
| `src/methods/anchor_regex/` | M1b: anchor + regex trên text layer (header + tổng tiền; luật chỉ viết từ tập dev) |
| `src/methods/llm_text/`, `src/methods/ollama_client.py`, `src/methods/parse.py` | M2: LLM local (Ollama) trên text layer, zero/few-shot từ dev; client + parse JSON → `Invoice` |
| `src/cloud_bundle.py`, `notebooks/kaggle_m2.ipynb` | Chạy M2 trên GPU Kaggle (T4): đóng gói code + text + nhãn, notebook cài Ollama 0.40.18, gộp dự đoán/thời gian chạy về máy |
| `src/methods/template_based/` | M1a: bộ máy mẫu (`engine.py`) + `templates/*.yaml` (nhận diện theo nền tảng + phần mềm tạo PDF + cụm chữ; vùng sau nhãn in sẵn; cắt cột bảng theo tiêu đề). Mẫu chỉ viết từ dev; HĐ không khớp mẫu → rỗng |
| `app/demo.py`, `src/app_core.py` | Ứng dụng web (Streamlit): tải PDF số → trích xuất (mặc định M4; HĐ của bộ dữ liệu dùng lại dự đoán M2 đã lưu, file mới gọi Ollama) → bảng thông tin chung / dòng hàng / thuế, tô trường vi phạm ràng buộc, tải JSON / Excel; so sánh 4 PP trên cùng HĐ; tab so sánh từ `reports/compare_methods.csv`. File tải lên lưu ở `data/uploads/` (git bỏ qua) |
| `src/webapp.py`, `app/web/` (index.html, style.css, app.js) | **Web app** (Starlette + HTML/CSS/JS, chạy local 127.0.0.1): API `/api/upload`, `/api/extract`, `/api/compare`, `/api/export/<doc>/<pp>.xlsx` / `.json`, `/api/benchmark`; dùng chung lõi `src/app_core.py`. Liên kết trực tiếp để trình diễn/chụp màn hình: `#doc=<doc_id>&method=m4`, `#doc=<doc_id>&compare=1`, `#bench`, thêm `&theme=light` |
| `src/methods/hybrid/` | M4 (phương pháp đề xuất): M1b + ràng buộc kế toán + M2; header của luật khi qua ràng buộc, ngược lại hợp nhất với LLM; dòng hàng từ LLM. `CachedLLM` đọc dự đoán M2 đã lưu |
| `src/eval/gd2.py` | Giai đoạn 2: sàng lọc mô hình, quét k/lượng tử, thang tối ưu base → tuned (chỉ dev) |
| `src/eval/compare.py` | Bảng so sánh các phương pháp (độ chính xác, mức suy giảm seen/unseen, tốc độ tách theo phần cứng) |
| `src/eval/metrics.py`, `src/eval/label_quality.py` | Độ đo (exact/ANLS/P-R-F1, Hungarian cho bảng hàng, ràng buộc, hallucination) và báo cáo chất lượng nhãn |
| `data/processed/` | `manifest.csv`, `xml_pairs.csv`, `doc_features.csv`, `text/<doc_id>.txt` |
| `data/splits/` | `splits.csv`: tập, lý do loại, nguồn nhãn (xml/manual/none), thứ tự gán nhãn |
| `data/labels/xml/` | Ground truth từ XML cho các PDF ghép được |
| `data/labels/manual/` | Nhãn tay `<doc_id>.json` (cùng định dạng nhãn XML) + `<doc_id>.meta.json` (nguồn gốc trường, thời gian) |
| `data/labels/manual_check/` | Gán lại mù các HĐ có XML để đo độ chính xác người gán |
| `data/labels/claude/` | Nhãn **nháp** do Claude gán (200 HĐ, meta `annotator=claude-opus-5-5`), chờ người duyệt sang `manual/` |
| `data/labels/claude_check/` | Claude gán mù 12 HĐ có XML (đo độ chính xác nháp) |
| `reports/` | Báo cáo thống kê (`eda.md`, `preprocessing.md`), `figures/`, báo cáo Word |
