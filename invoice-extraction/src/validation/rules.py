"""Ràng buộc nghiệp vụ kế toán trên một hóa đơn đã trích xuất.

Dùng cho 3 mục đích: kiểm tra chất lượng nhãn, đo tỉ lệ "output hợp lệ" của mỗi phương
pháp, và làm tín hiệu định tuyến cho phương pháp hybrid (M4).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from src.schema import Invoice

_MST_WEIGHTS = (31, 29, 23, 19, 17, 13, 7, 5, 3)


def is_valid_tax_code(mst: str | None) -> bool:
    """Kiểm tra chữ số kiểm tra (chữ số thứ 10) của MST doanh nghiệp.

    MST 12 số (số định danh cá nhân) không có checksum theo công thức này nên chỉ kiểm tra độ dài.
    """
    if not mst:
        return False
    head = mst.split("-")[0]
    if len(head) == 12 and head.isdigit():
        return True
    if len(head) != 10 or not head.isdigit():
        return False
    check = 10 - sum(int(d) * w for d, w in zip(head, _MST_WEIGHTS)) % 11
    return check < 10 and check == int(head[9])


@dataclass
class Issue:
    code: str
    message: str
    fields: tuple[str, ...]


def _close(a: float, b: float, tol: float) -> bool:
    return abs(a - b) <= tol


def check_invoice(
    inv: Invoice,
    expected_buyer_tax_code: str | None = None,
    date_range: tuple[date, date] = (date(2020, 1, 1), date(2030, 12, 31)),
) -> list[Issue]:
    """Trả về danh sách vi phạm; rỗng nghĩa là hóa đơn nhất quán."""
    issues: list[Issue] = []

    for field in ("seller_tax_code", "buyer_tax_code"):
        mst = getattr(inv, field)
        if mst and not is_valid_tax_code(mst):
            issues.append(Issue("tax_code_checksum", f"{field}={mst} sai chữ số kiểm tra", (field,)))
    if expected_buyer_tax_code and inv.buyer_tax_code and inv.buyer_tax_code != expected_buyer_tax_code:
        issues.append(Issue("buyer_mismatch", f"MST người mua {inv.buyer_tax_code}", ("buyer_tax_code",)))

    if inv.issue_date and not (date_range[0] <= inv.issue_date <= date_range[1]):
        issues.append(Issue("date_range", f"Ngày lập {inv.issue_date} ngoài khoảng hợp lệ", ("issue_date",)))

    # Sai số làm tròn: mỗi dòng có thể lệch tối đa 1 đồng
    tol = max(2.0, float(len(inv.items)))

    if inv.total_before_tax is not None and inv.total_tax is not None and inv.total_payment is not None:
        expected = inv.total_before_tax + inv.total_tax
        if not _close(expected, inv.total_payment, tol):
            issues.append(
                Issue(
                    "total_sum",
                    f"Tiền trước thuế + thuế = {expected:,.0f} ≠ tổng thanh toán {inv.total_payment:,.0f}",
                    ("total_before_tax", "total_tax", "total_payment"),
                )
            )

    goods = [it for it in inv.items if it.amount is not None and it.kind not in (2, 4)]
    if goods and inv.total_before_tax is not None:
        items_sum = sum(-it.amount if it.kind == 3 else it.amount for it in goods)
        # Chiết khấu in theo cột từng dòng (không có dòng tính chất 3): Σ dòng − tổng chiết khấu = tiền trước thuế
        after_discount = items_sum - (inv.total_discount or 0)
        if not _close(items_sum, inv.total_before_tax, tol) and not _close(after_discount, inv.total_before_tax, tol):
            issues.append(
                Issue(
                    "items_sum",
                    f"Tổng thành tiền các dòng {items_sum:,.0f} ≠ tiền trước thuế {inv.total_before_tax:,.0f}",
                    ("items", "total_before_tax"),
                )
            )

    for row in inv.tax_breakdown:
        rate = _rate_value(row.tax_rate)
        if rate is None or row.taxable_amount is None or row.tax_amount is None:
            continue
        expected = row.taxable_amount * rate
        if not _close(expected, row.tax_amount, tol):
            issues.append(
                Issue(
                    "tax_rate_product",
                    f"Thuế {row.tax_rate} × {row.taxable_amount:,.0f} = {expected:,.0f} ≠ {row.tax_amount:,.0f}",
                    ("tax_breakdown",),
                )
            )
    if inv.tax_breakdown and inv.total_tax is not None:
        taxes = [r.tax_amount for r in inv.tax_breakdown if r.tax_amount is not None]
        if taxes and not _close(sum(taxes), inv.total_tax, tol):
            issues.append(
                Issue("tax_breakdown_sum", f"Tổng thuế theo thuế suất {sum(taxes):,.0f} ≠ {inv.total_tax:,.0f}", ("total_tax",))
            )

    for it in inv.items:
        if it.quantity is None or it.unit_price is None or it.amount is None or it.kind in (2, 4):
            continue
        expected = it.quantity * it.unit_price
        # Đơn giá thường đã làm tròn nên cho phép lệch theo tỉ lệ nhỏ
        if not _close(expected, it.amount, max(tol, abs(it.amount) * 0.005)):
            issues.append(
                Issue(
                    "line_product",
                    f"Dòng {it.line_no}: {it.quantity:g} × {it.unit_price:,.2f} = {expected:,.0f} ≠ {it.amount:,.0f}",
                    ("items",),
                )
            )

    return issues


def _rate_value(rate: str | None) -> float | None:
    if not rate or not rate.rstrip("%").replace(".", "", 1).replace("KHAC:", "").isdigit():
        return None
    return float(rate.replace("KHAC:", "").rstrip("%")) / 100
