# Dinh Vang Computer - Knowledge & Automation System

Hệ thống quản lý dữ liệu sản phẩm, dịch vụ và tự động hóa cập nhật thông tin cho website [Đỉnh Vàng Computer](https://www.dinhvangcomputer.vn/).

## 📁 Cấu trúc thư mục dự án

- **`SKILL.md`**: Định nghĩa quy tắc định tuyến, rà soát dữ liệu, guardrails và danh mục file `.md` tham khảo cho Agent/AI.
- **`GEMINI.md`**: Cấu hình và hướng dẫn kiến thức nền tảng (bao gồm cấu trúc Knowledge Graph `graphify-out/`).
- **`data/`**: Chứa toàn bộ các tệp dữ liệu Markdown (`.md`) chuẩn hóa cho từng danh mục sản phẩm, dịch vụ, trang chủ và chính sách (bao gồm `Danh_sach_ai_agent_computer.md`, `Danh_sach_laptop.md`, `01_Trang_chu.md`, `03_Chinh_sach_va_huong_dan.md`, v.v.).
- **`scripts/`**: Các script Python phục vụ cào dữ liệu, kiểm định, tìm kiếm sản phẩm, kiểm tra liên kết và xuất/đồng bộ dữ liệu:
  - `auto_scraper.py`: Tự động cào danh mục và sản phẩm từ website Đỉnh Vàng Computer cập nhật vào thư mục `data/`.
  - `qa_check.py`: Kiểm định chất lượng dữ liệu `data/*.md` và `output/*.csv`, xuất báo cáo tại `logs/qa_report.md`.
  - `check_links.py`: Kiểm tra và xác thực các liên kết trong dữ liệu Markdown.
  - `search_product.py`: Tìm kiếm sản phẩm theo từ khóa / tiêu chí trong dữ liệu.
  - `rag_agent.py`: Trợ lý tra cứu và trả lời câu hỏi dựa trên dữ liệu RAG.
  - `generate_csv.py`: Đối chiếu JSON-LD (F12) và xuất kế hoạch đồng bộ CSV trong `output/`.
  - `web_publisher.py`: Đẩy sản phẩm (trạng thái `Draft`) lên CMS qua REST API hoặc chạy Dry-Run.
  - `publish_all.py`: Đọc file CSV đầu vào và gọi `web_publisher.py` (hỗ trợ `--limit`, `--dry-run`).
  - `build_graph_finalize.py`: Xây dựng và tổng hợp Knowledge Graph.
- **`logs/`**: Lưu nhật ký thay đổi và cập nhật (`changes_log.txt`).
- **`graphify-out/`**: Lưu trữ Knowledge Graph (god nodes, community structure, file relationships).

---

## ⚙️ Cài đặt thư viện

Để cài đặt tất cả các thư viện Python bên thứ ba cần thiết cho các script, chạy lệnh sau:

```bash
pip install -r requirements.txt
```

---

## 🚀 Hướng dẫn chạy các Script chính

1. **Cào và cập nhật dữ liệu tự động từ website:**
   ```bash
   python scripts/auto_scraper.py
   ```

2. **Tìm kiếm sản phẩm:**
   ```bash
   python scripts/search_product.py
   ```

3. **Kiểm tra liên kết trong dữ liệu:**
   ```bash
   python scripts/check_links.py
   ```

4. **Chạy kiểm định QA dữ liệu:**
   ```bash
   python scripts/qa_check.py
   ```

5. **Chạy thử nghiệm đồng bộ từ CSV (Dry-Run):**
   ```bash
   python scripts/publish_all.py --input output/san_pham_moi.csv --limit 1 --dry-run
   ```

6. **Chạy RAG Agent tra cứu dữ liệu:**
   ```bash
   python scripts/rag_agent.py
   ```
