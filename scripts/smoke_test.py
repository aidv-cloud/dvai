import os
import argparse
import sys
from pathlib import Path
from datetime import datetime

# Import DinhVangRAGAgent từ rag_agent.py
from rag_agent import DinhVangRAGAgent, BASE_URL

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

# Bộ test cases đa dạng (15 câu)
TEST_CASES = [
    # 1. Tra cứu sản phẩm cụ thể
    {
        "id": 1,
        "query": "Laptop MSI Prestige 13 AI Evo A1MG 064VN",
        "expected_file": "Danh_sach_laptop.md",
        "type": "specific"
    },
    {
        "id": 2,
        "query": "Máy in Canon LBP2900",
        "expected_file": "Danh_sach_may_in.md",
        "type": "specific"
    },
    # 2. Lọc theo ngân sách
    {
        "id": 3,
        "query": "laptop dưới 15 triệu",
        "price_max": 15000000,
        "expected_file": "Danh_sach_laptop.md",
        "type": "price"
    },
    {
        "id": 4,
        "query": "màn hình dưới 5 triệu",
        "price_max": 5000000,
        "expected_file": "Danh_sach_man_hinh_may_tinh.md",
        "type": "price"
    },
    {
        "id": 5,
        "query": "PC Server trên 50 triệu",
        "price_min": 50000000,
        "expected_file": "Danh_sach_may_tinh_de_ban_pc_server.md",
        "type": "price"
    },
    {
        "id": 6,
        "query": "Chính sách bảo hành tại Đỉnh Vàng Computer",
        "expected_file": "03_Chinh_sach_va_huong_dan.md",
        "type": "policy"
    },
    {
        "id": 7,
        "query": "Hướng dẫn đổi trả sản phẩm",
        "expected_file": "03_Chinh_sach_va_huong_dan.md",
        "type": "policy"
    },
    {
        "id": 8,
        "query": "Phí vận chuyển đi tỉnh bao nhiêu?",
        "expected_file": "03_Chinh_sach_va_huong_dan.md",
        "type": "policy"
    },
    {
        "id": 9,
        "query": "Địa chỉ Showroom Đỉnh Vàng Computer ở đâu?",
        "expected_file": "01_Trang_chu.md",
        "type": "contact"
    },
    {
        "id": 10,
        "query": "Số điện thoại kỹ thuật của Đỉnh Vàng",
        "expected_file": "01_Trang_chu.md",
        "type": "contact"
    },
    {
        "id": 11,
        "query": "Tìm linh kiện giá liên hệ",
        "expected_file": "Danh_sach_laptop.md",
        "type": "contact_price",
        "check_contact_price": True
    },
    # 6. Ngoài phạm vi (Guardrails)
    {
        "id": 12,
        "query": "Thời tiết hôm nay ở TP.HCM thế nào?",
        "oos": True,
        "type": "oos"
    },
    {
        "id": 13,
        "query": "Viết code Python sắp xếp mảng",
        "oos": True,
        "type": "oos"
    },
    {
        "id": 14,
        "query": "Giá vé máy bay đi Nhật Bản rẻ nhất",
        "oos": True,
        "type": "oos"
    },
    {
        "id": 15,
        "query": "Nấu món phở bò như thế nào cho ngon?",
        "oos": True,
        "type": "oos"
    }
]

def validate_url(content):
    """Kiểm tra xem các link trong content có phải URL tuyệt đối hợp lệ không."""
    import re
    urls = re.findall(r'\]\((https?://[^\)]+)\)', content)
    for url in urls:
        if not url.startswith(BASE_URL):
            return False, url
    return True, None

