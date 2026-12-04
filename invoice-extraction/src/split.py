"""Chia tập theo người bán: dev / test_seen / test_unseen, và chọn hóa đơn cần gán nhãn tay.

Quy tắc (cố định seed để tái lập):
  1. Nhóm người bán theo MST gốc (10 số đầu): các chi nhánh "-002", "-003" của cùng công ty
     thường dùng chung mẫu hóa đơn nên phải nằm cùng một phía seen/unseen.
  2. HĐ không đoán được MST người bán → excluded (không biết thuộc nhóm nào).
  3. Nhóm áp đảo (> CAP_THRESHOLD HĐ, thực tế chỉ WinMart) giữ CAP_SIZE HĐ, ưu tiên HĐ có nhãn XML;
     phần còn lại → excluded để một mẫu không lấn át kết quả.
  4. test_unseen: bốc ngẫu nhiên các nhóm nhỏ (≤ UNSEEN_MAX_GROUP HĐ) tới khi đủ UNSEEN_TARGET HĐ;
     toàn bộ HĐ của nhóm được chọn vào test_unseen. Nhóm lớn luôn ở phía seen.
  5. Nhóm còn lại (seen): mỗi nhóm đưa floor(n × TEST_SEEN_FRAC) HĐ vào test_seen, phần còn lại vào dev.
     Nhóm bị giới hạn ở bước 3 thì test_seen = các HĐ có nhãn XML.
  6. Cần gán nhãn: mọi HĐ test chưa có nhãn XML, cộng thêm HĐ dev cho đủ MANUAL_LABEL_TOTAL, chọn
     vòng tròn theo nhóm (mỗi nhóm 1 HĐ rồi mới tới HĐ thứ hai) để dev đa dạng mẫu.
  7. Cuối cùng loại INVALID_DOCS (HĐ không hợp lệ phát hiện khi gán nhãn) → excluded, không chia lại.

Chạy sau profiling:  python -m src.split
Đầu ra:
  data/splits/splits.csv   mỗi hóa đơn một dòng: doc_id, seller, seller_group, split, label_source, label_order
  reports/splits.md        phân bố các tập theo năm, nền tảng, loại ký hiệu
"""
from __future__ import annotations

import random

import pandas as pd

from src import config

SEED = 42
CAP_THRESHOLD = 30
CAP_SIZE = 15
UNSEEN_MAX_GROUP = 9
UNSEEN_TARGET = 70
TEST_SEEN_FRAC = 0.25
MANUAL_LABEL_TOTAL = 200  # tổng số HĐ gán nhãn tay (test bắt buộc, dev lấy phần còn lại)

SPLITS = ("dev", "test_seen", "test_unseen")

# HĐ phát hiện không hợp lệ khi gán nhãn (quyết định 2026-11-25). Loại SAU khi chia tập để các HĐ khác giữ nguyên tập.
INVALID_DOCS = {
    "82601782b9d1": "not_buyer",  # xuất cho "khách lẻ không lấy hóa đơn", không phải HĐ của Nhất Nam
    "901d3373eb43": "unissued",  # không có số HĐ, mã CQT, chữ ký
    "e753cea49635": "unissued",
}


def seller_group(seller: str | None) -> str | None:
    """MST gốc của người bán: bỏ hậu tố chi nhánh "-xxx"."""
    if not isinstance(seller, str) or not seller.strip():
        return None
    return seller.strip().split("-")[0]


