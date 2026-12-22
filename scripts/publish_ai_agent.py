import os
import re
from urllib.parse import urljoin
from web_publisher import publish_product

BASE_URL = "https://www.dinhvangcomputer.vn/"

def publish_ai_agent_products():
    md_path = "data/Danh_sach_ai_agent_computer.md"
    if not os.path.exists(md_path):
        print(f"Không tìm thấy file {md_path}")
        return

    with open(md_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Regex bắt các dòng sản phẩm dạng: - [Tên sản phẩm](url) | Giá
    pattern = r'- \[(.*?)\]\((.*?)\)\s*\|\s*(.*)'
    matches = re.findall(pattern, content)

    print(f"Tìm thấy {len(matches)} sản phẩm AI Agent Computer. Đang đẩy lên MockAPI...")

    for idx, (title, rel_url, price) in enumerate(matches, 1):
        full_url = urljoin(BASE_URL, rel_url)
        sku = f"AI-AGENT-0{idx}"
        
        # Xác định trạng thái tồn kho
        stock_status = "http://schema.org/OutOfStock" if "Liên Hệ" in price else "http://schema.org/InStock"

        product_data = {
            "Ten_san_pham": title,
            "SKU": sku,
            "Gia_moi": price.strip(),
            "Trang_thai_Ton_kho": stock_status,
            "Mo_ta_chi_tiet_HTML": f"<p>Sản phẩm AI Agent Computer chính hãng Đỉnh Vàng Computer. Bảo hành 12 tháng.</p>",
            "image": f"https://www.dinhvangcomputer.vn/upload/{sku.lower()}.jpg",
            "url": full_url
        }

        print(f"Đang đẩy: {title}...")
        publish_product(product_data)

if __name__ == "__main__":
    publish_ai_agent_products()
