import os
import re
from urllib.parse import urljoin
from web_publisher import publish_product

BASE_URL = "https://www.dinhvangcomputer.vn/"

def publish_stationery_products():
    md_path = "data/Danh_sach_van_phong_pham.md"
    if not os.path.exists(md_path):
        print(f"Không tìm thấy file {md_path}")
        return

    with open(md_path, "r", encoding="utf-8") as f:
        content = f.read()

    pattern = r'- \[(.*?)\]\((.*?)\)\s*\|\s*(.*)'
    matches = re.findall(pattern, content)

    print(f"Tìm thấy {len(matches)} sản phẩm Văn phòng phẩm. Đang đẩy lên MockAPI...")

    for idx, (title, rel_url, price) in enumerate(matches, 1):
        full_url = urljoin(BASE_URL, rel_url)
        sku = f"VP-{idx:02d}"
        
        stock_status = "http://schema.org/OutOfStock" if "Liên Hệ" in price else "http://schema.org/InStock"

        product_data = {
            "Ten_san_pham": title,
            "SKU": sku,
            "Gia_moi": price.strip(),
            "Trang_thai_Ton_kho": stock_status,
            "Mo_ta_chi_tiet_HTML": f"<p>Sản phẩm Văn phòng phẩm chính hãng Đỉnh Vàng Computer. Chất lượng cao, bền đẹp.</p>",
            "url": full_url
        }

        print(f"Đang đẩy: {title} (SKU: {sku})...")
        publish_product(product_data)

if __name__ == "__main__":
    publish_stationery_products()
