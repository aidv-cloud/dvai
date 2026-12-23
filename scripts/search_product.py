import os
import sys
import argparse
from datetime import datetime
from rapidfuzz import process, fuzz

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

def search_products(query, category_filter=None, top_k=5):
    if not os.path.exists(DATA_DIR):
        print(f"Thư mục dữ liệu {DATA_DIR} không tồn tại.")
        return

    items = []
    for filename in os.listdir(DATA_DIR):
        if not filename.endswith(".md"):
            continue
        filepath = os.path.join(DATA_DIR, filename)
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

            current_item_lines = []
            for line in lines:
                line_str = line.strip()
                if line_str.startswith("- ["):
                    if current_item_lines:
                        items.append({
                            "source_file": filename,
                            "category": category_name,
                            "updated_at": updated_at,
                            "content": "\n".join(current_item_lines)
                        })
                        current_item_lines = []
                if line_str:
                    current_item_lines.append(line_str)

            if current_item_lines:
                items.append({
                    "source_file": filename,
                    "category": category_name,
                    "updated_at": updated_at,
                    "content": "\n".join(current_item_lines)
                })
        except Exception as e:
            print(f"Lỗi đọc file {filename}: {e}")

    # Lọc theo category nếu có
    if category_filter:
        cf_lower = category_filter.lower()
        items = [i for i in items if cf_lower in i["category"].lower() or cf_lower in i["source_file"].lower()]

    if not items:
        print("Không có dữ liệu phù hợp.")
        return

    corpus = [i["content"] for i in items]
    results = process.extract(query, corpus, scorer=fuzz.partial_ratio, limit=top_k)

    print(f"Đang tìm kiếm từ khóa: '{query}' (Category: {category_filter or 'Tất cả'}, Top-K: {top_k})...\n" + "="*60)
    
    matched = []
    seen = set()
    for text, score, idx in results:
        if score > 40:
            item = items[idx]
            if item["content"] not in seen:
                seen.add(item["content"])
                matched.append((item, score))

    if matched:
        print(f"Tìm thấy {len(matched)} kết quả phù hợp:\n" + "="*60)
        for idx, (m, score) in enumerate(matched, 1):
            print(f"{idx}. 📁 Danh mục: [{m['category']}] | File: {m['source_file']} | Cập nhật: {m['updated_at']} (Độ khớp: {score}%)")
            print(f"   ------------------------------------------------------------")
            print(f"   {m['content']}\n")
    else:
        print(f"Không tìm thấy kết quả nào cho từ khóa: '{query}'")

def main():
    parser = argparse.ArgumentParser(description="Công cụ tìm kiếm sản phẩm nhanh trong cơ sở dữ liệu Đỉnh Vàng Computer.")
    parser.add_argument("query", nargs="+", help="Từ khóa tìm kiếm (ví dụ: Core i7, RTX 4060, Mainboard)")
    parser.add_argument("--category", default=None, help="Lọc theo danh mục (ví dụ: laptop, man hinh)")
    parser.add_argument("--top-k", type=int, default=5, help="Giới hạn số lượng kết quả (mặc định: 5)")
    args = parser.parse_args()
    
    query_str = " ".join(args.query)
    search_products(query_str, category_filter=args.category, top_k=args.top_k)

if __name__ == "__main__":
    main()
