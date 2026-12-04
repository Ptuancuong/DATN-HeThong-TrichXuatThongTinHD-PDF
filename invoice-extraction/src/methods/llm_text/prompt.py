"""Prompt và JSON schema cho M2 (LLM trên text layer).

Quy tắc trong prompt là **định nghĩa nhiệm vụ** (cùng quy ước gán nhãn đã chốt 25/11 trong PROGRESS.md), không rút ra
từ lỗi trên tập test. Ví dụ few-shot chỉ lấy từ tập dev (`select_shots`).
"""
from __future__ import annotations

import copy
import json

from src.schema import Invoice

SYSTEM_PROMPT = """Bạn là hệ thống trích xuất dữ liệu hóa đơn giá trị gia tăng (GTGT) điện tử Việt Nam.
Đầu vào là text trích từ file PDF hóa đơn (thứ tự dòng có thể bị xáo trộn, nhãn tiếng Anh nằm trong ngoặc).
Trả về DUY NHẤT một object JSON theo schema. Quy tắc:
- Chỉ lấy giá trị có trên hóa đơn. Không có thì để null. Không bịa, không suy đoán.
- Ký hiệu dạng "1C22TYA": template_code = "1" (chữ số đầu), series = "C22TYA". series theo TT78 có ĐÚNG 6 ký tự:
  chữ C hoặc K, 2 chữ số năm, 3 chữ cái (vd "C24TVV", "K23TAC"); không bỏ chữ C/K, không kèm chữ số mẫu số.
  Mẫu cũ: template_code dạng "01GTKT0/001", series dạng "AA/22E".
- number: số hóa đơn, giữ nguyên như in (kể cả số 0 đầu). tax_authority_code: mã của cơ quan thuế (Mã CQT) nếu có.
- issue_date: ngày lập hóa đơn, dạng YYYY-MM-DD (không lấy ngày ký).
- Mã số thuế: chỉ gồm chữ số, chi nhánh thêm "-xxx" (vd "0102775246", "0313168515-003").
  seller_tax_code là MST in trong khối thông tin người BÁN (cạnh tên/địa chỉ người bán); không lấy MST của người mua,
  cũng không lấy MST của đơn vị cung cấp phần mềm hóa đơn (thường in ở chân trang).
- seller_*: đơn vị BÁN (tên pháp nhân, địa chỉ pháp nhân). buyer_*: đơn vị MUA (tên công ty, không phải họ tên người mua).
- Số tiền là số thuần (780000, không có dấu chấm/phẩy ngăn nghìn), đơn vị VND. CHÉP ĐÚNG số in trên hóa đơn,
  không tự cộng/nhân/chia lại. Chỉ khi hóa đơn không in tổng tiền chưa thuế mới lấy total_payment − total_tax.
- total_before_tax: tổng tiền chưa thuế; total_tax: tổng tiền thuế GTGT; total_payment: tổng tiền thanh toán;
  total_discount: tổng chiết khấu thương mại (null nếu không có).
- tax_rate: "0%", "5%", "8%", "10%", "KCT" (không chịu thuế), "KKKNT" (không kê khai nộp thuế). Nếu thuế suất chỉ in một lần
  cho cả hóa đơn thì điền cho mọi dòng hàng.
- items: từng dòng trong bảng hàng hóa, đúng thứ tự. amount = thành tiền CHƯA thuế của dòng.
  kind: 1 hàng hóa/dịch vụ (dòng có STT), 2 hàng khuyến mại/tặng (giá 0), 3 chiết khấu thương mại, 4 ghi chú (dòng không có STT).
  Trong text, mỗi dòng hàng thường in liền: "STT Tên hàng ĐVT Số_lượng Đơn_giá Thành_tiền". Tách đúng cột:
  name chỉ là tên hàng, KHÔNG kèm đơn vị tính (unit), số lượng hay giá. Bỏ mã hàng, số serial khỏi tên hàng.
- tax_breakdown: bảng tổng hợp theo từng thuế suất (tax_rate, taxable_amount, tax_amount); bỏ thuế suất không có tiền."""


def llm_schema() -> dict:
    """JSON schema của `Invoice` cho structured outputs: bỏ `format: date` và giá trị mặc định (grammar đơn giản hơn)."""
    s = copy.deepcopy(Invoice.model_json_schema())

    def strip(node):
        if isinstance(node, dict):
            node.pop("default", None)
            node.pop("format", None)
            node.pop("title", None)
            for v in node.values():
                strip(v)
        elif isinstance(node, list):
            for v in node:
                strip(v)

    strip(s)
    s["required"] = list(s["properties"])
    for d in s.get("$defs", {}).values():
        d["required"] = list(d["properties"])
    return s


def format_text(text: str) -> str:
    pages = [p.strip() for p in text.split("\f") if p.strip()]
    if len(pages) == 1:
        return pages[0]
    return "\n\n".join(f"--- Trang {i} ---\n{p}" for i, p in enumerate(pages, 1))


def user_message(text: str) -> str:
    return f"Text hóa đơn:\n<<<\n{format_text(text)}\n>>>\nTrả về JSON."


def answer_json(inv: Invoice) -> str:
    """Đáp án mẫu cho few-shot: đúng định dạng model phải sinh."""
    return json.dumps(json.loads(inv.model_dump_json()), ensure_ascii=False)


def build_messages(text: str, shots: list[tuple[str, Invoice]] = ()) -> list[dict]:
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
    for shot_text, shot_inv in shots:
        msgs += [{"role": "user", "content": user_message(shot_text)}, {"role": "assistant", "content": answer_json(shot_inv)}]
    msgs.append({"role": "user", "content": user_message(text)})
    return msgs


def estimate_tokens(messages: list[dict]) -> int:
    """Ước lượng số token (tiếng Việt ~2 ký tự/token với tokenizer Qwen) để chọn num_ctx."""
    return sum(len(m["content"]) for m in messages) // 2


def pick_num_ctx(messages: list[dict], text: str) -> int:
    """Đủ chỗ cho prompt + đầu ra (đầu ra JSON ~ dài bằng text gốc khi nhiều dòng hàng)."""
    need = estimate_tokens(messages) + len(text) // 2 + 512
    for ctx in (8192, 12288, 16384, 24576):
        if need <= ctx:
            return ctx
    return 32768
