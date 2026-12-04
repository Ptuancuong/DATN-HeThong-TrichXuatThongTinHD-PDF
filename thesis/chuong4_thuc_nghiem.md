<!--
Bản nháp Chương 4. Mọi số liệu lấy từ invoice-extraction/reports/compare_methods.md, reports/gd2.md (do script sinh) hoặc tính lại
bằng script từ dự đoán đã lưu (data/predictions/<pp>/, cột `template` của M1a, cột `route` của M4) — chỉ số tổng hợp trên tập test;
phân tích lỗi chi tiết chỉ làm trên dev (quy tắc dự án). Số thập phân dùng dấu phẩy.
-->

# CHƯƠNG 4. THỰC NGHIỆM VÀ ĐÁNH GIÁ

Chương này trình bày thiết lập thực nghiệm (mục 4.1), kết quả chính của bốn phương pháp trên ba tập (mục 4.2), hành vi riêng của
phương pháp mẫu M1a và phương pháp kết hợp M4 (mục 4.3, 4.4), chi phí (mục 4.5), phân tích lỗi trên dev (mục 4.6), trả lời bốn câu
hỏi nghiên cứu (mục 4.7) và các hạn chế cần lưu ý khi diễn giải (mục 4.8).

## 4.1. Thiết lập thực nghiệm

| Hạng mục | Thiết lập |
|---|---|
| Dữ liệu | dev 89 hóa đơn có nhãn (87 với phương pháp few-shot, loại 2 hóa đơn ví dụ); test_seen 50; test_unseen 71 (mục 3.5) |
| Nhãn | 13 nhãn XML + 197 nhãn nháp Claude đã được người kiểm (mục 3.4) |
| Phương pháp | M1a (9 mẫu YAML), M1b (luật chung), M2 (Qwen3-4B và Qwen3-8B, zero-shot và few-shot k = 2, prompt v3), M4 (M1b + ràng buộc + M2 Qwen3-4B few-shot) |
| Suy luận LLM | Ollama 0.40.18; temperature 0, seed 42; JSON schema; lượng tử Q4_K_M (4B) |
| Phần cứng | Laptop RTX 3060 Laptop 6 GB (M1a, M1b, M2-4B trên dev); Kaggle NVIDIA T4 16 GB (M2-4B trên test, M2-8B, sàng lọc và quét tham số) |
| Quy trình | Luật, mẫu, prompt, ví dụ few-shot và thiết kế M4 chỉ phát triển trên dev; mỗi phương pháp được chốt (nhật ký quyết định) rồi chạy tập test **một lần** |
| Độ đo chính | Tỉ lệ hóa đơn đúng toàn bộ 7 trường quan trọng (mục 3.8) |

## 4.2. Kết quả chính

### 4.2.1. Hóa đơn đúng toàn bộ trường quan trọng

Bảng 4.1 (nguồn: `reports/compare_methods.md`, mục 1). Cột cuối gộp hai tập test (121 hóa đơn), tính lại từ dự đoán đã lưu.

| Phương pháp | dev | test_seen | test_unseen | Δ unseen − dev (điểm) | Gộp test |
|---|---|---|---|---|---|
| M1a · mẫu (9 mẫu) | 43,8% | 16,0% | 23,9% | −19,9 | 20,7% (25/121) |
| M1b · nhãn neo + regex | 89,9% | 84,0% | 78,9% | −11,0 | 81,0% (98/121) |
| M2 · Qwen3-4B zero-shot | 80,9% | 74,0% | 87,3% | +6,4 | — |
| M2 · Qwen3-4B few-shot | 89,7% | 80,0% | **88,7%** | −0,9 | 85,1% (103/121) |
| M2 · Qwen3-8B zero-shot | 84,3% | 80,0% | 81,7% | −2,6 | — |
| M2 · Qwen3-8B few-shot | 90,8% | 82,0% | 87,3% | −3,5 | 85,1% (103/121) |
| **M4 · kết hợp** | **94,3%** | **90,0%** | 87,3% | −6,9 | **88,4% (107/121)** |

Ba quan sát chính:

1. **Trên dev**, M1b và M2 few-shot ngang nhau (89,9% và 89,7%), vì luật được viết chính trên tập này. M4 cao nhất (94,3%).
2. **Với người bán đã gặp** (test_seen), luật vẫn tốt hơn LLM (84,0% so với 80,0–82,0%); M4 đạt 90,0%, hơn M1b 6 điểm và hơn M2 4B
   few-shot 10 điểm.
3. **Với người bán chưa gặp** (test_unseen), M1b giảm 11 điểm so với dev trong khi M2 few-shot gần như không giảm (−0,9 điểm). M4 đạt
   87,3%, kém M2 4B few-shot một hóa đơn.