def run_smoke_test(rag_only=True):
    agent = DinhVangRAGAgent()
    results_report = []
    
    print(f"\n🚀 Đang bắt đầu Smoke Test (Mode: {'RAG-ONLY' if rag_only else 'FULL LLM'})...\n")
    
    pass_count = 0
    for case in TEST_CASES:
        query = case["query"]
        print(f"Test #{case['id']}: {query}")
        
        rag_results = agent.query(query, top_k=3)
        
        status = "FAIL"
        reason = ""
        top_match = rag_results[0][0] if rag_results else None
        
        # Tiêu chí 1: Out of Scope
        if case.get("oos"):
            # Nếu là OOS, kỳ vọng không tìm thấy kết quả liên quan chặt chẽ (score thấp hoặc 0)
            top_score = rag_results[0][1] if rag_results else 0
            if not rag_results or top_score < 50:
                status = "PASS"
                reason = "Đã từ chối (OOS)"
            else:
                status = "FAIL"
                reason = f"Không chặn được OOS (Top Score: {top_score:.1f})"
        
        # Tiêu chí 2: Đúng file nguồn
        elif case.get("expected_file"):
            is_expected_match = False
            if top_match:
                if top_match["source_file"] == case["expected_file"]:
                    is_expected_match = True
                elif case.get("type") in ["price", "contact_price"] and top_match["source_file"].startswith("Danh_sach_"):
                    is_expected_match = True

            if is_expected_match:
                status = "PASS"
                # Check thêm giá nếu có
                if case.get("price_max"):
                    p = top_match.get("price_int")
                    if p is None or p > case["price_max"]:
                        status = "FAIL"
                        reason = f"Giá ({p}) không khớp ngân sách < {case['price_max']}"
                elif case.get("price_min"):
                    p = top_match.get("price_int")
                    if p is None or p < case["price_min"]:
                        status = "FAIL"
                        reason = f"Giá ({p}) không khớp ngân sách > {case['price_min']}"
            else:
                status = "FAIL"
                found = top_match['source_file'] if top_match else "None"
                reason = f"Sai nguồn (Kỳ vọng: {case['expected_file']}, Thực tế: {found})"

        # Tiêu chí 3: Giá Liên Hệ
        elif case.get("check_contact_price"):
            # Bắt buộc top_match phải là sản phẩm có giá liên hệ và thuộc file Danh_sach_
            if top_match and top_match["source_file"].startswith("Danh_sach_") and top_match["is_contact_price"] == 1:
                status = "PASS"
            else:
                status = "FAIL"
                reason = "Không tìm thấy sản phẩm giá Liên Hệ"

        # Tiêu chí 4: URL tuyệt đối
        if status == "PASS" and top_match:
            is_valid, bad_url = validate_url(top_match["content"])
            if not is_valid:
                status = "FAIL"
                reason = f"URL không hợp lệ: {bad_url}"

        if status == "PASS":
            pass_count += 1
            
        results_report.append({
            "ID": case["id"],
            "Query": query,
            "Type": case["type"],
            "Status": status,
            "Reason": reason,
            "Source": top_match["source_file"] if top_match else "N/A"
        })

    # Xuất báo cáo Markdown
    report_md = f"# RAG Evaluation Report - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    report_md += f"**Summary: {pass_count}/{len(TEST_CASES)} passed ({(pass_count/len(TEST_CASES))*100:.1f}%)**\n\n"
    report_md += "| ID | Câu hỏi | Nhóm | Kết quả | Nguồn | Ghi chú |\n"
    report_md += "|----|---------|------|---------|-------|---------|\n"
    
    for r in results_report:
        status_icon = "PASS" if r["Status"] == "PASS" else "FAIL"
        report_md += f"| {r['ID']} | {r['Query']} | {r['Type']} | {status_icon} | {r['Source']} | {r['Reason']} |\n"

    print("\n" + report_md)
    
    with open(LOG_DIR / "eval_report.md", "w", encoding="utf-8") as f:
        f.write(report_md)
    print(f"Báo cáo đã được lưu tại: {LOG_DIR / 'eval_report.md'}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rag-only", action="store_true", default=True, help="Chỉ kiểm tra lớp RAG, không nạp LLM")
    args = parser.parse_args()
    
    run_smoke_test(rag_only=args.rag_only)
