"""Hồ sơ dữ liệu cho bước tiền xử lý: làm sạch, giá trị thiếu, mã hóa (báo cáo lần 1 với GV).

Ba nhóm thống kê trên các hóa đơn dùng được (không trùng, doc_type == invoice):
  1. Làm sạch: phễu lọc tài liệu; lỗi ký tự trong text layer *thô* (NFD, soft hyphen,
     ký tự vô hình, U+FFFD, vùng Private Use, MST bị tách chữ số) mà `clean_text` /
     `normalize_tax_code` phải xử lý.
  2. Giá trị thiếu: mỗi trường của schema `Invoice` có xuất hiện trong text không (dò nhãn
     anchor hoặc giá trị cố định của người mua), và tỉ lệ null trong nhãn XML.
  3. Mã hóa: biến phân loại (nền tảng, loại ký hiệu C/K, loại hóa đơn, song ngữ) → bảng
     đặc trưng có one-hot, dùng cho thống kê và chia tập.

Đây là heuristic mô tả dữ liệu (như `src/ingest/doc_info.py`), không phải phương pháp trích
xuất được đánh giá; anchor ở đây chỉ là nhãn in sẵn theo mẫu TT78, không tinh chỉnh theo tập test.

Chạy sau build_manifest:  python -m src.profiling
Đầu ra:
  data/processed/doc_features.csv   mỗi hóa đơn một dòng: cờ chất lượng text, cờ có/thiếu trường, biến đã mã hóa
  reports/preprocessing.md          bảng số liệu cho báo cáo
"""
from __future__ import annotations

import json
import re
import unicodedata

import pandas as pd
import pymupdf

from src import config
from src.ingest.doc_info import guess_seller_tax_code
from src.normalize import parse_date
from src.schema import Invoice

pymupdf.TOOLS.mupdf_display_errors(False)

# ---------------------------------------------------------------- 1. chất lượng text / mã hóa ký tự

_INVISIBLE = re.compile("[​‌‍⁠﻿]")
_PRIVATE_USE = re.compile("[-]")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0e-\x1f]")
_SPACED_TAX_CODE = re.compile(r"(?<!\d)\d(?: \d){9}(?!\d)")
# Ký tự Latin-1 mà tiếng Việt Unicode không dùng (®, ¬, ¸, Þ, µ…): dấu hiệu font TCVN3/VNI hiển thị sai
_LATIN1_NON_VI = re.compile("[¡-ÿ]")
_VI_LATIN1 = set("ÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝàáâãèéêìíòóôõùúý")
_VI_ONLY = re.compile("[ăĂđĐĩĨũŨơƠưƯẠ-ỹ]")


def text_quality_flags(raw: str) -> dict[str, bool]:
    """Các lỗi mã hóa ký tự / định dạng trong text layer thô (chưa qua `clean_text`)."""
    legacy_chars = sum(ch not in _VI_LATIN1 for ch in _LATIN1_NON_VI.findall(raw))
    return {
        "q_nfd": unicodedata.normalize("NFC", raw) != raw,  # tiếng Việt dạng tổ hợp (e + dấu rời)
        "q_soft_hyphen": "\xad" in raw,
        "q_nbsp": "\xa0" in raw,
        "q_invisible": bool(_INVISIBLE.search(raw)),
        "q_control": bool(_CONTROL.search(raw)),
        "q_replacement": "�" in raw,  # glyph không ánh xạ được về Unicode
        "q_private_use": bool(_PRIVATE_USE.search(raw)),  # font nhúng thiếu bảng ToUnicode
        "q_legacy_font": legacy_chars >= 5 and not _VI_ONLY.search(raw),
        "q_spaced_tax_code": bool(_SPACED_TAX_CODE.search(raw)),  # "0 1 0 2 7 7 5 2 4 6"
    }