Mỗi hóa đơn ứng với khoảng 1,4 điểm trên test_unseen và 2 điểm trên test_seen, nên chênh lệch một – hai hóa đơn (ví dụ giữa 4B và 8B,
hay giữa M4 và M2 trên test_unseen) không đủ để kết luận; các chênh lệch từ khoảng 5 điểm trở lên (M1b so với M2 trên unseen, M4 so
với M1b và M2 trên seen) ổn định hơn về xu hướng.

### 4.2.2. Độ đo chi tiết

Bảng 4.2 (nguồn: `reports/compare_methods.md`, mục 2) — các cấu hình chính; HĐ = hóa đơn đúng 7 trường, Header = độ chính xác mọi
trường thông tin chung, Ràng buộc = tỉ lệ kết quả qua mọi ràng buộc kế toán, Ảo giác = tỉ lệ giá trị không có trong lớp văn bản.

| Phương pháp | Tập | HĐ | Header | row-F1 dòng hàng | cell-F1 dòng hàng | row-F1 tổng hợp thuế | Ràng buộc | Ảo giác |
|---|---|---|---|---|---|---|---|---|
| M1a | dev | 43,8% | 52,3% | 0,456 | 0,613 | 0,532 | 94,4% | 0,0% |
| M1a | seen | 16,0% | 40,4% | 0,065 | 0,418 | 0,213 | 94,0% | 0,0% |
| M1a | unseen | 23,9% | 50,3% | 0,196 | 0,492 | 0,312 | 77,5% | 0,0% |
| M1b | dev | 89,9% | 96,2% | — | — | 0,587 | 100% | 0,0% |
| M1b | seen | 84,0% | 96,1% | — | — | 0,304 | 98,0% | 0,0% |
| M1b | unseen | 78,9% | 95,1% | — | — | 0,574 | 97,2% | 0,2% |
| M2 4B fs | dev | 89,7% | 97,4% | 0,536 | 0,902 | 0,909 | 81,6% | 0,7% |
| M2 4B fs | seen | 80,0% | 96,6% | 0,381 | 0,872 | 0,916 | 70,0% | 0,5% |
| M2 4B fs | unseen | 88,7% | 97,8% | 0,426 | 0,829 | 0,850 | 83,1% | 0,5% |
| M2 8B fs | dev | 90,8% | 97,8% | 0,642 | 0,926 | 0,928 | 86,2% | 0,1% |
| M2 8B fs | seen | 82,0% | 96,9% | 0,504 | 0,899 | 0,862 | 64,0% | 0,3% |
| M2 8B fs | unseen | 87,3% | 97,1% | 0,484 | 0,857 | 0,872 | 88,7% | 0,4% |
| M4 | dev | 94,3% | 97,4% | 0,536 | 0,902 | 0,929 | 82,8% | 0,1% |
| M4 | seen | 90,0% | 96,9% | 0,381 | 0,872 | 0,931 | 76,0% | 0,0% |
| M4 | unseen | 87,3% | 96,6% | 0,426 | 0,829 | 0,868 | 83,1% | 0,4% |

M1b không trích dòng hàng nên ô dòng hàng để trống. Tỉ lệ qua ràng buộc của M1b gần 100% vì luật **để trống khi không chắc** — trường
rỗng không vi phạm ràng buộc nào — trong khi LLM luôn điền giá trị nên lỗi thể hiện thành vi phạm. Dòng hàng là phần khó nhất với mọi
phương pháp: row-F1 (đúng mọi cột của dòng) cao nhất 0,642 (8B, dev), nhưng cell-F1 (từng ô) của M2 đều trên 0,82, tức phần lớn sai
lệch nằm ở một vài ô của mỗi dòng. Tập test_seen có nhiều dòng hàng và nhiều hóa đơn hai thuế suất hơn (mục 3.4.4), nên row-F1 trên tập
này thấp hơn dev ở mọi phương pháp.

## 4.3. Phương pháp mẫu M1a: độ phủ và độ giòn

Bảng 4.3 (tính từ `data/predictions/m1a/_runtime.csv`, cột mẫu khớp; chỉ số tổng hợp).

| Tập | HĐ khớp một mẫu | Đúng 7 trường trong nhóm khớp |
|---|---|---|
| dev | 46/89 (51,7%) | 39/46 (84,8%) |
| test_seen | 21/50 (42,0%) | 8/21 (38,1%) |
| test_unseen | 39/71 (54,9%) | 17/39 (43,6%) |

Kết quả của M1a minh họa hai điểm yếu cố hữu của cách làm theo mẫu:

- **Độ phủ**: chín mẫu cho tám nền tảng lớn nhất chỉ phủ khoảng một nửa số hóa đơn; phần còn lại trả về rỗng. Trên test_seen, 10 hóa
  đơn siêu thị (nhóm người bán lớn nhất) dùng mẫu riêng không có trong chín mẫu.