def assign_splits(feats: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    """Gán `split` và `exclude_reason` cho từng hóa đơn (cột cần: doc_id, seller, has_xml_label)."""
    rng = random.Random(seed)
    df = feats[["doc_id", "seller", "has_xml_label"]].copy()
    df["has_xml_label"] = df["has_xml_label"].fillna(False).astype(bool)
    df["seller_group"] = df["seller"].map(seller_group)
    df["split"] = None
    df["exclude_reason"] = None
    df = df.sort_values("doc_id").reset_index(drop=True)  # thứ tự cố định trước khi bốc ngẫu nhiên

    df.loc[df.seller_group.isna(), ["split", "exclude_reason"]] = ["excluded", "no_seller"]

    capped: set[str] = set()
    for group, idx in df[df.split.isna()].groupby("seller_group").groups.items():
        if len(idx) <= CAP_THRESHOLD:
            continue
        capped.add(group)
        sub = df.loc[idx]
        xml_ids = list(sub.index[sub.has_xml_label])
        others = list(sub.index[~sub.has_xml_label])
        rng.shuffle(others)
        keep = (xml_ids + others)[:CAP_SIZE]
        drop = [i for i in idx if i not in keep]
        df.loc[drop, ["split", "exclude_reason"]] = ["excluded", "capped"]

    active = df[df.split.isna()]
    sizes = active.groupby("seller_group").size()
    small = sorted(g for g, n in sizes.items() if n <= UNSEEN_MAX_GROUP and g not in capped)
    rng.shuffle(small)
    unseen: set[str] = set()
    n_unseen = 0
    for group in small:
        if n_unseen >= UNSEEN_TARGET:
            break
        unseen.add(group)
        n_unseen += int(sizes[group])
    df.loc[df.split.isna() & df.seller_group.isin(unseen), "split"] = "test_unseen"

    for group, idx in df[df.split.isna()].groupby("seller_group").groups.items():
        sub = df.loc[idx]
        if group in capped:
            test_ids = list(sub.index[sub.has_xml_label])
        else:
            ids = list(idx)
            rng.shuffle(ids)
            test_ids = ids[: int(len(ids) * TEST_SEEN_FRAC)]
        df.loc[test_ids, "split"] = "test_seen"
        df.loc[[i for i in idx if i not in test_ids], "split"] = "dev"
    return df


def assign_labeling(df: pd.DataFrame, seed: int = SEED, total: int = MANUAL_LABEL_TOTAL) -> pd.DataFrame:
    """Thêm `label_source` (xml / manual / none) và `label_order` (thứ tự gán nhãn, 1 = làm trước).

    Mọi HĐ test chưa có nhãn XML đều phải gán; dev lấy `total` trừ đi số đó.
    Thứ tự: test_unseen → test_seen → dev, vì tập test là thứ bắt buộc phải có nhãn chuẩn.
    """
    rng = random.Random(seed)
    df = df.copy()
    df["label_source"] = "none"
    df.loc[df.has_xml_label, "label_source"] = "xml"
    is_test = df.split.isin(["test_seen", "test_unseen"])
    df.loc[is_test & ~df.has_xml_label, "label_source"] = "manual"
    dev_target = max(0, total - int((df.label_source == "manual").sum()))

    # Dev: vòng tròn theo nhóm người bán (nhóm xếp ngẫu nhiên, trong nhóm cũng ngẫu nhiên)
    dev = df[(df.split == "dev") & ~df.has_xml_label]
    queues = {g: list(idx) for g, idx in dev.groupby("seller_group").groups.items()}
    for q in queues.values():
        rng.shuffle(q)
    order = sorted(queues)
    rng.shuffle(order)
    picked: list[int] = []
    while len(picked) < dev_target and any(queues.values()):
        for g in order:
            if queues[g] and len(picked) < dev_target:
                picked.append(queues[g].pop(0))
    df.loc[picked, "label_source"] = "manual"

    rank = {"test_unseen": 0, "test_seen": 1, "dev": 2}
    todo = df[df.label_source == "manual"].copy()
    todo["_rank"] = todo.split.map(rank)
    todo["_tie"] = [rng.random() for _ in range(len(todo))]
    todo = todo.sort_values(["_rank", "_tie"])
    df["label_order"] = pd.NA
    df.loc[todo.index, "label_order"] = range(1, len(todo) + 1)
    df["label_order"] = df["label_order"].astype("Int64")
    return df


def apply_exclusions(df: pd.DataFrame, invalid: dict[str, str] = INVALID_DOCS) -> pd.DataFrame:
    """Chuyển HĐ không hợp lệ sang excluded mà không đụng tới tập/thứ tự gán nhãn của HĐ khác."""
    df = df.copy()
    mask = df.doc_id.isin(invalid)
    df.loc[mask, "split"] = "excluded"
    df.loc[mask, "exclude_reason"] = df.loc[mask, "doc_id"].map(invalid)
    df.loc[mask, "label_source"] = "none"
    df.loc[mask, "label_order"] = pd.NA
    return df


def build_report(df: pd.DataFrame, feats: pd.DataFrame) -> str:
    from src.eda import md_table

    full = df.merge(feats[["doc_id", "year_folder", "platform_group", "series_kind"]], on="doc_id", how="left")
    kept = full[full.split != "excluded"]

    def by(col: str) -> pd.DataFrame:
        t = pd.crosstab(kept[col].fillna("(không rõ)"), kept.split).reindex(columns=list(SPLITS), fill_value=0)
        return t.reset_index().rename(columns={col: col})

    summary = []
    for s in (*SPLITS, "excluded"):
        sub = full[full.split == s]
        summary.append(
            {
                "tập": s,
                "số HĐ": len(sub),
                "số nhóm người bán": sub.seller_group.nunique(),
                "nhãn XML": int((sub.label_source == "xml").sum()),
                "cần gán tay": int((sub.label_source == "manual").sum()),
            }
        )
    reasons = full[full.split == "excluded"].exclude_reason.value_counts().rename_axis("lý do").reset_index(name="số HĐ")

    seen_groups = set(kept[kept.split != "test_unseen"].seller_group)
    overlap = seen_groups & set(kept[kept.split == "test_unseen"].seller_group)

    lines = [
        "# Chia tập theo người bán",
        "",
        "Sinh bởi `python -m src.split` "
        f"(seed={SEED}, nhóm áp đảo > {CAP_THRESHOLD} HĐ giữ {CAP_SIZE}, unseen ≈ {UNSEEN_TARGET} HĐ "
        f"từ nhóm ≤ {UNSEEN_MAX_GROUP} HĐ, test_seen = {TEST_SEEN_FRAC:.0%} mỗi nhóm seen, "
        f"tổng {MANUAL_LABEL_TOTAL} HĐ gán nhãn tay).",
        "",
        "## Tổng quan",
        "",
        md_table(pd.DataFrame(summary)),
        "",
        f"Tổng số HĐ cần gán nhãn tay: **{int((full.label_source == 'manual').sum())}**. "
        f"Nhóm người bán vừa ở seen vừa ở unseen: **{len(overlap)}** (phải bằng 0).",
        "",
        "## HĐ bị loại",
        "",
        md_table(reasons),
        "",
        "## Phân bố theo năm",
        "",
        md_table(by("year_folder")),
        "",
        "## Phân bố theo nhóm nền tảng",
        "",
        md_table(by("platform_group")),
        "",
        "## Phân bố theo loại ký hiệu",
        "",
        md_table(by("series_kind")),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    feats = pd.read_csv(config.PROCESSED_DIR / "doc_features.csv", dtype={"seller": str})
    df = apply_exclusions(assign_labeling(assign_splits(feats)))
    out_dir = config.DATA_DIR / "splits"
    out_dir.mkdir(parents=True, exist_ok=True)
    cols = ["doc_id", "seller", "seller_group", "split", "exclude_reason", "label_source", "label_order"]
    df[cols].to_csv(out_dir / "splits.csv", index=False, encoding="utf-8-sig")
    report = build_report(df, feats)
    (config.REPORTS_DIR / "splits.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