QUALITY_LABELS = {
    "q_spaced_tax_code": "MST tách từng chữ số",
    "q_nfd": "Unicode tổ hợp (NFD)",
    "q_soft_hyphen": "Soft hyphen (U+00AD)",
    "q_nbsp": "Khoảng trắng không ngắt (U+00A0)",
    "q_invisible": "Ký tự vô hình (U+200B…)",
    "q_control": "Ký tự điều khiển",
    "q_replacement": "Ký tự lỗi U+FFFD",
    "q_private_use": "Ký tự vùng Private Use",
    "q_legacy_font": "Nghi font cũ TCVN3/VNI",
}


def strip_accents(s: str) -> str:
    """Bỏ dấu tiếng Việt (kể cả đ → d), dùng để dò giá trị bị in không dấu."""
    s = unicodedata.normalize("NFD", s).replace("đ", "d").replace("Đ", "D")
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


# ---------------------------------------------------------------- 2. có/thiếu trường

# Ký hiệu TT78: [mẫu số 1–6] + C/K (có/không mã CQT) + 2 số năm + chữ loại hóa đơn + 2 ký tự
_SERIES = re.compile(r"(?<![A-Z0-9])([1-6])?\s?([CK]\d{2}[A-Z][A-Z0-9]{2})(?![A-Z0-9])")
_SERIES_LABEL = re.compile(r"ký\s*hiệu|serial|series|\bsign\b", re.I)
# Ký hiệu theo TT32 (trước TT78), ví dụ "UR/22E", "AA/21P": vẫn còn trong dữ liệu năm 2022
_LEGACY_SERIES = re.compile(r"(?<![A-Z0-9])([A-Z]{2}/\d{2}[A-Z])(?![A-Z0-9])")


def parse_series(text: str) -> tuple[str | None, str | None]:
    """(mẫu số, ký hiệu TT78) tìm trong ~80 ký tự sau nhãn "Ký hiệu"/"Serial"; không thấy thì (None, None)."""
    for m in _SERIES_LABEL.finditer(text):
        hit = _SERIES.search(text[m.end(): m.end() + 80])
        if hit:
            return hit[1], hit[2]
    return None, None


def parse_legacy_series(text: str) -> str | None:
    """Ký hiệu dạng TT32 ("UR/22E") sau nhãn "Ký hiệu"/"Serial"."""
    for m in _SERIES_LABEL.finditer(text):
        hit = _LEGACY_SERIES.search(text[m.end(): m.end() + 80])
        if hit:
            return hit[1]
    return None


# Trường → regex nhãn in sẵn (text đã hạ chữ thường)
FIELD_ANCHORS: dict[str, str] = {
    "number": r"(?<!\w)số\s*(?:hóa\s*đơn|hoá\s*đơn|hđ)?\s*(?:\([^)]{0,20}\))?\s*[:/]|invoice\s*no|\bno\.?\s*[:)]",
    "tax_authority_code": r"mã\s*(?:của\s*)?cqt|mã\s*(?:của\s*)?cơ\s*quan\s*thuế|\bmc?cqt\b|\bmcqt\b",
    "payment_method": r"hình\s*thức\s*(?:thanh\s*toán|tt)|payment\s*(?:method|term)",
    "total_before_tax": r"cộng\s*tiền\s*hàng|tiền\s*hàng|chưa\s*(?:có\s*)?thuế|trước\s*thuế|total\s*amount|sub\s*total",
    "total_tax": r"tiền\s*thuế|thuế\s*gtgt|vat\s*amount",
    "total_payment": r"tổng\s*(?:cộng\s*)?(?:tiền\s*)?thanh\s*toán|tổng\s*cộng|có\s*thuế|total\s*payment|grand\s*total",
    "tax_rate": r"thuế\s*suất|vat\s*rate|tax\s*rate|ts\s*\(%\)|chịu\s*thuế\s*\d+\s*%",
    "items": r"tên\s*hàng|hàng\s*hóa,?\s*dịch\s*vụ|hàng\s*hoá,?\s*dịch\s*vụ|description",
    "amount_in_words": r"bằng\s*chữ|in\s*words",
}
_BILINGUAL = re.compile(r"invoice|serial|tax\s*code|buyer|seller|customer|total|amount", re.I)

