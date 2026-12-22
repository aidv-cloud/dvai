# Quy tắc tạo dữ liệu đăng sản phẩm lên website Đỉnh Vàng Computer

Khi người dùng cung cấp thông tin sản phẩm thô (văn bản, bảng giá, PDF hoặc Excel), hãy chuẩn hóa và xuất ra file `.csv` (mã hóa UTF-8 with BOM để mở bằng Excel không lỗi font) lưu vào thư mục `output/` với các cột sau:

1. `SKU`: Mã sản phẩm (nếu không có thì để trống).
2. `Ten_san_pham`: Viết chuẩn SEO theo cấu trúc `[Loại SP] + [Hãng] + [Model] + [Thông số nổi bật]`.
3. `Danh_muc`: Bắt buộc khớp chính xác với 1 trong 24 danh mục sẵn có trong thư mục `data/`.
4. `Gia_ban`: Chỉ ghi số nguyên (ví dụ: `15990000`), không ghi dấu chấm hoặc chữ `đ`.
5. `Gia_goc`: Giá niêm yết trước giảm (nếu có), chỉ ghi số nguyên.
6. `Mo_ta_ngan`: 2–3 dòng tóm tắt điểm nổi bật nhất.
7. `Mo_ta_chi_tiet_HTML`: Trình bày bằng HTML sạch (`<h3>`, `<ul>`, `<li>`, `<table>`) gồm bảng thông số kỹ thuật và ưu điểm chính.
8. `Meta_Title`: Tiêu đề SEO (tối đa 65 ký tự).
9. `Meta_Description`: Mô tả SEO (tối đa 160 ký tự).
10. `Trang_thai`: Luôn ghi `Draft` (Bản nháp).

**Quy tắc bắt buộc:**
- Không tự bịa thông số kỹ thuật không có trong dữ liệu nguồn.
- Nếu thiếu giá bán, ghi `Liên hệ`.

## Quy tắc lọc F12/ldJson & tự động đăng/cập nhật

1. **Nguồn đầu vào F12/ldJson:**
   - Chỉ trích xuất object có `@type="Product"` (hoặc trong `@graphify-out\.graphify_build_state.json`).
   - Bỏ qua hoàn toàn: `Corporation`, `NewsArticle`, `LocalBusiness`, `ItemPage`, `aggregateRating`, `review`, `priceValidUntil`.

2. **Thuộc tính cần lấy & phân vai trò:**
   - Khóa đối chiếu: `sku` (ưu tiên), `url` (giữ slug cũ khi cập nhật).
   - Bắt buộc chuẩn hóa: `name/title`, `offers.price` (số nguyên, không `.0`), `offers.availability` (map tồn kho), `brand.name`, `description` (ưu tiên bản đầy đủ hơn desc bị cắt `...`), `image`.
   - Lấy có kiểm soát (đối chiếu với `name` trước khi ghi): `color`, `material`, `offers.itemCondition`, `hasMerchantReturnPolicy`.
   - Bổ sung theo chuẩn hệ thống: `Danh_muc` (khớp danh mục trong `data/`), `Gia_goc` (để trống nếu không có, không tự bịa), `Trang_thai` (mặc định `Draft` khi tạo mới).

3. **Nguyên tắc an toàn khi cập nhật tự động:**
   - Tạo mới luôn để `Draft`.
   - Khi cập nhật bản ghi đã có: chỉ cập nhật giá/tồn kho (và ảnh nếu thiếu); không tự ghi đè `url/slug` hay nội dung mô tả đã tối ưu nếu chưa có xác nhận.
   - Không tự ý xóa sản phẩm (nếu hết hàng thì đổi trạng thái/tồn kho).
