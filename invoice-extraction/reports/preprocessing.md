# Tiền xử lý dữ liệu: làm sạch, giá trị thiếu, mã hóa
Sinh bởi `python -m src.profiling` trên **432** hóa đơn dùng được.

## 1. Làm sạch
### Phễu lọc tài liệu
| bước | số tài liệu |
|---|---|
| Toàn bộ file PDF (kể cả trong ZIP) | 468 |
| Bỏ bản trùng byte (cùng MD5) | 444 |
| Bỏ bản trùng nội dung (cùng XML/ký hiệu-số) | 443 |
| Bỏ tài liệu không phải hóa đơn / không đọc được text | 432 |

### Lỗi ký tự trong text layer thô (trước `clean_text`)
| vấn đề | số hóa đơn | tỉ lệ |
|---|---|---|
| MST tách từng chữ số | 123 | 28.5% |
| Unicode tổ hợp (NFD) | 44 | 10.2% |
| Soft hyphen (U+00AD) | 26 | 6.0% |
| Khoảng trắng không ngắt (U+00A0) | 0 | 0.0% |
| Ký tự vô hình (U+200B…) | 0 | 0.0% |
| Ký tự điều khiển | 0 | 0.0% |
| Ký tự lỗi U+FFFD | 0 | 0.0% |
| Ký tự vùng Private Use | 0 | 0.0% |
| Nghi font cũ TCVN3/VNI | 0 | 0.0% |

- Tên người mua in **không dấu** ("CONG TY TNHH TIN HOC NHAT NAM"): **2** HĐ
- Mẫu số dính liền ký hiệu ("1C22TAS"): **374** HĐ
- Nhãn song ngữ Việt/Anh: **330** HĐ (76.4%)

## 2. Giá trị thiếu
### Trường không dò thấy trong text (theo nhãn in sẵn hoặc giá trị cố định của người mua)
| trường | tên trong schema | không dò thấy | tỉ lệ thiếu |
|---|---|---|---|
| Mã CQT | tax_authority_code | 86 | 19.9% |
| Tiền trước thuế | total_before_tax | 37 | 8.6% |
| Bảng hàng hóa | items | 18 | 4.2% |
| Thuế suất | tax_rate | 14 | 3.2% |
| Hình thức TT | payment_method | 12 | 2.8% |
| Tổng thanh toán | total_payment | 11 | 2.5% |
| Địa chỉ người mua | buyer_address | 6 | 1.4% |
| MST người bán | seller_tax_code | 2 | 0.5% |
| Tiền thuế | total_tax | 2 | 0.5% |
| Tên người mua | buyer_name | 2 | 0.5% |
| Số tiền bằng chữ | amount_in_words | 2 | 0.5% |
| Mẫu số | template_code | 1 | 0.2% |
| Ngày lập | issue_date | 1 | 0.2% |
| MST người mua | buyer_tax_code | 1 | 0.2% |
| Ký hiệu | series | 1 | 0.2% |
| Số hóa đơn | number | 0 | 0.0% |

- Ký hiệu loại **K** (không mã CQT): **58** HĐ, trong đó không có nhãn "Mã CQT": **53** → null hợp lệ.
- Ký hiệu loại **C** (có mã CQT) nhưng không dò thấy nhãn "Mã CQT": **0** / 341 HĐ.
- Ký hiệu dạng cũ TT32 ("UR/22E"), không theo cấu trúc TT78: **32** HĐ.
- Thiếu "tiền trước thuế" theo nền tảng (mẫu chỉ in tiền theo từng thuế suất, suy ra được bằng tổng): hilo 21, viettel 8, self:aeon.com.vn 6, misa 1, self:vietinvoice.vn 1
- Năm trong ký hiệu khác năm của thư mục: **4** HĐ (hóa đơn lập cuối năm, kê khai năm sau).

### Null trong nhãn XML (13 hóa đơn)
| trường | số null | tỉ lệ |
|---|---|---|
| tax_authority_code | 1 | 7.7% |
| total_discount | 10 | 76.9% |

## 3. Mã hóa biến phân loại
### Loại hóa đơn (chữ thứ 4 của ký hiệu)
| loại | số hóa đơn |
|---|---|
| M | 214 |
| T | 177 |
| TT32 (ký hiệu cũ) | 32 |
| D | 8 |
| (không tách được) | 1 |

### Nền tảng sau khi gộp đuôi dài
| platform_group | số hóa đơn |
|---|---|
| self | 109 |
| thaison | 58 |
| misa | 58 |
| bkav | 48 |
| other | 36 |
| viettel | 36 |
| minvoice | 25 |
| hilo | 23 |
| einvoice.com.vn | 21 |
| easyinvoice | 18 |

- Cột one-hot trong `doc_features.csv`: 13 (`plat_bkav`, `plat_easyinvoice`, `plat_einvoice.com.vn`, `plat_hilo`, `plat_minvoice`, `plat_misa`, `plat_other`, `plat_self`, `plat_thaison`, `plat_viettel`, `kind_D`, `kind_M`, `kind_T`)
