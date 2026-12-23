import os
import re
import argparse
from datetime import datetime
from urllib.parse import urljoin
from rapidfuzz import process, fuzz

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
BASE_URL = "https://www.dinhvangcomputer.vn/"

class DinhVangRAGAgent:
    def __init__(self):
        self.knowledge_base = []
        self.load_data()

    def load_data(self):
        """Đọc và lập chỉ mục toàn bộ file Markdown trong thư mục data/ theo từng sản phẩm/mục nguyên vẹn."""
        if not os.path.exists(DATA_DIR):
            return

        for filename in os.listdir(DATA_DIR):
            if not filename.endswith(".md"):
                continue
            filepath = os.path.join(DATA_DIR, filename)
            try:
                # Lấy thời gian cập nhật file (updated_at)
                mtime = os.path.getmtime(filepath)
                updated_at = datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S')

                with open(filepath, "r", encoding="utf-8") as f:
                    lines = f.readlines()

                # Xác định danh mục chuẩn từ tên file hoặc tiêu đề đầu file
                category_name = filename.replace("Danh_sach_", "").replace(".md", "").replace("_", " ").title()
                for line in lines:
                    if line.startswith("# Danh sách sản phẩm:"):
                        category_name = line.replace("# Danh sách sản phẩm:", "").strip()
                        break
                    elif line.startswith("# "):
                        category_name = line.replace("# ", "").strip()
                        break

                current_item_lines = []
                for line_no, line in enumerate(lines, 1):
                    line_str = line.strip()
                    # Nếu gặp dòng sản phẩm mới bắt đầu bằng '- ['
                    if line_str.startswith("- ["):
                        if current_item_lines:
                            self._add_chunk(filename, category_name, updated_at, current_item_lines)
                            current_item_lines = []
                    
                    if line_str:
                        current_item_lines.append(line_str)

                if current_item_lines:
                    self._add_chunk(filename, category_name, updated_at, current_item_lines)

            except Exception as e:
                print(f"Lỗi đọc file {filename}: {e}")

        print(f"[RAG Agent] Đã nạp thành công {len(self.knowledge_base)} chunk sản phẩm/mục từ kho tri thức.")

    def _add_chunk(self, filename, category, updated_at, item_lines):
        content_raw = "\n".join(item_lines)
        
        # Tự động bổ sung host cho tất cả các đường dẫn tương đối trong markdown
        def fix_url(match):
            path = match.group(1)
            if not path.startswith("http://") and not path.startswith("https://"):
                full_url = urljoin(BASE_URL, path)
                return f"]({full_url})"
            return match.group(0)

        formatted_content = re.sub(r'\]\(([^)]+)\)', fix_url, content_raw)

        self.knowledge_base.append({
            "source_file": filename,
            "category": category,
            "updated_at": updated_at,
            "content": formatted_content
        })

    def query(self, user_query, category_filter=None, top_k=3):
        """Tìm kiếm thông tin phù hợp nhất dựa trên truy vấn của người dùng, hỗ trợ lọc theo category và giới hạn top_k."""
        if not self.knowledge_base:
            return []

        # Lọc theo category nếu được chỉ định
        candidates = self.knowledge_base
        if category_filter:
            cf_lower = category_filter.lower()
            candidates = [item for item in self.knowledge_base if cf_lower in item["category"].lower() or cf_lower in item["source_file"].lower()]
            if not candidates:
                candidates = self.knowledge_base # fallback nếu không khớp bộ lọc

        corpus = [item["content"] for item in candidates]
        results = process.extract(user_query, corpus, scorer=fuzz.partial_ratio, limit=top_k)
        
        matched_items = []
        seen = set()
        for text, score, idx in results:
            if score > 40:
                item = candidates[idx]
                if item["content"] not in seen:
                    seen.add(item["content"])
                    matched_items.append((item, score))

        return matched_items

def main():
    parser = argparse.ArgumentParser(description="Trợ lý RAG Agent tra cứu thông tin sản phẩm Đỉnh Vàng Computer.")
    parser.add_argument("prompt", nargs="+", help="Câu hỏi hoặc từ khóa tìm kiếm của bạn")
    parser.add_argument("--category", default=None, help="Lọc theo danh mục sản phẩm (ví dụ: laptop, man hinh)")
    parser.add_argument("--top-k", type=int, default=3, help="Giới hạn số lượng kết quả trả về (mặc định: 3 để tiết kiệm token)")
    args = parser.parse_args()

    query_str = " ".join(args.prompt)
    agent = DinhVangRAGAgent()

    print(f"\n🤖 [AI Agent] Đang xử lý yêu cầu: '{query_str}' (Category: {args.category or 'Tất cả'}, Top-K: {args.top_k})\n" + "="*60)
    results = agent.query(query_str, category_filter=args.category, top_k=args.top_k)

    if results:
        print(f"💡 Tìm thấy {len(results)} kết quả phù hợp nhất:")
        for idx, (item, score) in enumerate(results, 1):
            print(f"\n{idx}. 📁 Danh mục: [{item['category']}] | File: {item['source_file']} | Cập nhật: {item['updated_at']} (Độ khớp: {score}%)")
            print(f"   ------------------------------------------------------------")
            print(f"   {item['content']}")
    else:
        print("Xin lỗi, tôi không tìm thấy thông tin phù hợp với yêu cầu của bạn.")

if __name__ == "__main__":
    main()
