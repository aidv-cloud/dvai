## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- When graphify-out/graph.json exists, use the graph before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. For a precise structural lookup, run a terse `file:line` command — `graphify def NAME`, `graphify callers NAME` / `graphify callees NAME` (add `--depth 3` for callers of callers), `graphify chain FROM TO`, `graphify importers FILE`, `graphify tests NAME`, or `graphify outline FILE`; `callers` already cross-checks with rg, so do not grep again to confirm. Use `graphify query "<question>"` for a broad question about how a feature spans files. Read raw files only for the lines these commands point to. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. When the answer is under a Markdown heading, `graphify section "<heading>"` prints that section's text, so the .md need not be opened. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- A committed graphify-out/graph.json is rewritten whole on every build, so a large diff to it in a pull request is expected. Do not flag it as churn or suggest skipping the graph rebuild or its hooks.

## Subagent Orchestration & Delegation

- **Main Session (Tech Lead & Advisor):** Trực tiếp điều phối subagent, tổng hợp đánh giá cuối, sửa code (`scripts/*.py`), cấu hình/Git và chạy tra cứu sản phẩm nhanh qua `rag_agent.py` / `search_product.py`. Không tự đọc toàn bộ `data/*.md`.
- **Delegate to `ops-pipeline`:** Mọi tác vụ cào dữ liệu (`auto_scraper.py`), xuất CSV (`generate_csv.py`), cập nhật graph (`build_graph_finalize.py` / `graphify update .`) và giả lập xuất bản (`publish_all.py`, `web_publisher.py` theo `UPLOAD_GUIDE.md`). Mặc định luôn chạy `dry-run` hoặc chờ người dùng xác nhận trước khi ghi/đăng thật.
- **Delegate to `qa-auditor`:** Mọi tác vụ kiểm tra chất lượng dữ liệu (`qa_check.py`, `check_links.py`) và rà soát lỗi trên đủ 3 file: `output/san_pham_moi.csv`, `logs/qa_report.md` và `link_loi.txt`. Không được kết luận "0 link lỗi" nếu chưa kiểm tra trực tiếp nội dung `link_loi.txt`.
- **Review Gate (Không tự chấm bài):** Sau khi `ops-pipeline` chạy xong pipeline tạo/sửa dữ liệu, luôn gọi `qa-auditor` kiểm định độc lập rồi mới báo người dùng duyệt sửa code hoặc xuất bản thật.
- **Output Convention:** Khi xuất báo cáo tổng kết, kết quả kiểm tra QA hoặc các bảng thống kê, luôn trình bày dưới dạng bảng Markdown (Markdown Table).