FIELD_LABELS = {
    "template_code": "Mẫu số",
    "series": "Ký hiệu",
    "number": "Số hóa đơn",
    "issue_date": "Ngày lập",
    "tax_authority_code": "Mã CQT",
    "seller_tax_code": "MST người bán",
    "buyer_name": "Tên người mua",
    "buyer_tax_code": "MST người mua",
    "buyer_address": "Địa chỉ người mua",
    "payment_method": "Hình thức TT",
    "items": "Bảng hàng hóa",
    "total_before_tax": "Tiền trước thuế",
    "tax_rate": "Thuế suất",
    "total_tax": "Tiền thuế",
    "total_payment": "Tổng thanh toán",
    "amount_in_words": "Số tiền bằng chữ",
}


def field_presence(text: str) -> dict:
    """Cờ `has_<trường>` cho từng trường dò được, kèm ký hiệu tách được và vài cờ phụ.

    Người mua cố định nên tên/MST/địa chỉ người mua được dò theo *giá trị* thay vì nhãn.
    """
    low = text.lower()
    compact = re.sub(r"[\s.]", "", text)
    unaccented = strip_accents(text).upper()
    template, series = parse_series(text)
    legacy = None if series else parse_legacy_series(text)
    out = {
        "series": series,
        "has_template_code": bool(template) or bool(re.search(r"mẫu\s*số|\bform\b", low)),
        "has_series": series is not None or legacy is not None,
        "series_legacy": legacy is not None,
        "has_issue_date": parse_date(text) is not None,
        "has_seller_tax_code": guess_seller_tax_code(text) is not None,
        "has_buyer_name": "NHAT NAM" in unaccented,
        "has_buyer_tax_code": config.BUYER_TAX_CODE in compact,
        "has_buyer_address": "41/82" in compact,
        "buyer_name_unaccented": "NHAT NAM" in unaccented and "NHẤT NAM" not in text.upper(),
        "template_in_series": bool(template),
        "bilingual": bool(_BILINGUAL.search(text)),
    }
    for field, pattern in FIELD_ANCHORS.items():
        out[f"has_{field}"] = bool(re.search(pattern, low))
    return out


def label_null_rates(labels: list[Invoice]) -> pd.DataFrame:
    """Tỉ lệ null của từng trường header trong nhãn XML (giá trị thiếu *thật* trong ground truth)."""
    fields = [f for f in Invoice.model_fields if f not in ("items", "tax_breakdown")]
    rows = [{"field": f, "n_null": sum(getattr(inv, f) in (None, "") for inv in labels)} for f in fields]
    out = pd.DataFrame(rows)
    out["null_rate"] = out.n_null / max(1, len(labels))
    return out


# ---------------------------------------------------------------- 3. mã hóa biến phân loại

def platform_group(platform: str | None, frequent: set[str]) -> str:
    """Gộp đuôi dài: nền tảng phổ biến giữ nguyên, doanh nghiệp tự host → "self", còn lại → "other"."""
    if platform in frequent:
        return platform
    if platform and platform.startswith("self:"):
        return "self"
    return "other"


def series_info(series: str | None) -> dict:
    """Giải mã ký hiệu TT78: C/K = có/không mã CQT, 2 số = năm, chữ thứ 4 = loại hóa đơn
    (T: đăng ký với CQT, M: khởi tạo từ máy tính tiền, …)."""
    if not isinstance(series, str) or not series:  # None hoặc NaN sau khi merge
        return {"series_has_cqt_code": None, "series_year": None, "series_kind": None}
    return {
        "series_has_cqt_code": series[0] == "C",
        "series_year": 2000 + int(series[1:3]),
        "series_kind": series[3],
    }


