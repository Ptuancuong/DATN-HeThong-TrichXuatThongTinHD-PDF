"""Web app trích xuất hóa đơn GTGT điện tử (PDF): API (Starlette) + giao diện tĩnh ở `app/web/`.

Chạy:  .venv/Scripts/python -m src.webapp [--port 8000]   → mở http://127.0.0.1:8000
Chỉ chạy trên máy (127.0.0.1): HĐ là dữ liệu thật, M2/M4 cần Ollama local. Lõi xử lý dùng chung `src/app_core.py`
(đúng các lớp phương pháp đã đánh giá). API:
  GET  /api/status                  Ollama + danh sách phương pháp
  GET  /api/samples                 HĐ dev có nhãn để thử nhanh
  POST /api/upload  (multipart)     tải PDF → thông tin tài liệu      POST /api/samples/{doc_id}  chọn HĐ mẫu
  GET  /api/docs/{doc_id}/page/{n}  ảnh PNG trang n (từ 1)
  POST /api/extract  {doc_id, method}   → kết quả trích xuất (bảng, cảnh báo ràng buộc, đối chiếu nhãn nếu có)
  POST /api/compare  {doc_id}           → 4 phương pháp trên cùng HĐ (7 trường quan trọng)
  GET  /api/export/{doc_id}/{method}.xlsx | .json
  GET  /api/benchmark               bảng so sánh từ `reports/compare_methods.csv`, `compare_runtime.csv`
"""
from __future__ import annotations

import argparse
import re
import threading
from functools import lru_cache
from pathlib import Path

import pandas as pd
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from src import app_core as core
from src import config
from src.ingest.pdf_text import open_pdf, render_page
from src.schema import CRITICAL_FIELDS

STATIC_DIR = Path(__file__).resolve().parents[1] / "app" / "web"
DOC_ID = re.compile(r"^[0-9a-f]{12}$")
SPLIT_NAMES = {"dev": "Dev", "test_seen": "Người bán đã gặp", "test_unseen": "Người bán mới"}
BENCH_METHODS = {"m1a": "M1a · Mẫu bố cục", "m1b": "M1b · Anchor + regex", "m2_4b_fs": "M2 · Qwen3-4B few-shot",
                 "m2_8b_fs": "M2 · Qwen3-8B few-shot", "m4": "M4 · Kết hợp (đề xuất)"}  # fmt: skip
ROUTES = {"rule": "Luật", "llm": "Luật + LLM", "llm_full": "LLM"}
COMPARE_METHODS = ("m1a", "m1b", "m2", "m4")

_results: dict[tuple[str, str], core.Result] = {}  # kết quả gần nhất theo (doc_id, phương pháp) để xuất file
_lock = threading.Lock()  # một lượt trích xuất tại một thời điểm (GPU 6 GB chỉ chạy được một model)


# ---------------------------------------------------------------- dữ liệu thuần (test được, không cần HTTP)

@lru_cache(maxsize=1)
def _ground_truth() -> dict:
    from src.eval import metrics

    return metrics.load_ground_truth()[0]


def sample_docs() -> list[dict]:
    """HĐ dev có nhãn (để thử nhanh không cần tải file)."""
    sp = pd.read_csv(config.DATA_DIR / "splits" / "splits.csv", dtype=str)
    m = pd.read_csv(config.PROCESSED_DIR / "manifest.csv", dtype=str).drop_duplicates("doc_id")
    d = sp[(sp.split == "dev") & sp.doc_id.isin(_ground_truth())].merge(m[["doc_id", "pdf_path", "platform"]], on="doc_id")
    d = d.sort_values(["platform", "doc_id"])
    return [{"doc_id": r.doc_id, "platform": r.platform, "pdf_path": r.pdf_path} for r in d.itertuples()]


