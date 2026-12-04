"""App gán nhãn tay hóa đơn theo schema `Invoice` (Streamlit).

Trái: ảnh từng trang PDF + text layer (copy được, đỡ gõ lại tên/địa chỉ). Phải: form header, bảng dòng hàng,
bảng thuế suất. Khi lưu: chuẩn hóa qua `src/normalize.py`, kiểm tra ràng buộc kế toán `src/validation/rules.py`;
vi phạm phải được xác nhận là do hóa đơn gốc thì mới lưu.

Chạy (trong invoice-extraction/):  .venv/Scripts/python -m streamlit run app/label_tool.py
Đầu ra: data/labels/manual/<doc_id>.json (+ .meta.json); chế độ kiểm tra người gán ghi vào data/labels/manual_check/
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src import config  # noqa: E402
from src.ingest.pdf_text import open_pdf, render_page  # noqa: E402
from src.labeling.claude_import import CLAUDE_DIR  # noqa: E402
from src.labeling.store import (  # noqa: E402
    AMOUNT_FIELDS,
    CHECK_DIR,
    HEADER_FIELDS,
    ITEM_COLUMNS,
    MANUAL_DIR,
    TAX_COLUMNS,
    derived_from_prelabel,
    changed_fields,
    form_to_invoice,
    invoice_to_form,
    label_issues,
    load_label,
    load_queue,
    prefill,
    save_label,
)

TOOL_VERSION = "1"
NEW_ITEM_ROWS = 5  # số dòng trống sẵn cho HĐ mới (dòng trống bị bỏ qua khi lưu)

LABELS = {
    "template_code": "Mẫu số (KHMSHDon)",
    "series": "Ký hiệu (KHHDon)",
    "number": "Số hóa đơn",
    "issue_date": "Ngày lập (dd/mm/yyyy)",
    "tax_authority_code": "Mã CQT",
    "seller_name": "Tên người bán",
    "seller_tax_code": "MST người bán",
    "seller_address": "Địa chỉ người bán",
    "buyer_name": "Tên người mua",
    "buyer_tax_code": "MST người mua",
    "buyer_address": "Địa chỉ người mua",
    "payment_method": "Hình thức thanh toán",
    "currency": "Tiền tệ",
    "total_before_tax": "Tổng tiền chưa thuế",
    "total_tax": "Tổng tiền thuế",
    "total_discount": "Tổng chiết khấu",
    "total_payment": "Tổng thanh toán",
}
LONG_FIELDS = {"seller_name", "seller_address", "buyer_name", "buyer_address"}

GUIDE = """
- Nhập **đúng như in trên hóa đơn**; số tiền gõ kiểu VN (`1.234.567`, `82.407,41`), ngày `28/05/2024`.
- Tên, địa chỉ: copy từ khung *Text layer* bên trái cho đỡ sai chính tả.
- Trường **không in nhưng suy ra được** từ số trên HĐ (vd. tiền trước thuế = tổng thanh toán − thuế):
  nhập giá trị suy ra và chọn trường đó ở mục *Trường suy ra*.
