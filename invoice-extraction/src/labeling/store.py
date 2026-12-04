"""Lưu/đọc nhãn tay và chuyển đổi giữa form nhập liệu và `Invoice` (phần logic của app gán nhãn).

Nhãn tay cùng định dạng với nhãn XML (`Invoice.model_dump_json`) để runner đánh giá đọc chung.
Nguồn gốc từng trường để riêng ở file meta, không trộn vào nhãn:
  data/labels/manual/<doc_id>.json        nhãn theo schema `Invoice`
  data/labels/manual/<doc_id>.meta.json   người gán, thời gian, trường điền sẵn, trường suy ra, lỗi đã xác nhận, ghi chú
  data/labels/manual_check/               gán lại mù các HĐ đã có nhãn XML, để đo độ chính xác người gán

Quy ước gán nhãn:
  - Nhãn là giá trị thật của hóa đơn (như XML). Trường không in nhưng suy ra được từ số in trên HĐ
    (vd. tiền trước thuế = tổng thanh toán − tiền thuế) thì nhập giá trị suy ra và đánh dấu "derived".
  - Trường không có trên HĐ và không suy ra được thì để trống (null). Không đoán.
  - Dòng thuế suất chỉ nhập dòng có tiền khác 0 (mẫu in sẵn mọi thuế suất thì bỏ dòng toàn 0).
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import pandas as pd

from src import config
from src.normalize import clean_text, normalize_tax_code, normalize_tax_rate, parse_amount, parse_date
from src.schema import Invoice, LineItem, TaxBreakdown
from src.validation.rules import Issue, check_invoice

MANUAL_DIR = config.LABELS_DIR / "manual"
CHECK_DIR = config.LABELS_DIR / "manual_check"

TEXT_FIELDS = (
    "template_code", "series", "number", "tax_authority_code",
    "seller_name", "seller_address", "buyer_name", "buyer_address", "payment_method", "currency",
)  # fmt: skip
TAX_CODE_FIELDS = ("seller_tax_code", "buyer_tax_code")
AMOUNT_FIELDS = ("total_before_tax", "total_tax", "total_discount", "total_payment")
# Thứ tự hiện trong form (gần thứ tự in trên hóa đơn)
HEADER_FIELDS = (
    "template_code", "series", "number", "issue_date", "tax_authority_code",
    "seller_name", "seller_tax_code", "seller_address",
    "buyer_name", "buyer_tax_code", "buyer_address", "payment_method", "currency",
    *AMOUNT_FIELDS,
)  # fmt: skip
ITEM_COLUMNS = ("line_no", "kind", "name", "unit", "quantity", "unit_price", "amount", "tax_rate")
TAX_COLUMNS = ("tax_rate", "taxable_amount", "tax_amount")
CRITICAL_REQUIRED = ("series", "number", "issue_date", "seller_tax_code", "total_payment")


# ---------------------------------------------------------------- hàng đợi

def load_queue(check_mode: bool = False) -> pd.DataFrame:
    """HĐ cần gán theo `data/splits/splits.csv`, sắp theo `label_order`; cột `done` = đã có file nhãn.

    `check_mode=True`: hàng đợi là các HĐ đã có nhãn XML (gán lại mù để đo độ chính xác người gán).
    """
    splits = pd.read_csv(config.DATA_DIR / "splits" / "splits.csv", dtype={"seller": str, "seller_group": str})
    if check_mode:
        q = splits[splits.label_source == "xml"].sort_values("doc_id")
    else:
        q = splits[splits.label_source == "manual"].sort_values("label_order")
    label_dir = CHECK_DIR if check_mode else MANUAL_DIR
    q = q.assign(done=[(label_dir / f"{d}.json").exists() for d in q.doc_id])
    return q.reset_index(drop=True)


# ---------------------------------------------------------------- điền sẵn

def prefill(seller_tax_code: str | None = None) -> tuple[Invoice, list[str]]:
    """Chỉ điền giá trị cố định của người mua và MST người bán đoán bằng heuristic (`doc_info`).

    Không dùng phương pháp trích xuất nào để điền nháp, tránh nhãn nghiêng về phương pháp đó.
    """
    inv = Invoice(buyer_name=config.BUYER_NAME, buyer_tax_code=config.BUYER_TAX_CODE, currency="VND")
    fields = ["buyer_name", "buyer_tax_code", "currency"]
    if seller_tax_code:
        inv.seller_tax_code = normalize_tax_code(seller_tax_code)
        fields.append("seller_tax_code")
    return inv, fields


# ---------------------------------------------------------------- form <-> Invoice

def fmt_amount(x: float | None) -> str:
    """Số → chuỗi định dạng VN để hiện trong form: 500092 → "500.092", 82407.41 → "82.407,41"."""
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return ""
    if float(x).is_integer():
        return f"{int(x):,}".replace(",", ".")
    whole, frac = f"{x:,.6f}".rstrip("0").split(".")
    return whole.replace(",", ".") + ("," + frac if frac else "")


def invoice_to_form(inv: Invoice) -> tuple[dict[str, str], pd.DataFrame, pd.DataFrame]:
    """`Invoice` → (giá trị header dạng chuỗi, bảng dòng hàng, bảng thuế suất) để hiện trong form."""
    header = {}
    for f in HEADER_FIELDS:
        v = getattr(inv, f)
        header[f] = fmt_amount(v) if f in AMOUNT_FIELDS else ("" if v is None else str(v))
    items = pd.DataFrame(
        [
            {
                "line_no": "" if it.line_no is None else str(it.line_no),
                "kind": "" if it.kind is None else str(it.kind),
                "name": it.name or "",
                "unit": it.unit or "",
                "quantity": fmt_amount(it.quantity),
                "unit_price": fmt_amount(it.unit_price),
                "amount": fmt_amount(it.amount),
                "tax_rate": it.tax_rate or "",
            }
            for it in inv.items
        ],
        columns=list(ITEM_COLUMNS),
    )
    taxes = pd.DataFrame(
        [
            {"tax_rate": t.tax_rate or "", "taxable_amount": fmt_amount(t.taxable_amount), "tax_amount": fmt_amount(t.tax_amount)}
            for t in inv.tax_breakdown
        ],
        columns=list(TAX_COLUMNS),
    )
    return header, items, taxes


def _blank(v) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == ""


def _amount(v, where: str, errors: list[str]) -> float | None:
    if _blank(v):
        return None
    x = parse_amount(str(v).strip())
    if x is None:
        errors.append(f"{where}: không đọc được số '{v}'")
    return x


def _rate(v, where: str, errors: list[str]) -> str | None:
    if _blank(v):
        return None
    r = normalize_tax_rate(str(v))
    if r is None:
        errors.append(f"{where}: không đọc được thuế suất '{v}' (vd. 8%, 10%, KCT, KKKNT)")
    return r


def _int(v, where: str, errors: list[str]) -> int | None:
    if _blank(v):
        return None
    try:
        return int(str(v).strip())
    except ValueError:
        errors.append(f"{where}: phải là số nguyên, nhận '{v}'")
        return None


def form_to_invoice(header: dict, items: pd.DataFrame, taxes: pd.DataFrame) -> tuple[Invoice | None, list[str]]:
    """Form → `Invoice`, chuẩn hóa qua `src/normalize.py`. Trả về (invoice, lỗi nhập liệu).

    Dòng hàng/thuế bỏ trống toàn bộ thì bỏ qua. STT trống ở dòng không phải ghi chú được đánh số tiếp theo;
    tính chất trống mặc định 1 (hàng hóa, dịch vụ).
    """
    errors: list[str] = []
    data: dict = {}
    for f in TEXT_FIELDS:
        data[f] = None if _blank(header.get(f)) else clean_text(str(header[f]))
    for f in TAX_CODE_FIELDS:
        v = header.get(f)
        data[f] = None if _blank(v) else normalize_tax_code(str(v))
        if not _blank(v) and data[f] is None:
            errors.append(f"{f}: MST không hợp lệ '{v}'")
    for f in AMOUNT_FIELDS:
        data[f] = _amount(header.get(f), f, errors)
    d = header.get("issue_date")
    data["issue_date"] = None if _blank(d) else parse_date(str(d).strip())
    if not _blank(d) and data["issue_date"] is None:
        errors.append(f"issue_date: không đọc được ngày '{d}' (dùng 28/05/2024 hoặc 2024-05-28)")

    line_items: list[LineItem] = []
    next_no = 1
    for i, row in enumerate(items.to_dict("records"), start=1):
        if all(_blank(row.get(c)) for c in ITEM_COLUMNS):
            continue
        where = f"dòng hàng {i}"
        kind = _int(row.get("kind"), where + " (tính chất)", errors) or 1
        line_no = _int(row.get("line_no"), where + " (STT)", errors)
        if line_no is None and kind != 4:
            line_no = next_no
        if line_no is not None:
            next_no = line_no + 1
        line_items.append(
            LineItem(
                line_no=line_no,
                kind=kind,
                name=None if _blank(row.get("name")) else clean_text(str(row["name"])),
                unit=None if _blank(row.get("unit")) else clean_text(str(row["unit"])),
                quantity=_amount(row.get("quantity"), where + " (SL)", errors),
                unit_price=_amount(row.get("unit_price"), where + " (đơn giá)", errors),
                amount=_amount(row.get("amount"), where + " (thành tiền)", errors),
                tax_rate=_rate(row.get("tax_rate"), where + " (thuế suất)", errors),
            )
        )

    breakdown: list[TaxBreakdown] = []
    for i, row in enumerate(taxes.to_dict("records"), start=1):
        if all(_blank(row.get(c)) for c in TAX_COLUMNS):
            continue
        where = f"dòng thuế {i}"
        breakdown.append(
            TaxBreakdown(
                tax_rate=_rate(row.get("tax_rate"), where + " (thuế suất)", errors),
                taxable_amount=_amount(row.get("taxable_amount"), where + " (chịu thuế)", errors),
                tax_amount=_amount(row.get("tax_amount"), where + " (tiền thuế)", errors),
            )
        )

    if errors:
        return None, errors
    return Invoice(**data, items=line_items, tax_breakdown=breakdown), []


def changed_fields(before: Invoice, after: Invoice) -> list[str]:
    """Các trường người duyệt đã sửa so với nhãn nháp ("items"/"tax_breakdown" nếu bảng khác)."""
    return [f for f in (*HEADER_FIELDS, "items", "tax_breakdown") if getattr(before, f) != getattr(after, f)]


DERIVED_OPTIONS = (*HEADER_FIELDS, "items", "tax_breakdown")


def derived_from_prelabel(fields: list[str] | None) -> list[str]:
    """Trường suy ra của nháp → lựa chọn trong form ("items.tax_rate" → "items"), giữ thứ tự, bỏ trùng.
    Danh sách gốc chi tiết được lưu riêng ở meta (`prelabel_derived_fields`)."""
    out: list[str] = []
    for f in fields or []:
        f = f.split(".")[0]
        if f in DERIVED_OPTIONS and f not in out:
            out.append(f)
    return out


def backfill_derived(manual_dir: Path = MANUAL_DIR, draft_dir: Path | None = None, stamp: str = "") -> list[str]:
    """Bổ sung trường suy ra từ nháp vào meta nhãn đã duyệt (app trước 26/11 bỏ mất khi lưu).

    Chỉ áp cho HĐ người duyệt **không sửa trường nào** (`changed_from_prelabel` rỗng) — khi đó nhãn trùng nháp nên đánh dấu
    suy ra của nháp vẫn đúng. Chỉ thêm khóa vào `.meta.json`, không đụng file nhãn. Trả về các doc_id đã bổ sung."""
    if draft_dir is None:
        from src.labeling.claude_import import CLAUDE_DIR as draft_dir
    done = []
    for mp in sorted(manual_dir.glob("*.meta.json")):
        meta = json.loads(mp.read_text(encoding="utf-8"))
        dp = draft_dir / mp.name
        if not meta.get("prelabel") or meta.get("changed_from_prelabel") or "prelabel_derived_fields" in meta or not dp.exists():
            continue
        orig = json.loads(dp.read_text(encoding="utf-8")).get("derived_fields", [])
        meta["prelabel_derived_fields"] = orig
        if not meta.get("derived_fields"):
            meta["derived_fields"] = derived_from_prelabel(orig)
        meta["derived_backfilled"] = stamp or datetime.now().isoformat(timespec="seconds")
        mp.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        done.append(mp.name.removesuffix(".meta.json"))
    return done


def label_issues(inv: Invoice) -> list[Issue]:
    """Ràng buộc kế toán dùng chung + kiểm tra riêng cho nhãn (thiếu trường quan trọng)."""
    issues = check_invoice(inv, expected_buyer_tax_code=config.BUYER_TAX_CODE)
    for f in CRITICAL_REQUIRED:
        if getattr(inv, f) is None:
            issues.append(Issue("missing_critical", f"Chưa nhập {f}", (f,)))
    return issues


# ---------------------------------------------------------------- đọc / ghi

def label_path(doc_id: str, label_dir: Path = MANUAL_DIR) -> Path:
    return label_dir / f"{doc_id}.json"


def load_label(doc_id: str, label_dir: Path = MANUAL_DIR) -> tuple[Invoice, dict] | None:
    p = label_path(doc_id, label_dir)
    if not p.exists():
        return None
    inv = Invoice.model_validate_json(p.read_text(encoding="utf-8"))
    meta_p = p.with_suffix(".meta.json")
    meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
    return inv, meta


def save_label(doc_id: str, inv: Invoice, meta: dict, label_dir: Path = MANUAL_DIR, seconds: float = 0.0) -> Path:
    """Ghi nhãn + meta. Thời gian gán cộng dồn qua các lần sửa; `created_at` giữ lần đầu."""
    label_dir.mkdir(parents=True, exist_ok=True)
    p = label_path(doc_id, label_dir)
    old = load_label(doc_id, label_dir)
    old_meta = old[1] if old else {}
    now = datetime.now().isoformat(timespec="seconds")
    meta = {
        **meta,
        "doc_id": doc_id,
        "created_at": old_meta.get("created_at", now),
        "updated_at": now,
        "seconds_spent": round(old_meta.get("seconds_spent", 0.0) + seconds, 1),
        "n_saves": old_meta.get("n_saves", 0) + 1,
    }
    p.write_text(inv.model_dump_json(indent=2), encoding="utf-8")
    p.with_suffix(".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return p
