"""Độ đo so sánh `Invoice` dự đoán với nhãn chuẩn (dùng chung cho mọi phương pháp và cho kiểm tra nhãn).

Cấp trường (header):
  - Mọi giá trị qua chuẩn hóa (`src/normalize.py`) rồi so khớp tuyệt đối. Mỗi (HĐ, trường) có một trạng thái:
      tp  hai phía có giá trị và khớp        tn  hai phía đều trống
      fn  nhãn có, dự đoán trống              fp  nhãn trống, dự đoán có
      wrong  hai phía có giá trị nhưng khác (tính là cả fp lẫn fn)
    Precision = tp / số dự đoán có giá trị; Recall = tp / số nhãn có giá trị; Accuracy = (tp + tn) / số HĐ.
  - Tên/địa chỉ/hình thức thanh toán: thêm ANLS (1 − khoảng cách Levenshtein chuẩn hóa, = 0 nếu khoảng cách ≥ 0.5).
  - Quy ước: `total_discount` 0 ≡ trống; số HĐ bỏ số 0 đứng đầu; số tiền so tới 2 chữ số thập phân.
Cấp bảng (items, tax_breakdown): ghép dòng dự đoán–nhãn bằng thuật toán Hungarian theo độ giống dòng,
  bỏ cặp giống < MATCH_MIN; row P/R/F1 tính trên dòng khớp **mọi ô**, cell P/R tính trên số ô khớp.
  Dòng `tax_breakdown` có tiền chịu thuế và tiền thuế đều 0 (mẫu in sẵn mọi thuế suất) bị bỏ ở cả hai phía.
Cấp hóa đơn: đúng toàn bộ `CRITICAL_FIELDS`; qua ràng buộc kế toán (`src/validation/rules.py`);
  tỉ lệ hallucination = trường dự đoán có giá trị nhưng không tìm thấy trong text layer gốc (nếu truyền text).
  Lưu ý: trường suy ra (vd. tiền trước thuế không in) cũng bị tính là "không tìm thấy" → đọc kèm nhãn.

Chạy:  python -m src.eval.metrics --pred <thư mục JSON dự đoán> --name <tên PP> [--split test_seen test_unseen]
Đầu ra: reports/eval_<name>.md (bảng theo tập) + reports/eval_<name>_fields.csv (chi tiết từng HĐ × trường)
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pandas as pd
from rapidfuzz.distance import Levenshtein

from src import config
from src.normalize import (
    _ISO_DATE,
    _NUM_DATE,
    _VI_DATE,
    clean_text,
    normalize_name,
    normalize_tax_code,
    normalize_tax_rate,
    parse_amount,
    parse_date,
)
from src.schema import CRITICAL_FIELDS, Invoice
from src.validation.rules import check_invoice

ID_FIELDS = ("template_code", "series", "number", "tax_authority_code", "currency")
DATE_FIELDS = ("issue_date",)
TAX_CODE_FIELDS = ("seller_tax_code", "buyer_tax_code")
AMOUNT_FIELDS = ("total_before_tax", "total_tax", "total_discount", "total_payment")
TEXT_FIELDS = ("seller_name", "seller_address", "buyer_name", "buyer_address", "payment_method")
HEADER_FIELDS = (*ID_FIELDS, *DATE_FIELDS, *TAX_CODE_FIELDS, *TEXT_FIELDS, *AMOUNT_FIELDS)

ITEM_COLUMNS = ("kind", "name", "unit", "quantity", "unit_price", "amount", "tax_rate")
TAX_COLUMNS = ("tax_rate", "taxable_amount", "tax_amount")
ANLS_TAU = 0.5
MATCH_MIN = 0.5  # độ giống dòng tối thiểu để coi là một cặp

LABEL_DIRS = {"xml": config.LABELS_DIR / "xml", "manual": config.LABELS_DIR / "manual", "claude": config.LABELS_DIR / "claude"}


# ---------------------------------------------------------------- chuẩn hóa giá trị

def _num(x: float | None, nd: int = 2) -> float | None:
    return None if x is None else round(float(x), nd)


def norm_value(fname: str, v) -> object:
    """Giá trị chuẩn hóa của một trường header để so khớp tuyệt đối (None = trống)."""
    if v is None:
        return None
    if fname in DATE_FIELDS:
        return parse_date(v) if not isinstance(v, date) else v
    if fname in TAX_CODE_FIELDS:
        return normalize_tax_code(str(v))
    if fname in AMOUNT_FIELDS:
        x = _num(parse_amount(v))
        return None if fname == "total_discount" and not x else x
    if fname in TEXT_FIELDS:
        return normalize_name(str(v))
    t = clean_text(str(v))
    if not t:
        return None
    t = re.sub(r"\s", "", t.upper())
    if fname == "number":
        t = t.lstrip("0") or "0"
    return t


def anls(gt: str | None, pred: str | None, tau: float = ANLS_TAU) -> float | None:
    """ANLS một cặp (đã chuẩn hóa). None nếu cả hai trống (không tính vào trung bình)."""
    if gt is None and pred is None:
        return None
    if gt is None or pred is None:
        return 0.0
    d = Levenshtein.normalized_distance(gt, pred)
    return 1.0 - d if d < tau else 0.0


def field_status(g, p) -> str:
    if g is None and p is None:
        return "tn"
    if p is None:
        return "fn"
    if g is None:
        return "fp"
    return "tp" if g == p else "wrong"


# ---------------------------------------------------------------- ghép dòng bảng

def hungarian(cost: list[list[float]]) -> list[tuple[int, int]]:
    """Ghép cực tiểu tổng chi phí trên ma trận n×m bất kỳ (đệm thành vuông). Trả về [(hàng, cột)]."""
    n, m = len(cost), len(cost[0]) if cost else 0
    k = max(n, m)
    if k == 0:
        return []
    big = max((c for row in cost for c in row), default=0.0) + 1.0
    a = [[cost[i][j] if i < n and j < m else big for j in range(k)] for i in range(k)]
    inf = float("inf")
    u, v, p, way = [0.0] * (k + 1), [0.0] * (k + 1), [0] * (k + 1), [0] * (k + 1)
    for i in range(1, k + 1):
        p[0], j0 = i, 0
        minv, used = [inf] * (k + 1), [False] * (k + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = p[j0], inf, 0
            for j in range(1, k + 1):
                if not used[j]:
                    cur = a[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(k + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
    return sorted((p[j] - 1, j - 1) for j in range(1, k + 1) if p[j] and p[j] - 1 < n and j - 1 < m)


def _norm_cell(col: str, v):
    if v is None:
        return None
    if col in ("name", "unit"):
        return normalize_name(str(v))
    if col == "tax_rate":
        return normalize_tax_rate(v)
    if col == "kind":
        return int(v)
    return _num(v, 3)


def _rows(objs, cols: tuple[str, ...]) -> list[tuple]:
    return [tuple(_norm_cell(c, getattr(o, c)) for c in cols) for o in objs]


def _row_sim(g: tuple, p: tuple, cols: tuple[str, ...]) -> float:
    s = 0.0
    for c, a, b in zip(cols, g, p):
        if c == "name" and a is not None and b is not None:
            s += Levenshtein.normalized_similarity(a, b)
        else:
            s += float(a == b)
    return s / len(cols)


@dataclass
class TableScore:
    n_gt: int = 0
    n_pred: int = 0
    rows_exact: int = 0  # cặp khớp mọi ô
    cells_ok: int = 0
    n_cols: int = 0
    pairs: list[tuple[int, int]] = field(default_factory=list)


def score_table(gt_rows: list[tuple], pred_rows: list[tuple], cols: tuple[str, ...]) -> TableScore:
    sc = TableScore(n_gt=len(gt_rows), n_pred=len(pred_rows), n_cols=len(cols))
    if not gt_rows or not pred_rows:
        return sc
    sim = [[_row_sim(g, p, cols) for p in pred_rows] for g in gt_rows]
    for i, j in hungarian([[1.0 - s for s in row] for row in sim]):
        if sim[i][j] < MATCH_MIN:
            continue
        sc.pairs.append((i, j))
        ok = sum(a == b for a, b in zip(gt_rows[i], pred_rows[j]))
        sc.cells_ok += ok
        sc.rows_exact += ok == len(cols)
    return sc


def _tax_rows(inv: Invoice) -> list[tuple]:
    rows = _rows(inv.tax_breakdown, TAX_COLUMNS)
    return [r for r in rows if (r[1] or 0) != 0 or (r[2] or 0) != 0]


# ---------------------------------------------------------------- hallucination

_NUM_TOKEN = re.compile(r"\d[\d.,]*\d|\d")


def _tokens(s: str) -> list[str]:
    return re.split(r"[\s/\-]+", normalize_name(s) or "")


@dataclass
class SourceIndex:
    """Chỉ mục text layer để kiểm tra giá trị dự đoán có xuất hiện trong tài liệu gốc hay không."""

    compact: str  # chữ hoa, bỏ khoảng trắng
    tokens: set[str]  # token của normalize_name (tên/địa chỉ hay bị text layer chèn nhãn vào giữa)
    amounts: set[float]
    dates: set[date]

    @classmethod
    def from_text(cls, text: str) -> SourceIndex:
        t = clean_text(text) or ""
        amounts = set()
        for tok in _NUM_TOKEN.findall(t):
            for sep in (",", "."):  # "382,320" có thể là định dạng EN: ghi nhận cả hai cách đọc
                x = parse_amount(tok, decimal_sep=sep)
                if x is not None:
                    amounts.add(round(x, 2))
        dates = set()
        for pattern, order in ((_ISO_DATE, "ymd"), (_VI_DATE, "dmy"), (_NUM_DATE, "dmy")):
            for m in pattern.finditer(t):
                a, b, c = map(int, m.groups())
                y, mo, d = (a, b, c) if order == "ymd" else (c, b, a)
                try:
                    dates.add(date(y, mo, d))
                except ValueError:
                    pass
        return cls(
            compact=re.sub(r"\s", "", t.upper()),
            tokens=set(_tokens(t)),
            amounts=amounts,
            dates=dates,
        )

    def supports(self, fname: str, v) -> bool:
        if v is None:
            return True
        if fname in DATE_FIELDS:
            return v in self.dates
        if fname in AMOUNT_FIELDS:
            return v == 0 or v in self.amounts
        if fname in TAX_CODE_FIELDS:
            return str(v).replace("-", "") in re.sub(r"[-‐–]", "", self.compact)
        if fname in TEXT_FIELDS:
            # token có trong text, hoặc là chuỗi con (text layer hay dính từ: "Hà NộiMã số thuế")
            return all(tok in self.tokens or tok in self.compact for tok in _tokens(str(v)))
        if fname == "currency":
            return True  # thường không in, mặc định VND
        return str(v) in self.compact


# ---------------------------------------------------------------- đánh giá một tập

@dataclass
class EvalResult:
    fields: pd.DataFrame  # doc_id, field, status, anls, supported
    docs: pd.DataFrame  # doc_id, critical_ok, valid, + đếm bảng
    groups: dict[str, str] = field(default_factory=dict)

    def field_table(self, doc_ids=None) -> pd.DataFrame:
        f = self.fields if doc_ids is None else self.fields[self.fields.doc_id.isin(doc_ids)]
        out = []
        for name in HEADER_FIELDS:
            s = f[f.field == name].status.value_counts()
            tp, tn, fp, fn, wr = (int(s.get(k, 0)) for k in ("tp", "tn", "fp", "fn", "wrong"))
            n_pred, n_gt, n = tp + fp + wr, tp + fn + wr, tp + tn + fp + fn + wr
            prec = tp / n_pred if n_pred else None
            rec = tp / n_gt if n_gt else None
            f1 = 2 * prec * rec / (prec + rec) if prec and rec else (0.0 if n_pred or n_gt else None)
            a = f[(f.field == name) & f.anls.notna()].anls
            out.append({
                "field": name, "n": n, "n_gt": n_gt, "acc": (tp + tn) / n if n else None,
                "precision": prec, "recall": rec, "f1": f1,
                "anls": a.mean() if name in TEXT_FIELDS and len(a) else None,
            })  # fmt: skip
        return pd.DataFrame(out)

    def summary(self, doc_ids=None) -> dict:
        d = self.docs if doc_ids is None else self.docs[self.docs.doc_id.isin(doc_ids)]
        f = self.fields if doc_ids is None else self.fields[self.fields.doc_id.isin(doc_ids)]
        if d.empty:
            return {"n_docs": 0}

        def pr(ok, n_pred, n_gt):
            p = ok / n_pred if n_pred else None
            r = ok / n_gt if n_gt else None
            return p, r, (2 * p * r / (p + r) if p and r else 0.0 if (n_pred or n_gt) else None)

        out = {"n_docs": len(d), "doc_critical_acc": d.critical_ok.mean(), "valid_rate": d.valid.mean()}
        crit = f[f.field.isin(CRITICAL_FIELDS)]
        out["critical_field_acc"] = crit.status.isin(["tp", "tn"]).mean()
        hdr = f.status.isin(["tp", "tn"])
        out["header_field_acc"] = hdr.mean()
        for t, ncol in (("items", len(ITEM_COLUMNS)), ("tax", len(TAX_COLUMNS))):
            ng, npd = d[f"{t}_n_gt"].sum(), d[f"{t}_n_pred"].sum()
            out[f"{t}_row_p"], out[f"{t}_row_r"], out[f"{t}_row_f1"] = pr(d[f"{t}_rows_exact"].sum(), npd, ng)
            out[f"{t}_cell_p"], out[f"{t}_cell_r"], out[f"{t}_cell_f1"] = pr(d[f"{t}_cells_ok"].sum(), npd * ncol, ng * ncol)
        if f.supported.notna().any():
            filled = f[f.supported.notna()]
            out["hallucination_rate"] = 1.0 - filled.supported.astype(bool).mean()
        return out


def evaluate(
    preds: dict[str, Invoice | None],
    gts: dict[str, Invoice],
    texts: dict[str, str] | None = None,
) -> EvalResult:
    """So sánh dự đoán với nhãn trên các doc_id của `gts`. Dự đoán thiếu/None (PP lỗi) = mọi trường trống."""
    frows, drows = [], []
    for doc_id, gt in gts.items():
        pred = preds.get(doc_id) or Invoice(currency=None)
        src = SourceIndex.from_text(texts[doc_id]) if texts and doc_id in texts else None
        critical_ok = True
        for name in HEADER_FIELDS:
            g, p = norm_value(name, getattr(gt, name)), norm_value(name, getattr(pred, name))
            st = field_status(g, p)
            if name in CRITICAL_FIELDS and st not in ("tp", "tn"):
                critical_ok = False
            frows.append({
                "doc_id": doc_id, "field": name, "status": st, "gt": g, "pred": p,
                "anls": anls(g, p) if name in TEXT_FIELDS else None,
                "supported": None if src is None or p is None else src.supports(name, p),
            })  # fmt: skip
        items = score_table(_rows(gt.items, ITEM_COLUMNS), _rows(pred.items, ITEM_COLUMNS), ITEM_COLUMNS)
        tax = score_table(_tax_rows(gt), _tax_rows(pred), TAX_COLUMNS)
        row = {"doc_id": doc_id, "critical_ok": critical_ok, "valid": doc_id in preds and preds[doc_id] is not None
               and not check_invoice(pred, expected_buyer_tax_code=config.BUYER_TAX_CODE)}  # fmt: skip
        for t, sc in (("items", items), ("tax", tax)):
            row |= {f"{t}_n_gt": sc.n_gt, f"{t}_n_pred": sc.n_pred, f"{t}_rows_exact": sc.rows_exact, f"{t}_cells_ok": sc.cells_ok}
        drows.append(row)
    return EvalResult(fields=pd.DataFrame(frows), docs=pd.DataFrame(drows))


# ---------------------------------------------------------------- nạp nhãn / dự đoán

def load_dir(label_dir: Path) -> dict[str, Invoice]:
    """Mọi `<doc_id>.json` (không tính .meta.json) trong thư mục → {doc_id: Invoice}."""
    out = {}
    for p in sorted(label_dir.glob("*.json")):
        if p.name.endswith(".meta.json") or p.name.startswith("_"):  # _run.json: thông tin lượt chạy
            continue
        out[p.stem] = Invoice.model_validate_json(p.read_text(encoding="utf-8"))
    return out


def load_ground_truth(allow_draft: bool = False) -> tuple[dict[str, Invoice], dict[str, str]]:
    """Nhãn chuẩn theo `splits.csv`: XML ưu tiên, rồi nhãn đã duyệt (manual).

    `allow_draft=True`: HĐ chưa duyệt dùng tạm nháp Claude (chỉ để chạy thử pipeline, không đưa số vào báo cáo).
    Trả về (nhãn, nguồn nhãn từng HĐ).
    """
    splits = load_splits()
    wanted = set(splits[splits.label_source != "none"].doc_id)
    gts, source = {}, {}
    order = ["xml", "manual"] + (["claude"] if allow_draft else [])
    for src in order:
        for doc_id, inv in load_dir(LABEL_DIRS[src]).items():
            if doc_id in wanted and doc_id not in gts:
                gts[doc_id], source[doc_id] = inv, src
    return gts, source


def load_splits() -> pd.DataFrame:
    return pd.read_csv(config.DATA_DIR / "splits" / "splits.csv", dtype={"seller": str, "seller_group": str})


def load_texts(doc_ids) -> dict[str, str]:
    out = {}
    for doc_id in doc_ids:
        p = config.PROCESSED_DIR / "text" / f"{doc_id}.txt"
        if p.exists():
            out[doc_id] = p.read_text(encoding="utf-8")
    return out


# ---------------------------------------------------------------- báo cáo

def _fmt(x) -> str:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "—"
    if isinstance(x, float):
        return f"{x:.3f}"
    return str(x)


SUMMARY_KEYS = (
    ("n_docs", "Số HĐ"),
    ("doc_critical_acc", "HĐ đúng toàn bộ trường quan trọng"),
    ("critical_field_acc", "Độ chính xác trường quan trọng"),
    ("header_field_acc", "Độ chính xác mọi trường header"),
    ("items_row_f1", "Dòng hàng: row-F1"),
    ("items_cell_f1", "Dòng hàng: cell-F1"),
    ("tax_row_f1", "Tổng hợp thuế: row-F1"),
    ("valid_rate", "Tỉ lệ qua ràng buộc kế toán"),
    ("hallucination_rate", "Tỉ lệ giá trị không có trong text"),
)


def summary_table(res: EvalResult, groups: dict[str, list[str]]) -> pd.DataFrame:
    cols = {g: res.summary(ids) for g, ids in groups.items()}
    return pd.DataFrame(
        [{"độ đo": label, **{g: _fmt(s.get(k)) for g, s in cols.items()}} for k, label in SUMMARY_KEYS]
    )


def field_table_md(res: EvalResult, doc_ids=None) -> pd.DataFrame:
    t = res.field_table(doc_ids)
    return t.apply(lambda c: c.map(_fmt) if c.name != "field" else c)


def build_report(name: str, res: EvalResult, groups: dict[str, list[str]], note: str = "") -> str:
    from src.eda import md_table

    lines = [f"# Kết quả đánh giá: {name}", "", "Sinh bởi `src/eval/metrics.py`. " + note, "",
             "## Tổng quan theo tập", "", md_table(summary_table(res, groups)), ""]  # fmt: skip
    for g, ids in groups.items():
        lines += [f"## Theo trường: {g}", "", md_table(field_table_md(res, ids)), ""]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", type=Path, required=True, help="thư mục <doc_id>.json dự đoán")
    ap.add_argument("--name", required=True)
    ap.add_argument("--split", nargs="+", default=["test_seen", "test_unseen"])
    ap.add_argument("--allow-draft", action="store_true", help="dùng tạm nháp Claude cho HĐ chưa duyệt")
    args = ap.parse_args()

    gts, source = load_ground_truth(args.allow_draft)
    splits = load_splits().set_index("doc_id").split
    groups = {s: [d for d in gts if splits.get(d) == s] for s in args.split}
    ids = [d for g in groups.values() for d in g]
    gts = {d: gts[d] for d in ids}
    preds = load_dir(args.pred)
    res = evaluate(preds, gts, load_texts(ids))
    n_draft = sum(source[d] == "claude" for d in ids)
    note = f"Dự đoán: `{config.rel_to_project(args.pred)}`. Nhãn: " + ", ".join(
        f"{k} {v}" for k, v in pd.Series([source[d] for d in ids]).value_counts().items()
    ) + (f". **Có {n_draft} nhãn nháp chưa duyệt — số liệu chỉ để tham khảo.**" if n_draft else ".")
    out = config.REPORTS_DIR / f"eval_{args.name}.md"
    out.write_text(build_report(args.name, res, groups, note), encoding="utf-8")
    res.fields.to_csv(config.REPORTS_DIR / f"eval_{args.name}_fields.csv", index=False, encoding="utf-8-sig")
    print(out)
    print(summary_table(res, groups).to_string(index=False))


if __name__ == "__main__":
    main()