- Trường không có và không suy ra được: **để trống**. Không đoán.
- Dòng hàng: *Tính chất* 1 hàng hóa/dịch vụ (mặc định), 2 khuyến mại, 3 chiết khấu, 4 ghi chú. STT trống thì tự đánh số.
- Bảng thuế suất: chỉ nhập dòng có tiền khác 0.
- Báo lỗi ràng buộc mà đối chiếu thấy đúng là HĐ gốc như vậy → tick xác nhận rồi lưu, ghi lý do vào *Ghi chú*.
"""


@st.cache_data
def _manifest() -> pd.DataFrame:
    # Một doc_id có thể xuất hiện nhiều lần (bản trùng ở thư mục khác): giữ dòng đầu = bản gốc
    df = pd.read_csv(config.PROCESSED_DIR / "manifest.csv")
    return df.drop_duplicates("doc_id").set_index("doc_id")


@st.cache_data(max_entries=8)
def _pages(doc_id: str, dpi: int) -> list[bytes]:
    with open_pdf(config.from_project(_manifest().loc[doc_id, "pdf_path"])) as doc:
        return [render_page(doc, i, dpi=dpi) for i in range(len(doc))]


def _text(doc_id: str) -> str:
    p = config.PROCESSED_DIR / "text" / f"{doc_id}.txt"
    return p.read_text(encoding="utf-8") if p.exists() else "(không có text layer)"


def _sidebar() -> tuple[pd.DataFrame, Path, bool]:
    st.sidebar.title("Gán nhãn hóa đơn")
    st.sidebar.text_input("Người gán", key="annotator")
    check_mode = st.sidebar.radio(
        "Chế độ",
        ["Gán nhãn", "Kiểm tra người gán (gán mù HĐ có XML)"],
        help="Chế độ kiểm tra: gán lại các HĐ đã có nhãn XML mà không xem XML, để đo tỉ lệ lỗi nhãn tay.",
    ).startswith("Kiểm tra")
    queue = load_queue(check_mode)
    label_dir = CHECK_DIR if check_mode else MANUAL_DIR

    done = int(queue.done.sum())
    st.sidebar.progress(done / max(len(queue), 1), text=f"Đã gán {done}/{len(queue)}")
    st.sidebar.dataframe(
        queue.groupby("split").done.agg(["sum", "count"]).rename(columns={"sum": "đã gán", "count": "tổng"}),
    )
    splits = st.sidebar.multiselect("Tập", sorted(queue.split.unique()), default=sorted(queue.split.unique()))
    only_todo = st.sidebar.checkbox("Chỉ HĐ chưa gán", value=False)
    view = queue[queue.split.isin(splits)]
    if only_todo:
        view = view[~view.done]
    return view.reset_index(drop=True), label_dir, check_mode


def _pick(view: pd.DataFrame) -> pd.Series | None:
    if view.empty:
        st.info("Không còn hóa đơn nào theo bộ lọc.")
        return None
    ids = list(view.doc_id)
    cur = st.session_state.get("cur_doc")
    idx = ids.index(cur) if cur in ids else 0

    c1, c2, c3 = st.columns([1, 6, 1])
    if c1.button("◀ Trước", disabled=idx == 0):
        idx -= 1
    if c3.button("Sau ▶", disabled=idx >= len(ids) - 1):
        idx += 1
    rows = view.set_index("doc_id")

    def fmt(d: str) -> str:
        r = rows.loc[d]
        order = "" if pd.isna(r.get("label_order")) else f"#{int(r.label_order)} · "
        return f"{order}{r.split} · {d} · {'✓ đã gán' if r.done else 'chưa gán'}"

    doc_id = c2.selectbox("Hóa đơn", ids, index=idx, format_func=fmt, label_visibility="collapsed")
    st.session_state.cur_doc = doc_id
    return view[view.doc_id == doc_id].iloc[0]


def _pdf_panel(doc_id: str) -> None:
    dpi = st.select_slider("Độ phân giải", [90, 110, 130, 160], value=110)
    for i, png in enumerate(_pages(doc_id, dpi), start=1):
        st.image(png, caption=f"Trang {i}", width="stretch")
    with st.expander("Text layer (bấm biểu tượng copy ở góc)"):
        st.code(_text(doc_id), language=None, wrap_lines=True)


def _form_panel(row: pd.Series, label_dir: Path, check_mode: bool) -> None:
    doc_id = row.doc_id
    existing = load_label(doc_id, label_dir)
    prefill_inv, prefill_fields = prefill(row.seller)
    # Chế độ kiểm tra người gán là gán mù nên không nạp nháp của Claude
    draft = None if existing or check_mode else load_label(doc_id, CLAUDE_DIR)
    if existing:
        inv, meta = existing
    elif draft:
        # Mang trường suy ra của nháp vào form (trước đây bị bỏ → meta nhãn duyệt mất dấu vết "derived")
        inv, meta = draft[0], {"derived_fields": derived_from_prelabel(draft[1].get("derived_fields"))}
    else:
        inv, meta = prefill_inv, {}
    header, items, taxes = invoice_to_form(inv)
    if not existing and not draft:
        items = pd.DataFrame([{c: "" for c in ITEM_COLUMNS}] * NEW_ITEM_ROWS, columns=list(ITEM_COLUMNS))

    opened = st.session_state.setdefault("opened_at", {})
    opened.setdefault(doc_id, time.time())

    st.caption(
        f"Tập **{row.split}** · người bán (heuristic) `{row.seller}` · "
        + ("đã có nhãn, đang sửa" if existing else "**nháp của Claude**, đối chiếu từng trường" if draft else "chưa có nhãn")
    )
    if draft and draft[1].get("notes"):
        st.info(f"Ghi chú của Claude: {draft[1]['notes']}")
    with st.expander("Hướng dẫn gán nhãn"):
        st.markdown(GUIDE)

    with st.form(f"form_{doc_id}"):
        values: dict[str, str] = {}
        cols = st.columns(3)
        k = 0
        for f in HEADER_FIELDS:
            if f in LONG_FIELDS or f in AMOUNT_FIELDS:
                continue
            values[f] = cols[k % 3].text_input(LABELS[f], header[f], key=f"{doc_id}:{f}")
            k += 1
        for f in ("seller_name", "seller_address", "buyer_name", "buyer_address"):
            values[f] = st.text_input(LABELS[f], header[f], key=f"{doc_id}:{f}")
        cols = st.columns(4)
        for c, f in zip(cols, AMOUNT_FIELDS):
            values[f] = c.text_input(LABELS[f], header[f], key=f"{doc_id}:{f}")

        st.markdown("**Dòng hàng hóa, dịch vụ**")
        items_ed = st.data_editor(
            items.astype(str),
            num_rows="dynamic",
            width="stretch",
            key=f"{doc_id}:items",
            column_config={
                "line_no": st.column_config.TextColumn("STT", width="small"),
                "kind": st.column_config.SelectboxColumn("Tính chất", options=["", "1", "2", "3", "4"], width="small"),
                "name": st.column_config.TextColumn("Tên hàng hóa, dịch vụ", width="large"),
                "unit": st.column_config.TextColumn("ĐVT", width="small"),
                "quantity": st.column_config.TextColumn("SL", width="small"),
                "unit_price": st.column_config.TextColumn("Đơn giá"),
                "amount": st.column_config.TextColumn("Thành tiền"),
                "tax_rate": st.column_config.TextColumn("Thuế suất", width="small"),
            },
        )
        st.markdown("**Tổng hợp theo thuế suất** (chỉ dòng có tiền khác 0)")
        taxes_ed = st.data_editor(
            taxes.astype(str),
            num_rows="dynamic",
            width="stretch",
            key=f"{doc_id}:taxes",
            column_config={
                "tax_rate": st.column_config.TextColumn("Thuế suất"),
                "taxable_amount": st.column_config.TextColumn("Tiền chịu thuế"),
                "tax_amount": st.column_config.TextColumn("Tiền thuế"),
            },
        )

        derived = st.multiselect(
            "Trường suy ra (không in trên HĐ, tính từ số đã in)",
            [*HEADER_FIELDS, "items", "tax_breakdown"],
            default=[f for f in meta.get("derived_fields", []) if f in (*HEADER_FIELDS, "items", "tax_breakdown")],
            format_func=lambda f: LABELS.get(f, f),
            key=f"{doc_id}:derived",
        )
        notes = st.text_area("Ghi chú", meta.get("notes", ""), key=f"{doc_id}:notes", height=70)
        ack = st.checkbox("Đã đối chiếu: lỗi ràng buộc (nếu có) là do hóa đơn gốc", key=f"{doc_id}:ack")
        b1, b2 = st.columns(2)
        do_check = b1.form_submit_button("Kiểm tra", width="stretch")
        do_save = b2.form_submit_button("Lưu và sang HĐ tiếp", type="primary", width="stretch")

    if not (do_check or do_save):
        return
    new_inv, errors = form_to_invoice(values, pd.DataFrame(items_ed), pd.DataFrame(taxes_ed))
    if errors:
        st.error("Lỗi nhập liệu:\n\n" + "\n".join(f"- {e}" for e in errors))
        return
    issues = label_issues(new_inv)
    if issues:
        st.warning("Vi phạm ràng buộc:\n\n" + "\n".join(f"- `{i.code}` {i.message}" for i in issues))
    else:
        st.success("Không có vi phạm ràng buộc.")
    if not do_save:
        return
    if issues and not ack:
        st.error("Còn vi phạm: sửa lại, hoặc tick xác nhận lỗi do hóa đơn gốc rồi lưu.")
        return
    if not st.session_state.get("annotator"):
        st.error("Nhập tên người gán ở thanh bên trái trước khi lưu.")
        return

    accepted = meta.get("prefilled_fields") if existing else [
        f for f in prefill_fields if getattr(new_inv, f) == getattr(prefill_inv, f)
    ]
    if existing:
        prelabel = {k: meta[k] for k in ("prelabel", "changed_from_prelabel") if k in meta}
    elif draft:
        prelabel = {"prelabel": draft[1].get("annotator", "claude"), "changed_from_prelabel": changed_fields(draft[0], new_inv),
                    "prelabel_derived_fields": draft[1].get("derived_fields", [])}  # fmt: skip
    else:
        prelabel = {}
    save_label(
        doc_id,
        new_inv,
        {
            "annotator": st.session_state.annotator,
            "split": row.split,
            "mode": "check" if check_mode else "label",
            "prefilled_fields": accepted,
            "derived_fields": derived,
            "issues_acknowledged": [i.code for i in issues],
            "notes": notes.strip(),
            "tool_version": TOOL_VERSION,
            **prelabel,
        },
        label_dir=label_dir,
        seconds=time.time() - opened.pop(doc_id),
    )
    st.session_state.advance = True
    st.rerun()


def main() -> None:
    st.set_page_config(page_title="Gán nhãn hóa đơn", layout="wide")
    view, label_dir, check_mode = _sidebar()
    if st.session_state.pop("advance", False):
        # Sau khi lưu: sang HĐ kế tiếp trong danh sách đang lọc
        ids = list(view.doc_id)
        cur = st.session_state.get("cur_doc")
        if cur in ids and ids.index(cur) + 1 < len(ids):
            st.session_state.cur_doc = ids[ids.index(cur) + 1]
        st.toast(f"Đã lưu {cur}")
    row = _pick(view)
    if row is None:
        return
    left, right = st.columns([1.1, 1], gap="medium")
    with left:
        _pdf_panel(row.doc_id)
    with right:
        _form_panel(row, label_dir, check_mode)


main()
