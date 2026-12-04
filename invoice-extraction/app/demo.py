"""Ứng dụng web trích xuất hóa đơn GTGT điện tử dạng PDF (sản phẩm của đồ án).

Chạy:  .venv/Scripts/python -m streamlit run app/demo.py
Tab "Trích xuất": tải PDF (hoặc chọn HĐ mẫu trong tập dev) → chạy phương pháp (mặc định M4) → thông tin chung, dòng hàng,
tổng hợp thuế, trường cần kiểm (vi phạm ràng buộc kế toán), tải JSON / Excel; tùy chọn chạy cả 4 phương pháp trên cùng HĐ.
Tab "So sánh phương pháp": độ chính xác và tốc độ của các phương pháp trên dev / test (từ `reports/compare_methods.csv`).
M4 và M2 cần Ollama + qwen3:4b-instruct-2507-q4_K_M cho file mới; HĐ của bộ dữ liệu dùng lại dự đoán M2 đã lưu.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src import app_core as core  # noqa: E402
from src.eval import metrics  # noqa: E402
from src.ingest.pdf_text import open_pdf, render_page  # noqa: E402
from src.schema import CRITICAL_FIELDS  # noqa: E402

st.set_page_config(page_title="Trích xuất hóa đơn GTGT", page_icon="🧾", layout="wide")

SPLIT_NAMES = {"dev": "Dev", "test_seen": "Người bán đã gặp", "test_unseen": "Người bán mới"}
METHOD_NAMES = {"m1a": "M1a · Mẫu bố cục", "m1b": "M1b · Anchor + regex", "m2_4b_zs": "M2 · Qwen3-4B zero-shot",
                "m2_4b_fs": "M2 · Qwen3-4B few-shot", "m2_8b_zs": "M2 · Qwen3-8B zero-shot",
                "m2_8b_fs": "M2 · Qwen3-8B few-shot", "m4": "M4 · Kết hợp (đề xuất)"}  # fmt: skip


@st.cache_data
def sample_docs() -> pd.DataFrame:
    """HĐ dev có nhãn để thử nhanh (không cần tải file)."""
    sp = pd.read_csv(core.config.DATA_DIR / "splits" / "splits.csv", dtype=str)
    gts, _ = metrics.load_ground_truth()
    m = pd.read_csv(core.config.PROCESSED_DIR / "manifest.csv", dtype=str).drop_duplicates("doc_id")
    d = sp[(sp.split == "dev") & sp.doc_id.isin(gts)].merge(m[["doc_id", "pdf_path", "platform"]], on="doc_id")
    return d.sort_values(["platform", "doc_id"]).reset_index(drop=True)


@st.cache_data
def preview(path: str, page: int) -> bytes:
    with open_pdf(path) as pdf:
        return render_page(pdf, min(page, len(pdf) - 1), dpi=110)


@st.cache_data
def n_pages(path: str) -> int:
    with open_pdf(path) as pdf:
        return len(pdf)


def ground_truth(doc_id: str):
    gts, _ = metrics.load_ground_truth()
    return gts.get(doc_id)


def show_result(res: core.Result) -> None:
    inv = res.invoice
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Thời gian", f"{res.seconds:.2f} s" if res.seconds >= 0.1 else f"{res.seconds * 1000:.0f} ms")
    route = res.stats.get("route")
    c2.metric("Nhánh (M4)", {"rule": "Luật", "llm": "Luật + LLM", "llm_full": "LLM"}.get(route, "—"))
    c3.metric("Mẫu M1a", res.stats.get("template") or "—" if res.method == "m1a" else "—")
    c4.metric("Cảnh báo", len(res.issues))
    if res.cached:
        st.caption("HĐ thuộc bộ dữ liệu: dùng lại kết quả LLM đã chạy (cùng model, temperature 0); thời gian là thời gian đo khi chạy.")
    if res.issues:
        st.warning("**Cần người kiểm:** " + "; ".join(i.message for i in res.issues))
    else:
        st.success("Đủ 7 trường quan trọng và qua mọi ràng buộc kế toán.")

    head = core.header_table(inv, res.flagged)
    st.subheader("Thông tin chung")
    st.dataframe(
        head.style.apply(lambda r: ["background-color: #fde8e1" if r["Cần kiểm"] else "" for _ in r], axis=1),
        hide_index=True, width="stretch", height=36 * (len(head) + 1),
    )  # fmt: skip
    st.subheader(f"Dòng hàng ({len(inv.items)})")
    st.dataframe(core.items_table(inv), hide_index=True, width="stretch")
    st.subheader("Tổng hợp thuế")
    st.dataframe(core.tax_table(inv), hide_index=True, width="stretch")
    d1, d2 = st.columns(2)
    d1.download_button("Tải JSON", inv.model_dump_json(indent=2), f"{res.method}.json", "application/json")
    d2.download_button("Tải Excel bảng kê", core.to_excel(inv, res.issues), f"{res.method}.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")  # fmt: skip


def compare_on_doc(doc, methods: list[str]) -> None:
    """Chạy nhiều phương pháp trên cùng HĐ: 7 trường quan trọng + thời gian; đối chiếu nhãn nếu HĐ có nhãn."""
    gt = ground_truth(doc.doc_id)
    rows, cols = [], {}
    for m in methods:
        with st.spinner(f"Đang chạy {core.METHOD_LABELS[m]}…"):
            try:
                cols[m] = core.run(m, doc)
            except Exception as e:  # noqa: BLE001 — một phương pháp lỗi không chặn các phương pháp khác
                st.error(f"{core.METHOD_LABELS[m]}: {e}")
    for f in CRITICAL_FIELDS:
        row = {"Trường": core.FIELD_LABELS[f]}
        for m, r in cols.items():
            v = getattr(r.invoice, f)
            ok = "" if gt is None else (" ✓" if metrics.norm_value(f, v) == metrics.norm_value(f, getattr(gt, f)) else " ✗")
            row[m.upper()] = ("" if v is None else str(v)) + ok
        rows.append(row)
    rows.append({"Trường": "Số dòng hàng", **{m.upper(): str(len(r.invoice.items)) for m, r in cols.items()}})
    rows.append({"Trường": "Thời gian (s)", **{m.upper(): f"{r.seconds:.3f}" for m, r in cols.items()}})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    if gt is not None:
        st.caption("✓/✗: so với nhãn của HĐ (sau chuẩn hóa, cùng cách chấm của đồ án).")


def tab_extract(method: str, llm_ok: bool) -> None:
    left, right = st.columns([5, 7], gap="large")
    with left:
        up = st.file_uploader("Tải hóa đơn PDF (PDF số theo TT78)", type=["pdf"])
        samples = sample_docs()
        pick = st.selectbox("…hoặc chọn hóa đơn mẫu (tập dev)", ["—"] + [f"{r.doc_id} · {r.platform}" for r in samples.itertuples()])
        data, name = None, None
        if up is not None:
            data, name = up.getvalue(), up.name
        elif pick != "—":
            row = samples.iloc[[f"{r.doc_id} · {r.platform}" for r in samples.itertuples()].index(pick)]
            data, name = core.config.from_project(row.pdf_path).read_bytes(), f"{row.doc_id}.pdf"
        if data is None:
            st.info("Chọn một hóa đơn để bắt đầu.")
            return
        try:
            doc = core.load_pdf(data, name)
        except ValueError as e:
            st.error(str(e))
            return
        pages = n_pages(str(doc.pdf_path))
        page = st.number_input("Trang", 1, pages, 1) - 1 if pages > 1 else 0
        st.image(preview(str(doc.pdf_path), page), width="stretch")
        st.caption(f"Mã tài liệu {doc.doc_id} · nền tảng {doc.platform} · {pages} trang"
                   + (" · có trong bộ dữ liệu" if core.in_dataset(doc.doc_id) else ""))  # fmt: skip
    with right:
        need_llm = method in core.NEEDS_LLM and not core.has_cached_m2(doc.doc_id)
        if need_llm and not llm_ok:
            st.error("Phương pháp này cần Ollama cho file mới. Bật Ollama hoặc chọn M1a / M1b ở thanh bên.")
            return
        compare_all = st.toggle("So sánh 4 phương pháp trên hóa đơn này")
        if compare_all:
            methods = [m for m in ("m1a", "m1b", "m2", "m4") if m not in core.NEEDS_LLM or llm_ok or core.has_cached_m2(doc.doc_id)]
            compare_on_doc(doc, methods)
            return
        with st.spinner("Đang trích xuất…"):
            res = core.run(method, doc)
        show_result(res)


def tab_compare() -> None:
    acc, rt = core.compare_tables()
    if acc.empty:
        st.info("Chưa có kết quả — chạy `python -m src.eval.compare`.")
        return
    st.markdown("**Tỉ lệ hóa đơn đúng cả 7 trường quan trọng** (ký hiệu, số, ngày, MST người bán, 3 tổng tiền). "
                "Mỗi phương pháp chốt trên dev rồi chạy test đúng một lần.")  # fmt: skip
    keep = [m for m in METHOD_NAMES if m in set(acc.method)]
    piv = acc.pivot(index="method", columns="split", values="doc_critical_acc").reindex(keep)
    piv = (piv[[s for s in SPLIT_NAMES if s in piv]] * 100).rename(columns=SPLIT_NAMES)
    piv.index = [METHOD_NAMES[m] for m in piv.index]
    st.dataframe(piv, width="stretch",
                 column_config={c: st.column_config.ProgressColumn(c, format="%.1f%%", min_value=0, max_value=100)
                                for c in piv.columns})  # fmt: skip
    st.markdown("**Dòng hàng (row-F1)**")
    sub = acc[acc.method.isin(keep)].pivot(index="method", columns="split", values="items_row_f1").reindex(keep)
    sub = sub[[s for s in SPLIT_NAMES if s in sub]].rename(columns=SPLIT_NAMES)
    sub.index = [METHOD_NAMES[m] for m in sub.index]
    st.dataframe(sub.style.format("{:.2f}"), width="stretch")
    if not rt.empty:
        st.markdown("**Tốc độ** (trung vị giây / hóa đơn theo phần cứng; M4 dùng lại kết quả M2 khi chấm nên thời gian thật ≈ M2 4B few-shot + M1b)")
        r = rt[rt.method.isin(keep) & (rt.method != "m4")].groupby(["method", "hardware"]).p50_s.median().unstack()
        r.index = [METHOD_NAMES[m] for m in r.index]
        st.dataframe(r.style.format("{:.3f}", na_rep="—"), width="stretch")


def main() -> None:
    st.title("🧾 Trích xuất thông tin hóa đơn GTGT điện tử (PDF)")
    with st.sidebar:
        st.header("Cấu hình")
        method = st.radio("Phương pháp", list(core.METHOD_LABELS), format_func=core.METHOD_LABELS.get)
        llm_ok, msg = core.ollama_ready()
        (st.success if llm_ok else st.warning)(msg)
        st.caption("M1a, M1b chạy CPU. M2, M4 cần Ollama cho file mới (HĐ trong bộ dữ liệu dùng kết quả đã lưu). "
                   "Chỉ hỗ trợ PDF số có lớp chữ.")  # fmt: skip
    t1, t2 = st.tabs(["Trích xuất hóa đơn", "So sánh phương pháp"])
    with t1:
        tab_extract(method, llm_ok)
    with t2:
        tab_compare()


main()
