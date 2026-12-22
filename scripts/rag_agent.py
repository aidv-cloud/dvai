import os
import re
import argparse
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
        """Đọc và lập chỉ mục toàn bộ file Markdown trong thư mục data/."""
        if not os.path.exists(DATA_DIR):
            return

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
                    line_str = line.strip()
                    if line_str.startswith("- [") or line_str.startswith("- **") or "đ" in line_str or "/" in line_str:
                        # Tự động bổ sung host cho tất cả các đường dẫn tương đối trong markdown
                        formatted_line = line_str
                        
                        def fix_url(match):
                            path = match.group(1)
                            # Nếu chưa phải absolute URL (không bắt đầu bằng http:// hoặc https://)
                            if not path.startswith("http://") and not path.startswith("https://"):
                                full_url = urljoin(BASE_URL, path)
                                return f"]({full_url})"
                            return match.group(0)

                        formatted_line = re.sub(r'\]\(([^)]+)\)', fix_url, formatted_line)
                        
                        # Xử lý trường hợp text có chứa link thô dạng `- **Tên:** /path.html` hoặc tương tự
                        def fix_raw_path(match):
                            path = match.group(1)
                            full_url = urljoin(BASE_URL, path)
                            return f": [{full_url}]({full_url})"

                        formatted_line = re.sub(r':\s*(/[a-zA-Z0-9_-]+\.html)', fix_raw_path, formatted_line)

                        self.knowledge_base.append({
                            "file": filename,
                            "category": category_title,
                            "content": formatted_line,
                            "line_no": line_no
                        })
            except Exception as e:
                print(f"Lỗi đọc file {filename}: {e}")

        print(f"[RAG Agent] Đã nạp thành công {len(self.knowledge_base)} mục dữ liệu từ kho tri thức.")

    def query(self, user_query, top_k=5):
        """Tìm kiếm thông tin phù hợp nhất dựa trên truy vấn của người dùng."""
        if not self.knowledge_base:
            return "Kho dữ liệu trống."

        corpus = [item["content"] for item in self.knowledge_base]
        results = process.extract(user_query, corpus, scorer=fuzz.partial_ratio, limit=top_k)
        
        matched_items = []
        seen = set()
        for text, score, idx in results:
            if score > 50:
                item = self.knowledge_base[idx]
                if item["content"] not in seen:
                    seen.add(item["content"])
                    matched_items.append((item, score))

        return matched_items

def main():
    parser = argparse.ArgumentParser(description="Trợ lý RAG Agent tra cứu thông tin sản phẩm Đỉnh Vàng Computer.")
    parser.add_argument("prompt", nargs="+", help="Câu hỏi hoặc từ khóa tìm kiếm của bạn")
    args = parser.parse_args()

    query_str = " ".join(args.prompt)
    agent = DinhVangRAGAgent()

    print(f"\n🤖 [AI Agent] Đang xử lý yêu cầu: '{query_str}'\n" + "="*60)
    results = agent.query(query_str, top_k=6)

    if results:
        print("💡 Các sản phẩm và thông tin phù hợp nhất:")
        for idx, (item, score) in enumerate(results, 1):
            print(f"\n{idx}. 📁 [{item['category']}] (Độ khớp: {score}%)")
            print(f"   {item['content']}")
    else:
        print("Xin lỗi, tôi không tìm thấy thông tin phù hợp với yêu cầu của bạn.")

if __name__ == "__main__":
    main()