def encode_features(df: pd.DataFrame, min_platform_count: int = 15) -> pd.DataFrame:
    """Thêm cột mã hóa: `platform_group` (+ one-hot `plat_*`), `series_kind` (+ one-hot `kind_*`),
    các cờ bool → 0/1."""
    counts = df.platform.value_counts()
    frequent = set(counts[counts >= min_platform_count].index) - {p for p in counts.index if p.startswith("self:")}
    df = df.copy()
    df["platform_group"] = [platform_group(p, frequent) for p in df.platform]
    series_cols = pd.DataFrame([series_info(s) for s in df.series], index=df.index)
    df = pd.concat([df, series_cols], axis=1)
    df = pd.concat(
        [
            df,
            pd.get_dummies(df.platform_group, prefix="plat", dtype=int),
            pd.get_dummies(df.series_kind, prefix="kind", dtype=int),
        ],
        axis=1,
    )
    bool_cols = [c for c in df.columns if df[c].dtype == bool]
    df[bool_cols] = df[bool_cols].astype(int)
    return df


# ---------------------------------------------------------------- tổng hợp

def dedup_funnel(manifest: pd.DataFrame) -> pd.DataFrame:
    """Các bước lọc từ toàn bộ PDF tới tập hóa đơn dùng được."""
    md5_of = dict(zip(manifest.doc_id, manifest.md5))
    dup = manifest[manifest.dup_of.notna()]
    n_md5 = int((dup.md5 == dup.dup_of.map(md5_of)).sum())
    unique = manifest[manifest.dup_of.isna()]
    steps = [
        ("Toàn bộ file PDF (kể cả trong ZIP)", len(manifest)),
        ("Bỏ bản trùng byte (cùng MD5)", len(manifest) - n_md5),
        ("Bỏ bản trùng nội dung (cùng XML/ký hiệu-số)", len(unique)),
        ("Bỏ tài liệu không phải hóa đơn / không đọc được text", int((unique.doc_type == "invoice").sum())),
    ]
    return pd.DataFrame(steps, columns=["bước", "số tài liệu"])


def load_invoices(manifest: pd.DataFrame) -> pd.DataFrame:
    return manifest[manifest.dup_of.isna() & (manifest.doc_type == "invoice")].copy()


