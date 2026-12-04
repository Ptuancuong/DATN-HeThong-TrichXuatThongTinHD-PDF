"""Đường dẫn và hằng số dùng chung cho toàn dự án."""
import os
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = Path(os.environ.get("INVOICE_RAW_DIR", PROJECT_DIR.parent / "Hoadondauvaocac nam"))

DATA_DIR = PROJECT_DIR / "data"
EXTRACTED_DIR = DATA_DIR / "extracted"  # nội dung giải nén từ các file ZIP
PROCESSED_DIR = DATA_DIR / "processed"  # manifest, text layer đã chuẩn hóa
LABELS_DIR = DATA_DIR / "labels"  # ground truth (JSON theo schema Invoice)
REPORTS_DIR = PROJECT_DIR / "reports"

# Toàn bộ dữ liệu là hóa đơn đầu vào của cùng một công ty (người mua cố định)
BUYER_TAX_CODE = "0102775246"
BUYER_NAME = "CÔNG TY TNHH TIN HỌC NHẤT NAM"


def rel_to_project(path: Path) -> str:
    """Đường dẫn tương đối so với PROJECT_DIR, dạng POSIX, để lưu vào manifest."""
    return Path(os.path.relpath(path, PROJECT_DIR)).as_posix()


def from_project(rel: str) -> Path:
    return (PROJECT_DIR / rel).resolve()
