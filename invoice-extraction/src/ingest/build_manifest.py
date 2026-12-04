"""Quét thư mục dữ liệu gốc → manifest, text layer đã chuẩn hóa, nhãn từ XML TT78.

Chạy:  python -m src.ingest.build_manifest

Đầu ra:
  data/extracted/<zip>/...        PDF/XML giải nén từ các file ZIP
  data/processed/manifest.csv     mỗi dòng một file PDF (kể cả bản trùng, có cột dup_of)
  data/processed/text/<id>.txt    text layer (các trang ngăn bởi \\f) của tài liệu không trùng
  data/processed/xml_pairs.csv    kết quả ghép XML ↔ PDF
  data/labels/xml/<id>.json       ground truth từ XML cho PDF đã ghép được
"""
from __future__ import annotations

import hashlib
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import pymupdf

from src import config
from src.ingest.doc_info import classify_doc, detect_platform, guess_seller_tax_code
from src.ingest.pdf_text import page_texts
from src.ingest.xml_tt78 import is_tt78_invoice, parse_invoice_xml
from src.schema import Invoice
from src.validation.rules import check_invoice

pymupdf.TOOLS.mupdf_display_errors(False)


@dataclass
class Source:
    source: str  # nguồn gốc dễ đọc: "22/đầu vào/T10/x.pdf" hoặc "26/T7/a.zip!a.pdf"
    path: Path  # file thật trên đĩa
    zip_group: str  # file ZIP chứa nó (PDF và XML cùng ZIP là một cặp), rỗng nếu không


