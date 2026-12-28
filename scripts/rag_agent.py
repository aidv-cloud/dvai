import re
import os
import pickle
import hashlib
import argparse
from pathlib import Path
from datetime import datetime
from urllib.parse import urljoin
from rapidfuzz import process, fuzz

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
CACHE_DIR = OUTPUT_DIR / "rag_cache"
BASE_URL = "https://www.dinhvangcomputer.vn/"

class RAGResultList(list):
    def __init__(self, items=None, total_matched=0):
        super().__init__(items or [])
        self.total_matched = total_matched

class DinhVangRAGAgent:
    def __init__(self, rebuild_index=False):
        self.knowledge_base = []
        self.graph_nodes = []
        self.model = None
        self.index = None
        self.init_embeddings(rebuild_index=rebuild_index)
        self.load_graph()

    def get_corpus_hash(self):
        """Tính hash MD5 toàn bộ các file trong thư mục data/ để kiểm tra thay đổi cache."""
        hasher = hashlib.md5()
        if DATA_DIR.exists():
            for filepath in sorted(DATA_DIR.glob("*.md")):
                hasher.update(filepath.name.encode('utf-8'))
                hasher.update(str(filepath.stat().st_mtime).encode('utf-8'))
                hasher.update(str(filepath.stat().st_size).encode('utf-8'))
        return hasher.hexdigest()

    def save_cache(self, corpus_hash):
        """Lưu FAISS index, metadata và cache hash vào output/rag_cache/."""
        try:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            with open(CACHE_DIR / "cache_hash.txt", "w", encoding="utf-8") as f:
                f.write(corpus_hash)
            with open(CACHE_DIR / "metadata.pkl", "wb") as f:
                pickle.dump(self.knowledge_base, f)
            if self.index is not None:
                import faiss
                faiss.write_index(self.index, str(CACHE_DIR / "index.faiss"))
            print("[RAG Agent] Đã lưu RAG cache thành công vào output/rag_cache/.")
        except Exception as e:
            print(f"[RAG Agent] Lỗi lưu cache: {e}")

    def load_cache(self, corpus_hash):
        """Nạp cache nếu hash không đổi."""
        try:
            hash_file = CACHE_DIR / "cache_hash.txt"
            meta_file = CACHE_DIR / "metadata.pkl"
            index_file = CACHE_DIR / "index.faiss"

            if hash_file.exists() and meta_file.exists() and index_file.exists():
                with open(hash_file, "r", encoding="utf-8") as f:
                    saved_hash = f.read().strip()
                if saved_hash == corpus_hash:
                    with open(meta_file, "rb") as f:
                        self.knowledge_base = pickle.load(f)
                    import faiss
                    self.index = faiss.read_index(str(index_file))
                    print(f"[RAG Agent] Đã nạp thành công {len(self.knowledge_base)} chunks từ RAG cache (FAISS index hợp lệ).")
                    return True
        except Exception as e:
            print(f"[RAG Agent] Lỗi đọc cache: {e}")
        return False

    def parse_price(self, price_raw):
        """Phân tích chuỗi giá thành số nguyên (price_int, orig_price_int, is_contact_price)."""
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

    def parse_price_query(self, query_str):
        """Tách ngưỡng giá (min_price, max_price) từ câu hỏi tự nhiên của người dùng."""
        q = query_str.lower()
        min_price = None
        max_price = None

        def to_num(val_str, unit_str):
            try:
                val = float(val_str.replace(',', '.'))
                unit = (unit_str or '').lower()
                if any(u in unit for u in ['triệu', 'tr', 'củ']):
                    return int(val * 1_000_000)
                elif any(u in unit for u in ['k', 'nghìn', 'ngàn']):
                    return int(val * 1_000)
                elif val < 1000: # Mặc định là triệu nếu số nhỏ
                    return int(val * 1_000_000)
                return int(val)
            except:
                return None

        # Pattern: từ X đến Y / X - Y triệu
        m_range = re.search(r'(?:từ|khoảng)?\s*(\d+(?:[.,]\d+)?)\s*(triệu|tr|củ|k|nghìn|ngàn)?\s*(?:đến|tới|-)\s*(\d+(?:[.,]\d+)?)\s*(triệu|tr|củ|k|nghìn|ngàn)?', q)
        if m_range:
            val1, unit1, val2, unit2 = m_range.groups()
            min_price = to_num(val1, unit1 or unit2)
            max_price = to_num(val2, unit2 or unit1)
            return min_price, max_price

        # Pattern: dưới X triệu / củ / tr / k
        m_under = re.search(r'dưới\s+(\d+(?:[.,]\d+)?)\s*(triệu|tr|củ|k|nghìn|ngàn)?', q)
        if m_under:
            val = m_under.group(1)
            unit = m_under.group(2)
            max_price = to_num(val, unit)

        # Pattern: trên / từ X triệu (không có đến)
        m_over = re.search(r'(?:trên|từ|hơn)\s+(\d+(?:[.,]\d+)?)\s*(triệu|tr|củ|k|nghìn|ngàn)?', q)
        if m_over and not max_price:
            val = m_over.group(1)
            unit = m_over.group(2)
            min_price = to_num(val, unit)

        return min_price, max_price

    def load_data(self):
        """Đọc và lập chỉ mục toàn bộ file Markdown trong thư mục data/ theo từng sản phẩm/mục nguyên vẹn."""
        if not DATA_DIR.exists():
            return

        for filepath in DATA_DIR.glob("*.md"):
            filename = filepath.name
            try:
                mtime = filepath.stat().st_mtime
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
                for line_str in (l.strip() for l in lines):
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
        
        price_raw = ""
        for line in item_lines:
            if "|" in line:
                parts = line.split("|")
                if len(parts) >= 2:
                    price_raw = parts[-1].strip()
        
        price_int, orig_price_int, is_contact_price = self.parse_price(price_raw)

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
            "content": formatted_content,
            "price_int": price_int,
            "orig_price_int": orig_price_int,
            "is_contact_price": is_contact_price
        })

    def init_embeddings(self, rebuild_index=False):
        """Khởi tạo mô hình Embedding tiếng Việt và chỉ mục FAISS (hoặc nạp từ cache)."""
        corpus_hash = self.get_corpus_hash()

        if not rebuild_index and self.load_cache(corpus_hash):
            return

        if not self.knowledge_base:
            self.load_data()

        if not self.knowledge_base:
            return

        try:
            from sentence_transformers import SentenceTransformer
            import faiss
            import numpy as np
            
            print("[RAG Agent] Đang khởi tạo mô hình Semantic Embedding (keepitreal/vietnamese-sbert)...")
            self.model = SentenceTransformer('keepitreal/vietnamese-sbert')
            
            corpus = [item["content"] for item in self.knowledge_base]
            embeddings = self.model.encode(corpus, show_progress_bar=False)
            
            dimension = embeddings.shape[1]
            self.index = faiss.IndexFlatL2(dimension)
            self.index.add(np.array(embeddings).astype('float32'))
            print(f"[RAG Agent] Đã tạo FAISS Vector Index thành công với {len(corpus)} vectors.")
            
            self.save_cache(corpus_hash)
        except Exception as e:
            print(f"[RAG Agent] Chạy ở chế độ Lexical Search (Rapidfuzz fallback). Embedding init note: {e}")

    def load_graph(self):
        """Đọc knowledge graph từ graphify-out/graph.json nếu tồn tại."""
        graph_path = BASE_DIR / "graphify-out" / "graph.json"
        if graph_path.exists():
            try:
                import json
                with open(graph_path, "r", encoding="utf-8") as f:
                    g_data = json.load(f)
                    self.graph_nodes = g_data.get("nodes", [])
                print(f"[Graph Agent] Đã nạp thành công {len(self.graph_nodes)} nodes từ knowledge graph.")
            except Exception as e:
                print(f"Lỗi đọc graph.json: {e}")

    def query(self, user_query, category_filter=None, top_k=5, max_price=None):
        """Tìm kiếm thông tin phù hợp với pre-filtering (danh mục + mức giá) và hybrid scoring."""
        if not self.knowledge_base:
            return RAGResultList([], total_matched=0)

        # 1. Tách ngưỡng giá từ câu hỏi tự nhiên
        min_price, parsed_max_price = self.parse_price_query(user_query)
        effective_max_price = max_price if max_price is not None else parsed_max_price

        # 2. Lọc candidates TRƯỚC khi chạy FAISS/BM25
        candidates = self.knowledge_base
        query_lower = user_query.lower()
        is_policy_query = any(k in query_lower for k in ["chính sách", "bảo hành", "đổi trả", "hướng dẫn", "thanh toán", "vận chuyển"])
        is_home_query = any(k in query_lower for k in ["trang chủ", "giới thiệu", "cửa hàng", "địa chỉ", "liên hệ", "số điện thoại", "hotline", "kỹ thuật", "tổng đài"])
        is_contact_filter = any(k in query_lower for k in ["giá liên hệ", "liên hệ báo giá", "báo giá trực tiếp"])

        # Đặc biệt: "giá liên hệ" không phải hỏi thông tin trang chủ
        if is_contact_filter:
            is_home_query = False

        if category_filter:
            cf_lower = category_filter.lower()
            candidates = [item for item in candidates if cf_lower in item["category"].lower() or cf_lower in item["source_file"].lower()]
        elif is_policy_query:
            candidates = [item for item in candidates if "Chinh_sach" in item["source_file"]] or candidates
        elif is_home_query:
            candidates = [item for item in candidates if "Trang_chu" in item["source_file"]] or candidates
        elif is_contact_filter:
            candidates = [
                item for item in candidates
                if item["source_file"].startswith("Danh_sach_") and item["is_contact_price"] == 1
            ] or candidates
        else:
            keyword_file_map = {
                "laptop": "Danh_sach_laptop.md",
                "màn hình": "Danh_sach_man_hinh_may_tinh.md",
                "man hinh": "Danh_sach_man_hinh_may_tinh.md",
                "vga": "Danh_sach_vga_card_man_hinh.md",
                "card": "Danh_sach_vga_card_man_hinh.md",
                "cpu": "Danh_sach_cpu_bo_vi_xu_ly.md",
                "mainboard": "Danh_sach_mainboard.md",
                "main": "Danh_sach_mainboard.md",
                "ram": "Danh_sach_ram_bo_nho_trong.md",
                "ssd": "Danh_sach_hdd_ssd_nas.md",
                "hdd": "Danh_sach_hdd_ssd_nas.md",
                "ổ cứng": "Danh_sach_hdd_ssd_nas.md",
                "nguồn": "Danh_sach_psu_nguon_may_tinh.md",
                "psu": "Danh_sach_psu_nguon_may_tinh.md",
                "case": "Danh_sach_case_vo_may_tinh.md",
                "vỏ máy": "Danh_sach_case_vo_may_tinh.md",
                "máy in": "Danh_sach_may_in.md",
                "camera": "Danh_sach_camera_quan_sat_bao_dong.md",
                "router": "Danh_sach_thiet_bi_mang.md",
                "switch": "Danh_sach_thiet_bi_mang.md",
                "thiết bị mạng": "Danh_sach_thiet_bi_mang.md",
                "server": "Danh_sach_may_tinh_de_ban_pc_server.md",
                "pc": "Danh_sach_may_tinh_de_ban_pc_server.md",
                "workstation": "Danh_sach_may_tinh_de_ban_pc_server.md",
                "máy tính để bàn": "Danh_sach_may_tinh_de_ban_pc_server.md",
                "kiosk": "Danh_sach_kiosk.md",
            }
            
            matched_file = None
            for kw, fname in keyword_file_map.items():
                if kw in query_lower:
                    matched_file = fname
                    break
            
            if matched_file:
                candidates = [item for item in candidates if item["source_file"] == matched_file]
            elif is_contact_filter:
                candidates = [item for item in candidates if item["is_contact_price"] == 1]
            else:
                product_candidates = [item for item in candidates if item["source_file"].startswith("Danh_sach_")]
                if product_candidates:
                    candidates = product_candidates

        # Lọc theo mức giá nếu có
        if min_price is not None or effective_max_price is not None:
            price_filtered = []
            for item in candidates:
                p = item.get("price_int")
                if p is not None:
                    if min_price is not None and p < min_price:
                        continue
                    if effective_max_price is not None and p > effective_max_price:
                        continue
                    price_filtered.append(item)
            candidates = price_filtered

        total_matched = len(candidates)
        if not candidates:
            return RAGResultList([], total_matched=0)

        # 3. Guardrail: Stopwords & OOS Checking
        stopwords = {
            "của", "cho", "này", "kia", "như", "thế", "nào", "bao", "nhiêu",
            "tìm", "giúp", "tôi", "shop", "mình", "hôm", "nay", "viết", "làm",
            "cách", "tại", "đâu", "giá", "đi", "được", "không", "có", "là", "và",
            "dưới", "trên", "từ", "đến", "khoảng", "tầm", "hơn", "triệu", "củ",
            "nghìn", "ngàn", "tr", "vnđ", "vnd", "đồng",
        }
        has_price_filter = (min_price is not None or effective_max_price is not None)
        query_tokens = [
            t for t in query_lower.split()
            if t not in stopwords and len(t) >= 2 and not re.fullmatch(r"[\d\.,]+", t)
        ]

        # Nếu query sau khi lọc stopword quá ngắn/rỗng và không phải intent đặc biệt -> OOS
        if not query_tokens and not (is_policy_query or is_home_query or is_contact_filter or has_price_filter):
            return RAGResultList([], total_matched=0)

        matched_items = []
        seen = set()
        candidates_set = set(id(item) for item in candidates)

        # 4. Semantic Search với FAISS
        if self.model and self.index:
            try:
                import numpy as np
                query_vector = self.model.encode([user_query], show_progress_bar=False)
                distances, indices = self.index.search(np.array(query_vector).astype('float32'), len(self.knowledge_base))
                for idx, dist in zip(indices[0], distances[0]):
                    if 0 <= idx < len(self.knowledge_base):
                        item = self.knowledge_base[idx]
                        if id(item) in candidates_set and item["content"] not in seen:
                            seen.add(item["content"])
                            score = max(0.0, 100.0 - float(dist) * 10)
                            # Kiểm tra token overlap sơ bộ cho semantic search
                            content_tokens = set(item["content"].lower().split())
                            overlap = len([t for t in query_tokens if t in content_tokens])
                            if overlap > 0 or is_policy_query or is_home_query or min_price is not None or max_price is not None:
                                matched_items.append((item, score))
                                if len(matched_items) >= top_k:
                                    break
                if matched_items:
                    return RAGResultList(matched_items, total_matched=total_matched)
            except Exception as e:
                pass

        # 5. Fallback: Lexical Search với siết chặt OOS
        corpus = [item["content"] for item in candidates]
        results = process.extract(user_query, corpus, scorer=fuzz.token_set_ratio, limit=top_k * 3)

        for text, score, idx in results:
            item = candidates[idx]
            content_lower = item["content"].lower()
            content_tokens = set(content_lower.split())
            
            matched_tokens = [t for t in query_tokens if t in content_tokens]
            token_overlap_ratio = len(matched_tokens) / len(query_tokens) if query_tokens else 0
            
            # Siết chặt điều kiện PASS cho Lexical
            final_score = (score * 0.4) + (token_overlap_ratio * 60)

            skip_lexical_guard = (is_policy_query or is_home_query or is_contact_filter or has_price_filter)

            # Domain Guard: Nếu không có token quan trọng nào khớp -> Bỏ qua
            if not matched_tokens and not skip_lexical_guard:
                continue

            # Chặn OOS: Nếu tỷ lệ overlap quá thấp (< 40%) và score không quá cao
            if token_overlap_ratio < 0.4 and final_score < 60 and not skip_lexical_guard:
                continue

            if item["content"] not in seen:
                seen.add(item["content"])
                matched_items.append((item, final_score))
                if len(matched_items) >= top_k:
                    break

        return RAGResultList(matched_items, total_matched=total_matched)

    def query_graph(self, user_query, top_k=2):
        """Truy vấn các node liên quan từ knowledge graph (Graphify) dựa trên truy vấn của người dùng."""
        if not self.graph_nodes:
            return []
        labels = [node.get("label", "") for node in self.graph_nodes if node.get("label")]
        results = process.extract(user_query, labels, scorer=fuzz.partial_ratio, limit=top_k)
        matched_nodes = []
        seen = set()
        for label, score, idx in results:
            if score > 40:
                node = self.graph_nodes[idx]
                if node["label"] not in seen:
                    seen.add(node["label"])
                    matched_nodes.append((node, score))
        return matched_nodes