- **Độ giòn**: ngay cả khi hóa đơn khớp mẫu theo nền tảng và phần mềm tạo PDF, tỉ lệ đúng giảm từ 84,8% trên dev xuống khoảng 40% trên
  test. Một nền tảng cho phép mỗi người bán tùy biến mẫu (thêm cột chiết khấu, đổi nhãn, in song ngữ, dời vị trí tổng tiền), nên mẫu
  viết từ vài hóa đơn dev không còn khớp vùng với hóa đơn của người bán khác — kể cả người bán đã gặp nhưng dùng mẫu khác.

Điểm mạnh của M1a là bảng hàng hóa trên các hóa đơn khớp mẫu: cắt cột theo tọa độ cho row-F1 0,456 trên toàn dev (gồm cả hóa đơn không
khớp, tính là rỗng), gần với M2 4B few-shot (0,536), với chi phí khoảng 10 ms mỗi hóa đơn trên CPU. Muốn duy trì độ chính xác này cho
người bán mới, phải viết thêm mẫu — đúng chi phí bảo trì mà hướng AI đầu-cuối muốn loại bỏ.

## 4.4. Phương pháp kết hợp M4: định tuyến

Bảng 4.4 (tính từ `data/predictions/m4/_runtime.csv`, cột nhánh; HĐ có nhãn, đã loại 2 HĐ ví dụ ở dev).

| Tập | Header giữ của luật | Header lấp bằng LLM | Lý do phải lấp |
|---|---|---|---|
| dev | 79/87 | 8/87 | thiếu trường quan trọng (8) |
| test_seen | 47/50 | 3/50 | thiếu trường (2), tiền thuế lệch thuế suất (1), tổng không khớp (1) |
| test_unseen | 62/71 | 9/71 | thiếu trường (7), tiền thuế lệch thuế suất (2) |

(Một hóa đơn có thể có nhiều lý do.) Khoảng 87–94% hóa đơn giữ phần thông tin chung của luật; trên dev, 78/79 hóa đơn nhánh luật
đúng cả 7 trường, còn ở nhánh LLM 4/8 hóa đơn đúng. Như vậy ràng buộc kế toán chọn ra được tập hóa đơn mà luật gần như chắc chắn đúng,
và chỉ chuyển cho LLM những hóa đơn luật bỏ trống hoặc tự mâu thuẫn. Dòng hàng của M4 lấy từ M2 nên các độ đo dòng hàng của M4 bằng
M2 4B few-shot (bảng 4.2).

## 4.5. Chi phí

Bảng 4.5 (nguồn: `reports/compare_methods.md`, mục 3; `reports/gd2.md`). Thời gian trên hai phần cứng khác nhau không so sánh trực tiếp.

| Phương pháp | Phần cứng | p50 (s/HĐ) | Bộ nhớ GPU | Ghi chú |
|---|---|---|---|---|
| M1a | CPU (laptop) | 0,001–0,019 | — | tất định |
| M1b | CPU (laptop) | 0,004 | — | tất định |
| M2 4B few-shot | T4 | 15,4 (unseen) – 21,5 (seen) | 3,88 GB | dev trên laptop hạ xung: 51,1 |
| M2 8B few-shot | T4 | 27,4 (dev) – 39,5 (seen) | — | chậm hơn 4B khoảng 1,7 lần |
| M4 | T4 | ≈ M2 4B few-shot + M1b | 3,88 GB | luôn một lượt LLM |

Thời gian của M4 trong `reports/compare_methods.md` (khoảng 3 ms) chỉ là phần luật và hợp nhất, vì khi chấm M4 đọc lại dự đoán M2 đã
lưu; chi phí thực của M4 bằng chi phí M2 cộng vài mili giây. Hóa đơn của test_seen có nhiều dòng hàng hơn nên LLM sinh nhiều token
hơn (khoảng 1.060 so với 680 token đầu ra trung bình ở test_unseen) và chậm hơn tương ứng. Lượng tử Q8_0 cho Qwen3-4B tăng độ chính
xác khoảng 2 điểm trên dev nhưng cần 5,66 GB, sát giới hạn 6 GB của máy cá nhân (mục 3.7.4).

## 4.6. Phân tích lỗi trên dev

Phân tích chi tiết chỉ thực hiện trên dev (87 hóa đơn chung cho các phương pháp; tính lại từ dự đoán và nhãn đã lưu).

| Phương pháp | HĐ sai ≥ 1 trường quan trọng | Số trường sai | Trong đó để trống | Trong đó giá trị sai |
|---|---|---|---|---|
| M1b | 9 | 19 | 17 | 2 |
| M2 4B few-shot | 9 | 12 | 1 | 11 |
| M4 | 5 | 7 | 0 | 7 |
| M1a | 49 | 313 | 309 | 4 |

