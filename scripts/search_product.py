import os
import sys
import argparse
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

def search_products(query):
    if not os.path.exists(DATA_DIR):
        print(f"Thư mục dữ liệu {DATA_DIR} không tồn tại.")
        return

    query_lower = query.lower()
    matches = []

    print(f"Đang tìm kiếm từ khóa: '{query}' trong thư mục data/...")
    
    for filename in os.listdir(DATA_DIR):
        if not filename.endswith(".md"):
            continue
        filepath = os.path.join(DATA_DIR, filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                lines = f.readlines()
            
            category_title = filename
            for line in lines:
                if line.startswith("# Danh sách sản phẩm:"):
                    category_title = line.replace("# Danh sách sản phẩm:", "").strip()
                    break
                elif line.startswith("# "):
                    category_title = line.replace("# ", "").strip()
                    break

            for line_no, line in enumerate(lines, 1):
                if query_lower in line.lower():
                    matches.append({
                        "file": filename,
                        "category": category_title,
                        "line_no": line_no,
                        "content": line.strip()
                    })
        except Exception as e:
            print(f"Lỗi đọc file {filename}: {e}")

    if matches:
        print(f"\nTìm thấy {len(matches)} kết quả phù hợp:\n" + "="*50)
        for m in matches:
            print(f"📁 [{m['category']}] ({m['file']}: dòng {m['line_no']})")
            print(f"   {m['content']}\n")
    else:
        print(f"Không tìm thấy kết quả nào cho từ khóa: '{query}'")

def main():
    parser = argparse.ArgumentParser(description="Công cụ tìm kiếm sản phẩm nhanh trong cơ sở dữ liệu Đỉnh Vàng Computer.")
    parser.add_argument("query", nargs="+", help="Từ khóa tìm kiếm (ví dụ: Core i7, RTX 4060, Mainboard)")
    args = parser.parse_args()
    
    query_str = " ".join(args.query)
    search_products(query_str)

if __name__ == "__main__":
    main()
