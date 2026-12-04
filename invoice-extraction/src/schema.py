"""Schema đầu ra dùng chung cho mọi phương pháp, bám theo XML hóa đơn điện tử TT78.

Tên trường tiếng Anh; mô tả tiếng Việt kèm tên thẻ XML tương ứng. Mô tả này cũng được
đưa vào JSON schema để ép định dạng output của LLM.
"""
from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class LineItem(BaseModel):
    line_no: int | None = Field(None, description="Số thứ tự dòng (STT)")
    kind: int | None = Field(
        None,
        description="Tính chất (TChat): 1 hàng hóa/dịch vụ, 2 khuyến mại, 3 chiết khấu thương mại, 4 ghi chú",
    )
    name: str | None = Field(None, description="Tên hàng hóa, dịch vụ (THHDVu)")
    unit: str | None = Field(None, description="Đơn vị tính (DVTinh)")
    quantity: float | None = Field(None, description="Số lượng (SLuong)")
    unit_price: float | None = Field(None, description="Đơn giá (DGia)")
    amount: float | None = Field(None, description="Thành tiền chưa thuế (ThTien)")
    tax_rate: str | None = Field(None, description='Thuế suất (TSuat), ví dụ "8%", "10%", "KCT"')


class TaxBreakdown(BaseModel):
    tax_rate: str | None = Field(None, description="Thuế suất (TSuat)")
    taxable_amount: float | None = Field(None, description="Thành tiền chịu thuế suất này (ThTien)")
    tax_amount: float | None = Field(None, description="Tiền thuế (TThue)")


class Invoice(BaseModel):
    template_code: str | None = Field(None, description="Ký hiệu mẫu số hóa đơn (KHMSHDon), ví dụ 1")
    series: str | None = Field(None, description="Ký hiệu hóa đơn (KHHDon), ví dụ C26MTC")
    number: str | None = Field(None, description="Số hóa đơn (SHDon)")
    issue_date: date | None = Field(None, description="Ngày lập (NLap)")
    tax_authority_code: str | None = Field(None, description="Mã của cơ quan thuế (MCCQT), nếu có")

    seller_name: str | None = Field(None, description="Tên người bán (NBan/Ten)")
    seller_tax_code: str | None = Field(None, description="Mã số thuế người bán (NBan/MST)")
    seller_address: str | None = Field(None, description="Địa chỉ người bán (NBan/DChi)")

    buyer_name: str | None = Field(None, description="Tên đơn vị mua hàng (NMua/Ten)")
    buyer_tax_code: str | None = Field(None, description="Mã số thuế người mua (NMua/MST)")
    buyer_address: str | None = Field(None, description="Địa chỉ người mua (NMua/DChi)")

    payment_method: str | None = Field(None, description="Hình thức thanh toán (HTTToan), ví dụ TM/CK")
    currency: str | None = Field("VND", description="Đơn vị tiền tệ (DVTTe)")

    total_before_tax: float | None = Field(None, description="Tổng tiền chưa thuế (TgTCThue)")
    total_tax: float | None = Field(None, description="Tổng tiền thuế GTGT (TgTThue)")
    total_discount: float | None = Field(None, description="Tổng tiền chiết khấu thương mại (TTCKTMai)")
    total_payment: float | None = Field(None, description="Tổng tiền thanh toán bằng số (TgTTTBSo)")

    tax_breakdown: list[TaxBreakdown] = Field(default_factory=list, description="Tổng hợp theo từng thuế suất")
    items: list[LineItem] = Field(default_factory=list, description="Danh sách hàng hóa, dịch vụ")


# Các trường dùng để tính "hóa đơn đúng toàn bộ" (document-level accuracy)
CRITICAL_FIELDS = (
    "series",
    "number",
    "issue_date",
    "seller_tax_code",
    "total_before_tax",
    "total_tax",
    "total_payment",
)
