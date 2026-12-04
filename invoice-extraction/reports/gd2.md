# Giai đoạn 2: chọn mô hình và tối ưu (chỉ tập dev)

Sinh bởi `python -m src.eval.gd2`. Mọi lượt dùng prompt v3, JSON schema, temperature 0, seed 42; tối ưu **không cập nhật trọng số**. Mỗi bảng chấm trên tập HĐ dev chung của các cấu hình trong bảng (cột `n_docs`), loại HĐ dùng làm ví dụ few-shot. Tốc độ chỉ so được giữa các dòng cùng GPU.

## 1. Sàng lọc LLM (M2)

| model | params | quant | n_docs | doc_critical_acc | header_field_acc | items_row_f1 | items_cell_f1 | valid_rate | hallucination_rate | p50_s | output_tokens | vram_gb | gpu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma3:4b | 3.9B | Q4_K_M | 28 | 0.643 | 0.834 | 0.226 | 0.679 | 0.214 | 0.009 | 15.203 | 749.464 | 3.040 | Tesla T4 |
| llama3.2:3b | 3.2B | Q4_K_M | 28 | 0.071 | 0.746 | 0.164 | 0.648 | 0.143 | 0.112 | 10.600 | 692.286 | 3.120 | Tesla T4 |
| phi4-mini | 3.8B | Q4_K_M | 28 | 0.036 | 0.681 | 0.023 | 0.512 | 0.143 | 0.125 | 14.503 | 721.000 | 3.730 | Tesla T4 |
| qwen2.5:3b | 3.1B | Q4_K_M | 28 | 0.679 | 0.884 | 0.069 | 0.740 | 0.357 | 0.013 | 11.098 | 771.429 | 2.410 | Tesla T4 |
| qwen3:4b-instruct-2507-q4_K_M | 4.0B | Q4_K_M | 28 | 0.821 | 0.964 | 0.309 | 0.822 | 0.643 | 0.002 | 14.640 | 772.286 | 3.880 | Tesla T4 |

## 2. Quét số ví dụ few-shot k (Qwen3-4B)

| k | model | params | quant | n_docs | doc_critical_acc | header_field_acc | items_row_f1 | items_cell_f1 | valid_rate | hallucination_rate | p50_s | output_tokens | gpu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | qwen3:4b-instruct-2507-q4_K_M | 4.0B | Q4_K_M | 85 | 0.824 | 0.959 | 0.333 | 0.823 | 0.671 | 0.004 | 13.887 | 779.976 | Tesla T4 |
| 1 | qwen3:4b-instruct-2507-q4_K_M | 4.0B | Q4_K_M | 85 | 0.871 | 0.973 | 0.521 | 0.895 | 0.765 | 0.003 | 14.319 | 728.271 | Tesla T4 |
| 2 | qwen3:4b-instruct-2507-q4_K_M | 4.0B | Q4_K_M | 85 | 0.894 | 0.973 | 0.544 | 0.904 | 0.824 | 0.006 | 16.689 | 726.906 | Tesla T4 |
| 4 | qwen3:4b-instruct-2507-q4_K_M | 4.0B | Q4_K_M | 85 | 0.906 | 0.971 | 0.506 | 0.895 | 0.800 | 0.006 | 15.427 | 713.518 | Tesla T4 |

## 3. Lượng tử hóa (Qwen3-4B, zero-shot)

| model | params | quant | n_docs | doc_critical_acc | header_field_acc | items_row_f1 | items_cell_f1 | valid_rate | hallucination_rate | p50_s | output_tokens | vram_gb | gpu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | 4.0B | Q4_K_M | 89 | 0.820 | 0.960 | 0.329 | 0.825 | 0.674 | 0.004 | 14.746 | 777.573 | 3.880 | Tesla T4 |
| qwen3:4b-instruct-2507-q8_0 | 4.0B | Q8_0 | 89 | 0.843 | 0.964 | 0.361 | 0.825 | 0.775 | 0.002 | 19.047 | 778.067 | 5.660 | Tesla T4 |

## 4. Thang tối ưu M2: base → tuned (laptop RTX 3060)

| bước | n_docs | doc_critical_acc | header_field_acc | items_row_f1 | items_cell_f1 | valid_rate | hallucination_rate |
|---|---|---|---|---|---|---|---|
| Base: zero-shot, prompt v2 | 87 | 0.736 | 0.954 | 0.308 | 0.818 | 0.678 | 0.005 |
| + hậu xử lý ký hiệu | 87 | 0.793 | 0.959 | 0.308 | 0.818 | 0.678 | 0.005 |
| + prompt v3 | 87 | 0.805 | 0.958 | 0.325 | 0.829 | 0.678 | 0.005 |
| + few-shot (k=2) | 87 | 0.897 | 0.974 | 0.536 | 0.902 | 0.816 | 0.007 |

## 5. Benchmark trên dev: các phương pháp, base vs tuned

Độ chính xác từ lượt chính thức (prompt v3; few-shot loại 2 HĐ ví dụ nên `n_docs` 87). Thời gian p50 đo trên Kaggle T4 (Qwen3-4B: lượt quét cùng cấu hình, vì lượt dev chính thức chạy trên laptop bị hạ xung); M1b chạy CPU.

| phương pháp | cấu hình | n_docs | doc_critical_acc | header_field_acc | items_row_f1 | items_cell_f1 | valid_rate | hallucination_rate | p50_s | phần cứng |
|---|---|---|---|---|---|---|---|---|---|---|
| M1a · mẫu bố cục (9 mẫu YAML) | mẫu viết tay | 89 | 0.438 | 0.523 | 0.456 | 0.613 | 0.944 | 0.000 | 0.011 | CPU |
| M1b · anchor + regex | luật viết tay | 89 | 0.899 | 0.962 | 0.000 | 0.000 | 1.000 | 0.000 | 0.004 | CPU |
| M2 · Qwen3-4B | base: zero-shot | 89 | 0.809 | 0.959 | 0.327 | 0.831 | 0.674 | 0.005 | 14.746 | Tesla T4 |
| M2 · Qwen3-4B | tuned: few-shot k=2 | 87 | 0.897 | 0.974 | 0.536 | 0.902 | 0.816 | 0.007 | 16.465 | Tesla T4 |
| M2 · Qwen3-8B | base: zero-shot | 89 | 0.843 | 0.962 | 0.510 | 0.891 | 0.708 | 0.004 | 23.566 | Tesla T4 |
| M2 · Qwen3-8B | tuned: few-shot k=2 | 87 | 0.908 | 0.978 | 0.642 | 0.926 | 0.862 | 0.001 | 27.438 | Tesla T4 |
| M4 · M1b + ràng buộc + Qwen3-4B | kết hợp (few-shot k=2) | 87 | 0.943 | 0.974 | 0.536 | 0.902 | 0.828 | 0.001 | 16.465 | Tesla T4 |