def doc_info(doc: core.UploadedDocument) -> dict:
    with open_pdf(doc.pdf_path) as pdf:
        pages = len(pdf)
    return {"doc_id": doc.doc_id, "platform": doc.platform, "producer": doc.producer, "pages": pages,
            "in_dataset": core.in_dataset(doc.doc_id), "cached_llm": core.has_cached_m2(doc.doc_id),
            "labeled": doc.doc_id in _ground_truth()}  # fmt: skip


def load_doc(doc_id: str) -> core.UploadedDocument:
    """Đọc lại file đã tải lên (doc_id kiểm định dạng → không thoát khỏi thư mục uploads)."""
    if not DOC_ID.match(doc_id):
        raise ValueError("Mã tài liệu không hợp lệ.")
    path = core.UPLOAD_DIR / f"{doc_id}.pdf"
    if not path.exists():
        raise FileNotFoundError("Chưa tải tài liệu này lên.")
    return core.load_pdf(path.read_bytes(), path.name)


def _fmt(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:,.0f}".replace(",", ".") if v == int(v) else f"{v:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")
    return str(v)


def _match(doc_id: str, field: str, value) -> bool | None:
    """Giá trị có khớp nhãn không (sau chuẩn hóa, cùng cách chấm của đồ án); None nếu HĐ không có nhãn."""
    from src.eval import metrics

    gt = _ground_truth().get(doc_id)
    if gt is None:
        return None
    return metrics.norm_value(field, value) == metrics.norm_value(field, getattr(gt, field))


def result_payload(doc_id: str, res: core.Result) -> dict:
    inv, flagged = res.invoice, res.flagged
    header = [{"field": f, "label": label, "value": _fmt(getattr(inv, f)), "critical": f in CRITICAL_FIELDS,
               "flagged": f in flagged, "match": _match(doc_id, f, getattr(inv, f)) if f in CRITICAL_FIELDS else None}
              for f, label in core.FIELD_LABELS.items()]  # fmt: skip
    items = [{k: (_fmt(v) if k in ("quantity", "unit_price", "amount") else v) for k, v in it.model_dump(mode="json").items()}
             for it in inv.items]  # fmt: skip
    tax = [{k: (_fmt(v) if k != "tax_rate" else v) for k, v in r.model_dump(mode="json").items()} for r in inv.tax_breakdown]
    return {
        "doc_id": doc_id, "method": res.method, "method_label": core.METHOD_LABELS[res.method],
        "seconds": res.seconds, "cached": res.cached,
        "route": ROUTES.get(res.stats.get("route")), "template": res.stats.get("template") or None,
        "issues": [{"code": i.code, "message": i.message, "fields": list(i.fields)} for i in res.issues],
        "header": header, "items": items, "tax": tax,
        "critical_ok": sum(1 for h in header if h["match"]), "labeled": doc_id in _ground_truth(),
    }  # fmt: skip


def compare_payload(doc_id: str, results: dict[str, core.Result], errors: dict[str, str]) -> dict:
    rows = []
    for f in CRITICAL_FIELDS:
        rows.append({"label": core.FIELD_LABELS[f], "cells": {m: {"value": _fmt(getattr(r.invoice, f)),
                     "match": _match(doc_id, f, getattr(r.invoice, f))} for m, r in results.items()}})  # fmt: skip
    summary = {m: {"seconds": r.seconds, "items": len(r.invoice.items), "issues": len(r.issues), "cached": r.cached,
                   "correct": sum(1 for row in rows if row["cells"][m]["match"])} for m, r in results.items()}  # fmt: skip
    return {"methods": [{"key": m, "label": core.METHOD_LABELS[m]} for m in results], "rows": rows, "summary": summary,
            "errors": errors, "labeled": doc_id in _ground_truth()}  # fmt: skip


def benchmark_payload() -> dict:
    """Độ chính xác (HĐ đúng 7 trường), row-F1 dòng hàng theo tập + tốc độ p50 theo phần cứng — số do script sinh."""
    acc, rt = core.compare_tables()
    if acc.empty:
        return {"methods": []}
    out = []
    for m, label in BENCH_METHODS.items():
        a = acc[acc.method == m].set_index("split")
        if a.empty:
            continue
        test = a.loc[[s for s in ("test_seen", "test_unseen") if s in a.index]]
        speed = {}
        if not rt.empty and m != "m4":  # M4 chấm bằng dự đoán M2 đã lưu → thời gian đo không phản ánh thực tế
            speed = rt[rt.method == m].groupby("hardware").p50_s.median().round(4).to_dict()
        out.append({
            "key": m, "label": label,
            "acc": {s: round(float(a.loc[s, "doc_critical_acc"]) * 100, 1) for s in SPLIT_NAMES if s in a.index},
            "row_f1": {s: round(float(a.loc[s, "items_row_f1"]), 2) for s in SPLIT_NAMES if s in a.index},
            "n": {s: int(a.loc[s, "n_docs"]) for s in SPLIT_NAMES if s in a.index},
            "test_combined": round(float((test.doc_critical_acc * test.n_docs).sum() / test.n_docs.sum()) * 100, 1)
            if len(test) else None,
            "speed": speed,
        })  # fmt: skip
    return {"splits": SPLIT_NAMES, "methods": out}


# ---------------------------------------------------------------- HTTP

def _err(msg: str, code: int = 400) -> JSONResponse:
    return JSONResponse({"error": msg}, status_code=code)


async def status(_: Request) -> JSONResponse:
    ok, msg = await run_in_threadpool(core.ollama_ready)
    return JSONResponse({"ollama": ok, "message": msg, "model": core.QWEN_4B,
                         "methods": [{"key": k, "label": v, "needs_llm": k in core.NEEDS_LLM} for k, v in core.METHOD_LABELS.items()]})  # fmt: skip


async def samples(_: Request) -> JSONResponse:
    return JSONResponse([{k: v for k, v in s.items() if k != "pdf_path"} for s in await run_in_threadpool(sample_docs)])


async def upload(request: Request) -> JSONResponse:
    form = await request.form()
    f = form.get("file")
    if f is None or not hasattr(f, "read"):
        return _err("Chưa chọn file.")
    data = await f.read()
    if not data.startswith(b"%PDF"):
        return _err("File không phải PDF.")
    try:
        doc = await run_in_threadpool(core.load_pdf, data, f.filename or "upload.pdf")
    except ValueError as e:
        return _err(str(e))
    return JSONResponse(await run_in_threadpool(doc_info, doc))


async def pick_sample(request: Request) -> JSONResponse:
    doc_id = request.path_params["doc_id"]
    s = next((s for s in await run_in_threadpool(sample_docs) if s["doc_id"] == doc_id), None)
    if s is None:
        return _err("Không có HĐ mẫu này.", 404)
    doc = await run_in_threadpool(core.load_pdf, config.from_project(s["pdf_path"]).read_bytes(), f"{doc_id}.pdf")
    return JSONResponse(await run_in_threadpool(doc_info, doc))


@lru_cache(maxsize=64)
def _page_png(doc_id: str, page: int) -> bytes:
    with open_pdf(core.UPLOAD_DIR / f"{doc_id}.pdf") as pdf:
        return render_page(pdf, max(0, min(page, len(pdf) - 1)), dpi=120)


async def page_image(request: Request) -> Response:
    doc_id, page = request.path_params["doc_id"], request.path_params["page"]
    if not DOC_ID.match(doc_id) or not (core.UPLOAD_DIR / f"{doc_id}.pdf").exists():
        return _err("Không có tài liệu.", 404)
    png = await run_in_threadpool(_page_png, doc_id, page - 1)
    return Response(png, media_type="image/png", headers={"Cache-Control": "max-age=3600"})


def _run(doc_id: str, method: str) -> core.Result:
    doc = load_doc(doc_id)
    if method in core.NEEDS_LLM and not core.has_cached_m2(doc_id) and not core.ollama_ready()[0]:
        raise RuntimeError("Phương pháp này cần Ollama cho file mới. Bật Ollama hoặc chọn M1a / M1b.")
    with _lock:
        res = core.run(method, doc)
    _results[(doc_id, method)] = res
    return res


async def extract(request: Request) -> JSONResponse:
    body = await request.json()
    doc_id, method = str(body.get("doc_id", "")), str(body.get("method", "m4"))
    if method not in core.METHOD_LABELS:
        return _err("Phương pháp không hợp lệ.")
    try:
        res = await run_in_threadpool(_run, doc_id, method)
    except (ValueError, FileNotFoundError, RuntimeError) as e:
        return _err(str(e))
    return JSONResponse(result_payload(doc_id, res))


async def compare(request: Request) -> JSONResponse:
    doc_id = str((await request.json()).get("doc_id", ""))
    results, errors = {}, {}
    for m in COMPARE_METHODS:
        try:
            results[m] = await run_in_threadpool(_run, doc_id, m)
        except (ValueError, FileNotFoundError) as e:
            return _err(str(e))
        except Exception as e:  # noqa: BLE001 — một phương pháp lỗi (vd. thiếu Ollama) không chặn các phương pháp khác
            errors[m] = str(e)
    return JSONResponse(compare_payload(doc_id, results, errors))


async def export(request: Request) -> Response:
    doc_id, method, ext = (request.path_params[k] for k in ("doc_id", "method", "ext"))
    res = _results.get((doc_id, method))
    if res is None:
        if method not in core.METHOD_LABELS:
            return _err("Phương pháp không hợp lệ.")
        try:
            res = await run_in_threadpool(_run, doc_id, method)
        except (ValueError, FileNotFoundError, RuntimeError) as e:
            return _err(str(e))
    name = f"hoadon_{doc_id}_{method}"
    if ext == "json":
        return Response(res.invoice.model_dump_json(indent=2), media_type="application/json",
                        headers={"Content-Disposition": f'attachment; filename="{name}.json"'})  # fmt: skip
    if ext == "xlsx":
        data = await run_in_threadpool(core.to_excel, res.invoice, res.issues)
        return Response(data, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'attachment; filename="{name}.xlsx"'})  # fmt: skip
    return _err("Định dạng không hỗ trợ.", 404)