def build_features(inv: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for r in inv.itertuples(index=False):
        with pymupdf.open(config.from_project(r.pdf_path)) as doc:
            raw = "".join(page.get_text("text", sort=True) for page in doc)
        text = (config.PROCESSED_DIR / "text" / f"{r.doc_id}.txt").read_text(encoding="utf-8")
        rows.append({"doc_id": r.doc_id, **text_quality_flags(raw), **field_presence(text)})
    feats = inv[
        ["doc_id", "seller_tax_code_guess", "year_folder", "n_pages", "n_chars", "producer", "platform", "has_xml_label"]
    ].merge(pd.DataFrame(rows), on="doc_id")
    return encode_features(feats.rename(columns={"seller_tax_code_guess": "seller"}))


def _pct(n: int, total: int) -> str:
    return f"{n / total * 100:.1f}%"


def build_report(manifest: pd.DataFrame, feats: pd.DataFrame, null_rates: pd.DataFrame, n_labels: int) -> str:
    from src.eda import md_table

    n = len(feats)
    quality = pd.DataFrame(
        [(label, int(feats[c].sum()), _pct(int(feats[c].sum()), n)) for c, label in QUALITY_LABELS.items()],
        columns=["vấn đề", "số hóa đơn", "tỉ lệ"],
    )
    presence = pd.DataFrame(
        [
            (label, f, int(n - feats[f"has_{f}"].sum()), _pct(int(n - feats[f"has_{f}"].sum()), n))
            for f, label in FIELD_LABELS.items()
        ],
        columns=["trường", "tên trong schema", "không dò thấy", "tỉ lệ thiếu"],
    ).sort_values("không dò thấy", ascending=False)

    k_series = feats[feats.series_has_cqt_code == 0]
    c_series = feats[feats.series_has_cqt_code == 1]
    year_mismatch = feats[feats.series_year.notna() & (feats.series_year != feats.year_folder)]
    null_tbl = null_rates[null_rates.n_null > 0].assign(null_rate=lambda d: (d.null_rate * 100).round(1).astype(str) + "%")

    kinds = feats.series_kind.fillna("(không tách được)").where(feats.series_legacy == 0, "TT32 (ký hiệu cũ)")
    kinds = kinds.value_counts().rename_axis("loại").reset_index(name="số hóa đơn")
    groups = feats.platform_group.value_counts().rename_axis("platform_group").reset_index(name="số hóa đơn")
    onehot_cols = [c for c in feats.columns if c.startswith(("plat_", "kind_"))]

    sections = [
        "# Tiền xử lý dữ liệu: làm sạch, giá trị thiếu, mã hóa",
        f"Sinh bởi `python -m src.profiling` trên **{n}** hóa đơn dùng được.",
        "",
        "## 1. Làm sạch",
        "### Phễu lọc tài liệu",
        md_table(dedup_funnel(manifest)),
        "",
        "### Lỗi ký tự trong text layer thô (trước `clean_text`)",
        md_table(quality),
        "",
        f"- Tên người mua in **không dấu** (\"CONG TY TNHH TIN HOC NHAT NAM\"): **{int(feats.buyer_name_unaccented.sum())}** HĐ",
        f"- Mẫu số dính liền ký hiệu (\"1C22TAS\"): **{int(feats.template_in_series.sum())}** HĐ",
        f"- Nhãn song ngữ Việt/Anh: **{int(feats.bilingual.sum())}** HĐ ({_pct(int(feats.bilingual.sum()), n)})",
        "",
        "## 2. Giá trị thiếu",
        "### Trường không dò thấy trong text (theo nhãn in sẵn hoặc giá trị cố định của người mua)",
        md_table(presence),
        "",
        f"- Ký hiệu loại **K** (không mã CQT): **{len(k_series)}** HĐ, trong đó không có nhãn \"Mã CQT\": "
        f"**{int((k_series.has_tax_authority_code == 0).sum())}** → null hợp lệ.",
        f"- Ký hiệu loại **C** (có mã CQT) nhưng không dò thấy nhãn \"Mã CQT\": "
        f"**{int((c_series.has_tax_authority_code == 0).sum())}** / {len(c_series)} HĐ.",
        f"- Ký hiệu dạng cũ TT32 (\"UR/22E\"), không theo cấu trúc TT78: **{int(feats.series_legacy.sum())}** HĐ.",
        "- Thiếu \"tiền trước thuế\" theo nền tảng (mẫu chỉ in tiền theo từng thuế suất, suy ra được bằng tổng): "
        + ", ".join(f"{p} {c}" for p, c in feats[feats.has_total_before_tax == 0].platform.value_counts().items()),
        f"- Năm trong ký hiệu khác năm của thư mục: **{len(year_mismatch)}** HĐ (hóa đơn lập cuối năm, kê khai năm sau).",
        "",
        f"### Null trong nhãn XML ({n_labels} hóa đơn)",
        md_table(null_tbl.rename(columns={"field": "trường", "n_null": "số null", "null_rate": "tỉ lệ"})),
        "",
        "## 3. Mã hóa biến phân loại",
        "### Loại hóa đơn (chữ thứ 4 của ký hiệu)",
        md_table(kinds),
        "",
        "### Nền tảng sau khi gộp đuôi dài",
        md_table(groups),
        "",
        f"- Cột one-hot trong `doc_features.csv`: {len(onehot_cols)} (`{'`, `'.join(onehot_cols)}`)",
    ]
    return "\n".join(sections) + "\n"


def main() -> None:
    manifest = pd.read_csv(config.PROCESSED_DIR / "manifest.csv")
    feats = build_features(load_invoices(manifest))
    feats.to_csv(config.PROCESSED_DIR / "doc_features.csv", index=False, encoding="utf-8-sig")

    labels = [
        Invoice.model_validate(json.loads(p.read_text(encoding="utf-8")))
        for p in sorted((config.LABELS_DIR / "xml").glob("*.json"))
    ]
    report = build_report(manifest, feats, label_null_rates(labels), len(labels))
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (config.REPORTS_DIR / "preprocessing.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