def main():
    parser = argparse.ArgumentParser(description="Trợ lý RAG Agent tra cứu thông tin sản phẩm Đỉnh Vàng Computer.")
    parser.add_argument("prompt", nargs="+", help="Câu hỏi hoặc từ khóa tìm kiếm của bạn")
    parser.add_argument("--category", default=None, help="Lọc theo danh mục sản phẩm (ví dụ: laptop, man hinh)")
    parser.add_argument("--top-k", type=int, default=5, help="Giới hạn số lượng kết quả trả về (mặc định: 5)")
    parser.add_argument("--rebuild-index", action="store_true", help="Buộc xây dựng lại FAISS index thay vì dùng cache")
    parser.add_argument("--use-graph", action="store_true", help="Bật truy vấn Knowledge Graph (Graphify)")
    args = parser.parse_args()

    query_str = " ".join(args.prompt)
    agent = DinhVangRAGAgent(rebuild_index=args.rebuild_index)

    print(f"\n🤖 [AI Agent] Đang xử lý yêu cầu: '{query_str}' (Category: {args.category or 'Tất cả'}, Top-K: {args.top_k})\n" + "="*60)
    results = agent.query(query_str, category_filter=args.category, top_k=args.top_k)

    print(f"📊 Tổng số sản phẩm khớp thực tế (total_matched): {results.total_matched}")

    if results:
        print(f"💡 Tìm thấy {len(results)} kết quả phù hợp nhất:")
        for idx, (item, score) in enumerate(results, 1):
            price_str = f" | Giá: {item['price_int']:,}đ" if item['price_int'] else ""
            print(f"\n{idx}. 📁 Danh mục: [{item['category']}] | File: {item['source_file']}{price_str} (Độ khớp: {score:.1f}%)")
            print(f"   ------------------------------------------------------------")
            print(f"   {item['content']}")
    else:
        print("Xin lỗi, tôi không tìm thấy thông tin phù hợp với yêu cầu của bạn.")

    if args.use_graph:
        graph_results = agent.query_graph(query_str, top_k=2)
        if graph_results:
            print(f"\n🌐 [Knowledge Graph] Kết quả liên quan từ graphify:")
            for idx, (node, score) in enumerate(graph_results, 1):
                print(f"   {idx}. {node.get('label')} (Score: {score})")

if __name__ == "__main__":
    main()
