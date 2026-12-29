import os
import re
import sqlite3
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
DB_PATH = os.path.join(OUTPUT_DIR, "products.db")

def parse_price(price_raw):
    price_raw = price_raw.strip()
    if not price_raw or "liên hệ" in price_raw.lower():
        return None, None, 1

    parts = price_raw.split("/")
    prices = []
    for part in parts:
        digits = re.sub(r'\D', '', part)
        if digits:
            prices.append(int(digits))
        else:
            prices.append(None)

    price_int = prices[0] if len(prices) > 0 else None
    orig_price_int = prices[1] if len(prices) > 1 and prices[1] is not None else None
    
    if orig_price_int is not None and price_int is not None and orig_price_int < price_int:
        price_int, orig_price_int = orig_price_int, price_int

    is_contact = 0 if price_int is not None else 1
    return price_int, orig_price_int, is_contact

def build_database():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_file TEXT,
        category TEXT,
        name TEXT,
        price_raw TEXT,
        price_int INTEGER,
        orig_price_int INTEGER,
        is_contact_price INTEGER,
        url TEXT,
        raw_content TEXT,
        updated_at TEXT
    );
    """)

    cursor.execute("""
    CREATE VIRTUAL TABLE IF NOT EXISTS products_fts USING fts5(
        name,
        category,
        raw_content,
        content='products',
        content_rowid='id'
    );
    """)

    if not os.path.exists(DATA_DIR):
        print(f"[LỖI] Thư mục data không tồn tại: {DATA_DIR}")
        return

    total_products = 0
    total_integer_price = 0
    total_contact_price = 0
    zero_parsed_files = []

    md_files = [f for f in os.listdir(DATA_DIR) if f.endswith(".md") and f.startswith("Danh_sach_")]
    
    for filename in sorted(md_files):
        filepath = os.path.join(DATA_DIR, filename)
        file_products_count = 0
        try:
            mtime = os.path.getmtime(filepath)
            updated_at = datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S')

            with open(filepath, "r", encoding="utf-8") as f:
                lines = f.readlines()

            category_name = filename.replace("Danh_sach_", "").replace(".md", "").replace("_", " ").title()
            for line in lines:
                if line.startswith("# Danh sách sản phẩm:"):
                    category_name = line.replace("# Danh sách sản phẩm:", "").strip()
                    break
                elif line.startswith("# "):
                    category_name = line.replace("# ", "").strip()
                    break

            product_pattern = re.compile(r'^\s*-\s+\[(.*?)\]\((.*?)\)\s*\|\s*(.*)$')

            for line in lines:
                line_str = line.strip()
                match = product_pattern.match(line_str)
                if match:
                    name = match.group(1).strip()
                    rel_url = match.group(2).strip()
                    price_raw = match.group(3).strip()

                    if rel_url.startswith("http://") or rel_url.startswith("https://"):
                        url = rel_url
                    else:
                        url = "https://www.dinhvangcomputer.vn/" + rel_url.lstrip("/")

                    price_int, orig_price_int, is_contact = parse_price(price_raw)
                    raw_content = line_str

                    cursor.execute("""
                    INSERT INTO products (source_file, category, name, price_raw, price_int, orig_price_int, is_contact_price, url, raw_content, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (filename, category_name, name, price_raw, price_int, orig_price_int, is_contact, url, raw_content, updated_at))

                    file_products_count += 1
                    total_products += 1
                    if is_contact:
                        total_contact_price += 1
                    else:
                        total_integer_price += 1

            if file_products_count == 0:
                zero_parsed_files.append(filename)

        except Exception as e:
            print(f"[CẢNH BÁO] Lỗi khi xử lý file {filename}: {e}")
            zero_parsed_files.append(filename)

    cursor.execute("""
    INSERT INTO products_fts(rowid, name, category, raw_content)
    SELECT id, name, category, raw_content FROM products;
    """)

    conn.commit()
    conn.close()

    print("=== THỐNG KÊ XÂY DỰNG CƠ SỞ DỮ LIỆU SẢN PHẨM ===")
    print(f"- Tổng số sản phẩm: {total_products}")
    print(f"- Số mẫu có giá số nguyên: {total_integer_price}")
    print(f"- Số mẫu 'Liên Hệ': {total_contact_price}")
    print(f"- Danh sách file có 0 dòng parse được: {zero_parsed_files if zero_parsed_files else 'Không có (Tất cả file đều parse thành công)'}")
    print(f"- Database đã lưu tại: {DB_PATH}")

if __name__ == "__main__":
    build_database()