async def benchmark(_: Request) -> JSONResponse:
    return JSONResponse(await run_in_threadpool(benchmark_payload))


NO_CACHE = {"Cache-Control": "no-cache"}


def index_html() -> str:
    """index.html với `?v=<mtime>` sau style.css / app.js: sửa giao diện xong, trình duyệt không dùng lại bản cũ."""
    v = int(max((STATIC_DIR / f).stat().st_mtime for f in ("style.css", "app.js")))
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    return html.replace("/static/style.css", f"/static/style.css?v={v}").replace("/static/app.js", f"/static/app.js?v={v}")


async def index(_: Request) -> HTMLResponse:
    return HTMLResponse(index_html(), headers=NO_CACHE)


class NoCacheStatic(StaticFiles):
    """File tĩnh luôn hỏi lại máy chủ (304 nếu không đổi) thay vì dùng bản trong bộ nhớ đệm trình duyệt."""

    async def get_response(self, path, scope):
        resp = await super().get_response(path, scope)
        resp.headers.update(NO_CACHE)
        return resp


app = Starlette(routes=[
    Route("/", index),
    Route("/api/status", status),
    Route("/api/samples", samples),
    Route("/api/samples/{doc_id}", pick_sample, methods=["POST"]),
    Route("/api/upload", upload, methods=["POST"]),
    Route("/api/docs/{doc_id}/page/{page:int}", page_image),
    Route("/api/extract", extract, methods=["POST"]),
    Route("/api/compare", compare, methods=["POST"]),
    Route("/api/export/{doc_id}/{method}.{ext}", export),
    Route("/api/benchmark", benchmark),
    Mount("/static", NoCacheStatic(directory=STATIC_DIR), name="static"),
])  # fmt: skip


def main() -> None:
    import uvicorn

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    print(f"Mở http://127.0.0.1:{args.port}")
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