def collect_sources(raw_dir: Path) -> tuple[list[Source], list[Source]]:
    pdfs: list[Source] = []
    xmls: list[Source] = []
    for path in sorted(raw_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(raw_dir).as_posix()
        ext = path.suffix.lower()
        if ext == ".pdf":
            pdfs.append(Source(rel, path, ""))
        elif ext == ".xml":
            xmls.append(Source(rel, path, ""))
        elif ext == ".zip":
            out_dir = config.EXTRACTED_DIR / re.sub(r"[^\w.-]+", "_", rel.removesuffix(".zip"))
            with zipfile.ZipFile(path) as zf:
                for member in zf.infolist():
                    # Chỉ lấy tên file (bỏ thư mục trong ZIP) để không ghi ra ngoài out_dir
                    name = Path(member.filename.replace("\\", "/")).name
                    member_ext = Path(name).suffix.lower()
                    if member.is_dir() or member_ext not in (".pdf", ".xml"):
                        continue
                    target = out_dir / name
                    if not target.exists():
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(zf.read(member))
                    src = Source(f"{rel}!{member.filename}", target, rel)
                    (pdfs if member_ext == ".pdf" else xmls).append(src)
    return pdfs, xmls


def describe_pdf(src: Source) -> tuple[dict, str]:
    data = src.path.read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    top = src.source.split("/")[0]
    row = {
        "doc_id": md5[:12],
        "md5": md5,
        "source": src.source,
        "pdf_path": config.rel_to_project(src.path),
        "zip_group": src.zip_group,
        "year_folder": f"20{top}" if top.isdigit() else None,
        "n_pages": None,
        "n_chars": 0,
        "producer": None,
        "encrypted": False,
    }
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception:
        row["doc_type"] = "unreadable"
        return row, ""
    with doc:
        row["encrypted"] = bool(doc.needs_pass)
        row["n_pages"] = doc.page_count
        row["producer"] = (doc.metadata or {}).get("producer") or None
        text = "" if doc.needs_pass else "\f".join(page_texts(doc))
    row["n_chars"] = len(re.sub(r"\s", "", text))
    row["doc_type"] = classify_doc(text, row["encrypted"])
    is_invoice = row["doc_type"] == "invoice"
    row["platform"] = detect_platform(text) if is_invoice else None
    row["seller_tax_code_guess"] = guess_seller_tax_code(text) if is_invoice else None
    return row, text


def _matches_text(inv: Invoice, text: str) -> bool:
    """PDF có chứa đủ ký hiệu, số hóa đơn và MST người bán của XML không."""
    if not (inv.series and inv.number and inv.seller_tax_code and inv.number.isdigit()):
        return False
    compact = re.sub(r"\s", "", text)
    return (
        inv.series in compact
        and inv.seller_tax_code.split("-")[0] in compact
        and re.search(rf"(?<!\d)0*{int(inv.number)}(?!\d)", text) is not None
    )


def build(raw_dir: Path = config.RAW_DIR) -> pd.DataFrame:
    pdf_sources, xml_sources = collect_sources(raw_dir)
    # PDF nằm trong ZIP (có XML đi kèm) được ưu tiên làm bản gốc khi trùng nội dung
    pdf_sources.sort(key=lambda s: (s.zip_group == "", s.source))

    rows, texts, seen = [], {}, {}
    for src in pdf_sources:
        row, text = describe_pdf(src)
        row["dup_of"] = seen.get(row["md5"])
        seen.setdefault(row["md5"], row["doc_id"])
        if row["dup_of"] is None:
            texts[row["doc_id"]] = text
        rows.append(row)
    manifest = pd.DataFrame(rows)
    manifest["has_xml_label"] = False

    labels_dir = config.LABELS_DIR / "xml"
    labels_dir.mkdir(parents=True, exist_ok=True)
    pair_rows = []
    for src in xml_sources:
        data = src.path.read_bytes()
        if not is_tt78_invoice(data):
            pair_rows.append({"xml_source": src.source, "status": "not_invoice_xml"})
            continue
        inv = parse_invoice_xml(data)
        canonical = manifest[(manifest.dup_of.isna()) & (manifest.doc_type == "invoice")]
        same_zip = canonical[(canonical.zip_group == src.zip_group) & (src.zip_group != "")]
        by_text = canonical[[_matches_text(inv, texts[d]) for d in canonical.doc_id]]
        matched = list(dict.fromkeys([*same_zip.doc_id, *by_text.doc_id]))
        issues = check_invoice(inv, expected_buyer_tax_code=config.BUYER_TAX_CODE)
        pair_rows.append(
            {
                "xml_source": src.source,
                "status": "paired" if matched else "no_pdf",
                "doc_id": matched[0] if matched else None,
                "content_dups": ";".join(matched[1:]),
                "pair_method": "zip" if len(same_zip) else ("text" if matched else None),
                "seller_tax_code": inv.seller_tax_code,
                "series": inv.series,
                "number": inv.number,
                "n_items": len(inv.items),
                "issues": ";".join(i.code for i in issues),
            }
        )
        if not matched:
            continue
        (labels_dir / f"{matched[0]}.json").write_text(inv.model_dump_json(indent=2), encoding="utf-8")
        manifest.loc[manifest.doc_id == matched[0], "has_xml_label"] = True
        # Cùng một hóa đơn được lưu thành nhiều file PDF khác nhau (khác md5)
        for dup in matched[1:]:
            manifest.loc[(manifest.doc_id == dup) & manifest.dup_of.isna(), "dup_of"] = matched[0]

    text_dir = config.PROCESSED_DIR / "text"
    text_dir.mkdir(parents=True, exist_ok=True)
    for doc_id in manifest.loc[manifest.dup_of.isna(), "doc_id"]:
        if texts.get(doc_id):
            (text_dir / f"{doc_id}.txt").write_text(texts[doc_id], encoding="utf-8")

    manifest = manifest.sort_values("source").reset_index(drop=True)
    manifest.to_csv(config.PROCESSED_DIR / "manifest.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(pair_rows).to_csv(config.PROCESSED_DIR / "xml_pairs.csv", index=False, encoding="utf-8-sig")
    return manifest


def main() -> None:
    manifest = build()
    unique = manifest[manifest.dup_of.isna()]
    print(f"PDF: {len(manifest)} file, {len(unique)} không trùng")
    print(unique.doc_type.value_counts().to_string())
    print(f"Có nhãn từ XML: {int(unique.has_xml_label.sum())}")
    print(f"Đã ghi {config.PROCESSED_DIR}")


if __name__ == "__main__":
    main()