Lỗi của luật và của LLM **khác bản chất**: M1b gần như chỉ sai bằng cách **để trống** (không tìm được nhãn neo, chủ yếu ở tổng tiền
chưa thuế và tổng thanh toán), còn M2 sai bằng cách **điền giá trị sai** (tổng tiền chưa thuế, tiền thuế, ký hiệu). Đây chính là điều
kiện để M4 hiệu quả: chỗ luật để trống được LLM lấp, còn chỗ luật đã điền và qua ràng buộc thì không để LLM ghi đè. Các lỗi còn lại của
M4 trên dev là trường hợp cả hai cùng sai hoặc luật điền sai mà vẫn qua ràng buộc (MST người bán, tổng tiền chưa thuế). Với M1a, gần
như toàn bộ lỗi là rỗng do hóa đơn không khớp mẫu nào.

## 4.7. Trả lời câu hỏi nghiên cứu

**RQ1 – AI đầu-cuối có chính xác hơn truyền thống không, ở nhóm trường nào?** Ở thông tin chung và tổng tiền, LLM nhỏ few-shot ngang
luật trên dev và trên người bán đã gặp luật còn nhỉnh hơn; lợi thế của LLM chỉ rõ ở người bán mới (mục RQ2). Ở bảng hàng hóa, chỉ M1a và
M2 trích được; M2 tổng quát tốt hơn hẳn M1a ngoài dev (row-F1 0,38–0,43 so với 0,07–0,20 trên test), nhưng dòng hàng vẫn là phần yếu
nhất của mọi phương pháp.

**RQ2 – Suy giảm với người bán chưa gặp?** So với dev, tỉ lệ hóa đơn đúng giảm 11 điểm với M1b và gần 20 điểm với M1a, nhưng gần như
không đổi với M2 few-shot (−0,9 điểm với 4B, −3,5 điểm với 8B). Phương pháp viết tay trên dev "học" cả đặc thù của người bán dev; LLM
không phụ thuộc mẫu nên ổn định hơn.

**RQ3 – Bỏ bước viết luật thì tốn gì?** Thời gian tăng từ vài mili giây trên CPU lên 15–22 giây mỗi hóa đơn trên GPU T4 (khoảng
3–5 nghìn lần), cần 3,9 GB bộ nhớ GPU; kết quả vẫn tái lập được với temperature 0 và seed cố định nhưng không truy vết được giá trị lấy
từ đâu. Tỉ lệ ảo giác của M2 thấp (≤ 0,7% giá trị) nhờ quy tắc "chép số in", nhưng tỉ lệ kết quả qua ràng buộc kế toán chỉ 70–83% so
với 97–100% của luật — tức LLM thường trả về kết quả tự mâu thuẫn mà không báo. Tăng cỡ lên 8B chỉ thêm khoảng 1 điểm trên dev, chậm hơn
khoảng 1,7 lần.

**RQ4 – Kết hợp có cho điểm cân bằng tốt nhất không?** Về độ chính xác, có: M4 cao nhất trên dev (94,3%) và test_seen (90,0%), cao
nhất khi gộp hai tập test (88,4% so với 85,1% của M2 và 81,0% của M1b), và ngang M2 trên test_unseen. Về chi phí, bản M4 được chốt luôn
gọi LLM để lấy dòng hàng nên không rẻ hơn M2; lợi ích của M4 là độ chính xác và tính truy vết của phần thông tin chung (87–94% hóa đơn
dùng giá trị của luật). Nếu chỉ cần thông tin chung, có thể chỉ gọi LLM cho 6–13% hóa đơn không qua ràng buộc, đổi lại không có dòng
hàng (mục 3.7.5).

## 4.8. Hạn chế

- **Nhãn**: 197/210 nhãn là nháp của Claude được người kiểm, người duyệt không sửa trường nào; độ tin cậy dựa chủ yếu vào gán mù 12 hóa
  đơn có XML (khớp 100%) và kiểm tra ràng buộc kế toán (mục 3.4.3).
- **Cỡ mẫu**: 50 và 71 hóa đơn test; mỗi hóa đơn ứng với 1,4–2 điểm phần trăm. Chưa có khoảng tin cậy (bootstrap) cho các chênh lệch.
- **Phần cứng**: lượt dev của M2-4B chạy trên laptop bị hạ xung, lượt test trên T4; độ chính xác so được (cùng mô hình, prompt, seed),
  tốc độ chỉ báo cáo theo từng phần cứng.
- **M1a** chỉ có 9 mẫu viết trong vài giờ; một hệ thống thương mại có nhiều mẫu hơn sẽ phủ rộng hơn, nhưng vẫn chịu cùng vấn đề với
  người bán mới.
- **Dữ liệu** là hóa đơn đầu vào của một doanh nghiệp, PDF số; kết luận chưa kiểm chứng cho doanh nghiệp khác hoặc hóa đơn quét.
