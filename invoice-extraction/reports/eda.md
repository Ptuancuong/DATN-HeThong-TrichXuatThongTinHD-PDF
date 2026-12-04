# Thống kê bộ dữ liệu hóa đơn đầu vào
- Tổng số file PDF (kể cả trong ZIP): **468**
- Sau khi loại trùng (md5 + trùng nội dung qua XML): **443**
- Hóa đơn hợp lệ để thực nghiệm: **432**

## Loại tài liệu (đã loại trùng)
| loại | số lượng | tỉ lệ |
|---|---|---|
| invoice | 432 | 97.5% |
| error_notice | 5 | 1.1% |
| scanned | 2 | 0.5% |
| encrypted | 2 | 0.5% |
| shipping_label | 1 | 0.2% |
| minutes | 1 | 0.2% |

## Hóa đơn theo năm
| năm | số lượng | tỉ lệ |
|---|---|---|
| 2022 | 91 | 21.1% |
| 2023 | 53 | 12.3% |
| 2024 | 62 | 14.4% |
| 2025 | 97 | 22.5% |
| 2026 | 129 | 29.9% |

## Số trang
| số trang | số lượng | tỉ lệ |
|---|---|---|
| 1 | 308 | 71.3% |
| 2 | 118 | 27.3% |
| 3 | 6 | 1.4% |

## Nền tảng HĐĐT phát hành
`self:<site>` = doanh nghiệp tự vận hành cổng tra cứu (layout riêng).

| nền tảng | số hóa đơn | số người bán |
|---|---|---|
| self:winmart.vn | 81 | 1 |
| misa | 58 | 20 |
| thaison | 58 | 16 |
| bkav | 48 | 17 |
| viettel | 36 | 13 |
| minvoice | 25 | 11 |
| hilo | 23 | 2 |
| einvoice.com.vn | 21 | 2 |
| easyinvoice | 18 | 7 |
| self:thegioididong.com | 9 | 1 |
| vnpt | 9 | 6 |
| newinvoice | 7 | 2 |
| self:aeon.com.vn | 6 | 1 |
| fast | 4 | 4 |
| self:ggg.com.vn | 4 | 1 |
| ipos | 3 | 3 |
| ts24 | 3 | 1 |
| sbo | 3 | 1 |
| vninvoice | 3 | 2 |
| unknown | 2 | 2 |
| self:ehoadondientu.com | 2 | 1 |
| self:concung.com | 1 | 1 |
| self:einvoice.com | 1 | 1 |
| self:vinvoice.vn | 1 | 1 |
| self:ihoadon.vn | 1 | 1 |
| self:nacencomm.vn | 1 | 1 |
| self:fptshop.com.vn | 1 | 1 |
| self:vietinvoice.vn | 1 | 1 |
| smartsign | 1 | 1 |
| vacom | 1 | 1 |

## Người bán (MST ước lượng bằng heuristic)
- Số người bán khác nhau: **113**
- Người bán chỉ có 1 hóa đơn: **58**
- Top 10 người bán chiếm **50.5%** số hóa đơn (phân bố đuôi dài)

| MST | số hóa đơn | nền tảng |
|---|---|---|
| 0104918404-002 | 81 | self:winmart.vn |
| 0315304731-001 | 21 | einvoice.com.vn |
| 0110269067 | 21 | hilo |
| 0100956381 | 20 | thaison |
| 0108392659 | 18 | misa |
| 0313168515-003 | 17 | bkav |
| 0303217354-001 | 11 | self:thegioididong.com |
| 0100109106 | 11 | viettel |
| 0107742477 | 9 | minvoice |
| 0108940873 | 9 | easyinvoice |

## Phần mềm sinh PDF (producer)
| producer | số lượng | tỉ lệ |
|---|---|---|
| jsreport | 75 | 17.4% |
| HiQPdf 9.12 | 62 | 14.4% |
| HiQPdf 11.1 | 52 | 12.0% |
| iTextSharp™ 5.5.11 ©2000-2017 iText Grou | 42 | 9.7% |
| PDFium | 26 | 6.0% |
| Skia/PDF m131 | 25 | 5.8% |
| HiQPdf 10.17 | 24 | 5.6% |
| Select.Pdf Html To Pdf for .NET Communit | 19 | 4.4% |
| Apache FOP Version 2.5 | 14 | 3.2% |
| Powered By Crystal | 11 | 2.5% |
| Developer Express Inc. DXperience (tm) v | 10 | 2.3% |
| iTextSharp™ 5.4.5 ©2000-2013 1T3XT BVBA  | 10 | 2.3% |

## Nhãn sẵn có từ XML TT78
- Hóa đơn có XML ghép được: **13** / 432 (thuộc 4 người bán)
