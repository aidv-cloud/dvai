import streamlit as st
from pathlib import Path
import sys
import os
import json
import sqlite3
import re
import time
import requests
from dotenv import load_dotenv

# Load .env nếu có
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

# Thêm thư mục scripts vào sys.path để import rag_agent
sys.path.append(str(Path(__file__).resolve().parent))
from rag_agent import DinhVangRAGAgent, BASE_URL

st.set_page_config(
    page_title="Đỉnh Vàng Computer - Trợ lý AI Tra cứu Sản phẩm & Dịch vụ",
    layout="wide",
    initial_sidebar_state="collapsed"
)

@st.cache_resource
def load_rag_agent():
    return DinhVangRAGAgent()

st.title("Đỉnh Vàng Computer - Trợ lý AI Tra cứu Sản phẩm & Dịch vụ")
st.markdown("Hệ thống hỗ trợ tìm kiếm linh kiện, máy tính, laptop, thiết bị văn phòng và chính sách tại Đỉnh Vàng Computer.")

with st.spinner("Đang tải cơ sở tri thức sản phẩm..."):
    agent = load_rag_agent()

# Sidebar cấu hình gọn gàng
st.sidebar.header("⚙️ Tùy chọn Tra cứu")

# Chỉ lấy danh mục từ các file sản phẩm (Danh_sach_...)
raw_categories = sorted(list(set(
    item["category"] for item in agent.knowledge_base 
    if item.get("source_file", "").startswith("Danh_sach_")
)))
category_options = ["Tất cả"] + raw_categories
selected_category = st.sidebar.selectbox("📂 Lọc theo danh mục", category_options)

max_price_input = st.sidebar.number_input("💰 Mức giá tối đa (VNĐ, 0 = Không giới hạn)", min_value=0, max_value=200000000, value=0, step=1000000)

st.sidebar.markdown("---")
if st.sidebar.button("🗑️ Xóa hội thoại"):
    st.session_state.messages = [
        {"role": "assistant", "content": "Xin chào! Tôi là trợ lý AI của Đỉnh Vàng Computer. Bạn cần tìm sản phẩm, linh kiện hay tư vấn cấu hình nào hôm nay?"}
    ]
    st.rerun()

# Mặc định LLM Agent nếu có API key hợp lệ
has_api_key = bool(os.getenv("LLM_API_KEY") and os.getenv("LLM_API_KEY") != "EMPTY")
default_mode_idx = 0 if has_api_key else 1

# Gom các cài đặt nâng cao vào expander duy nhất (ẩn hoàn toàn cấu hình API khỏi UI)
with st.sidebar.expander("🛠️ Cài đặt nâng cao"):
    response_mode = st.radio(
        "🤖 Chế độ trả lời",
        ["LLM Agent (Tool Calling)", "RAG + Structured Summary"],
        index=default_mode_idx
    )

# Tải cấu hình LLM bảo mật từ biến môi trường (.env)
llm_base_url = os.getenv("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
llm_api_key = os.getenv("LLM_API_KEY", "")
llm_model = os.getenv("LLM_MODEL", "gemini-2.5-flash-lite")

# --- ĐỊNH NGHĨA 4 TOOLS (OpenAI Schema) ---
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "search_products",
            "description": "Tìm kiếm sản phẩm, linh kiện, máy tính, thiết bị văn phòng theo từ khóa, danh mục và mức giá.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Từ khóa tìm kiếm (VD: 'laptop gaming', 'rtx 4060', 'màn hình 27 inch', 'mực in')."},
                    "category": {"type": "string", "description": "Lọc theo danh mục (tùy chọn)."},
                    "max_price": {"type": "integer", "description": "Mức giá tối đa bằng VNĐ (tùy chọn)."},
                    "top_k": {"type": "integer", "description": "Số lượng kết quả tối đa (mặc định 6)."}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "filter_by_price",
            "description": "Lọc sản phẩm trực tiếp từ cơ sở dữ liệu theo khoảng giá, danh mục hoặc sản phẩm giá liên hệ.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "Danh mục sản phẩm (tùy chọn)."},
                    "min_price": {"type": "integer", "description": "Giá tối thiểu VNĐ (tùy chọn)."},
                    "max_price": {"type": "integer", "description": "Giá tối đa VNĐ (tùy chọn)."},
                    "contact_only": {"type": "boolean", "description": "Chỉ lấy sản phẩm giá liên hệ (true/false)."},
                    "limit": {"type": "integer", "description": "Số lượng tối đa (mặc định 8)."}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_policy",
            "description": "Tra cứu chính sách bảo hành, đổi trả, giao hàng, hướng dẫn mua hàng tại Đỉnh Vàng Computer.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string", "description": "Chủ đề cần tra cứu (VD: 'bảo hành', 'đổi trả', 'giao hàng')."}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_company_info",
            "description": "Lấy thông tin tổng quan về Đỉnh Vàng Computer, địa chỉ showroom, hotline và các kênh hỗ trợ.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    }
]

def tool_search_products(query, category=None, max_price=None, top_k=6):
    results = agent.query(query, category_filter=category, max_price=max_price, top_k=top_k)
    items = []
    for item, score in results:
        items.append({
            "name": item.get("name"),
            "category": item.get("category"),
            "price_int": item.get("price_int"),
            "orig_price_int": item.get("orig_price_int"),
            "is_contact_price": item.get("is_contact_price", 0),
            "source_file": item.get("source_file"),
            "url": item.get("url"),
            "content": item.get("content")
        })
    return json.dumps({"total_matched": getattr(results, "total_matched", len(items)), "items": items}, ensure_ascii=False)

def tool_filter_by_price(category=None, min_price=None, max_price=None, contact_only=False, limit=8):
    db_path = BASE_DIR / "output" / "products.db"
    if db_path.exists():
        try:
            conn = sqlite3.connect(f"file:{db_path.resolve()}?mode=ro", uri=True)
            cursor = conn.cursor()
            query_sql = "SELECT name, price_raw, price_int, is_contact_price, url, category, source_file, raw_content FROM products WHERE 1=1"
            params = []
            if category and category != "Tất cả":
                query_sql += " AND category = ?"
                params.append(category)
            if min_price is not None:
                query_sql += " AND price_int >= ?"
                params.append(min_price)
            if max_price is not None:
                query_sql += " AND price_int <= ?"
                params.append(max_price)
            if contact_only:
                query_sql += " AND is_contact_price = 1"
            query_sql += " LIMIT ?"
            params.append(limit)
            
            cursor.execute(query_sql, params)
            rows = cursor.fetchall()
            conn.close()
            
            items = []
            for r in rows:
                items.append({
                    "name": r[0],
                    "price_raw": r[1],
                    "price_int": r[2],
                    "is_contact_price": r[3],
                    "url": r[4],
                    "category": r[5],
                    "source_file": r[6],
                    "content": r[7][:300] if r[7] else ""
                })
            return json.dumps({"total_matched": len(items), "items": items}, ensure_ascii=False)
        except Exception:
            pass
    # Fallback to agent query
    return tool_search_products(category or "sản phẩm", category=category, max_price=max_price, top_k=limit)

def tool_get_policy(topic=""):
    policy_path = BASE_DIR / "data" / "03_Chinh_sach_va_huong_dan.md"
    if policy_path.exists():
        try:
            text = policy_path.read_text(encoding="utf-8")
            # Chuyển đổi đường dẫn tương đối sang tuyệt đối
            text = text.replace('href="/', f'href="{BASE_URL}')
            text = text.replace('(./', f'({BASE_URL}')
            return json.dumps({"policy_content": text[:4000]}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)
    return json.dumps({"error": "Policy file not found"}, ensure_ascii=False)

def tool_get_company_info():
    home_path = BASE_DIR / "data" / "01_Trang_chu.md"
    if home_path.exists():
        try:
            text = home_path.read_text(encoding="utf-8")
            text = text.replace('href="/', f'href="{BASE_URL}')
            return json.dumps({"company_info": text[:3500]}, ensure_ascii=False)
        except Exception as e:
            return json.dumps({"error": str(e)}, ensure_ascii=False)
    return json.dumps({"error": "Company info file not found"}, ensure_ascii=False)

def execute_tool(name, args):
    if name == "search_products":
        return tool_search_products(**args)
    elif name == "filter_by_price":
        return tool_filter_by_price(**args)
    elif name == "get_policy":
        return tool_get_policy(**args)
    elif name == "get_company_info":
        return tool_get_company_info()
    return json.dumps({"error": f"Unknown tool: {name}"})

def run_agentic_llm(prompt, history_messages, sidebar_category, sidebar_max_price, trace_container):
    system_prompt_path = BASE_DIR / "prompts" / "sales_system.md"
    if system_prompt_path.exists():
        try:
            system_prompt = system_prompt_path.read_text(encoding="utf-8").strip()
        except Exception:
            system_prompt = "Bạn là nhân viên tư vấn bán hàng chuyên nghiệp của Đỉnh Vàng Computer. Luôn xưng em, gọi khách là anh/chị."
    else:
        system_prompt = "Bạn là nhân viên tư vấn bán hàng chuyên nghiệp của Đỉnh Vàng Computer. Luôn xưng em, gọi khách là anh/chị."

    messages = [{"role": "system", "content": system_prompt}]
    
    # Gửi kèm tối đa 6 lượt hội thoại gần nhất (12 tin nhắn)
    recent_history = history_messages[-12:]
    for m in recent_history:
        if m["role"] in ["user", "assistant"]:
            messages.append({"role": m["role"], "content": m["content"]})
            
    # Thêm ghi chú bộ lọc sidebar nếu có
    effective_prompt = prompt
    filter_notes = []
    if sidebar_category and sidebar_category != "Tất cả":
        filter_notes.append(f"Danh mục đang chọn: {sidebar_category}")
    if sidebar_max_price and sidebar_max_price > 0:
        filter_notes.append(f"Mức giá tối đa: {sidebar_max_price:,} VNĐ")
    if filter_notes:
        effective_prompt = f"[Ghi chú bộ lọc giao diện: {', '.join(filter_notes)}]\n{prompt}"

    messages.append({"role": "user", "content": effective_prompt})

    headers = {
        "Authorization": f"Bearer {llm_api_key}",
        "Content-Type": "application/json"
    }

    url = llm_base_url.rstrip("/") + "/chat/completions"
    called_tools = []

    for step in range(4): # tối đa 4 bước gọi tool
        payload = {
            "model": llm_model,
            "messages": messages,
            "tools": TOOLS_SCHEMA,
            "tool_choice": "auto",
            "temperature": 0.3,
            "max_tokens": int(os.getenv("MAX_NEW_TOKENS", 1024))
        }
        try:
            resp = requests.post(url, json=payload, headers=headers, timeout=45)
            if resp.status_code != 200:
                return None, f"⚠️ [Lỗi LLM API {resp.status_code}]: Không thể kết nối hoặc API key không hợp lệ."
            
            data = resp.json()
            choice = data["choices"][0]
            message = choice["message"]
            
            # Nếu LLM muốn gọi tool
            if message.get("tool_calls"):
                messages.append(message)
                for tc in message["tool_calls"]:
                    func_name = tc["function"]["name"]
                    try:
                        func_args = json.loads(tc["function"]["arguments"])
                    except Exception:
                        func_args = {}
                    
                    called_tools.append(func_name)
                    with trace_container:
                        st.info(f"Đang gọi công cụ: `{func_name}` với tham số `{func_args}`")
                        
                    tool_output = execute_tool(func_name, func_args)
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "name": func_name,
                        "content": tool_output
                    })
                continue # Tiếp tục vòng lặp LLM với kết quả từ tool
            else:
                return message.get("content", ""), None
        except Exception as e:
            return None, f"⚠️ [Lỗi kết nối LLM Agent]: {e}"

    return None, "⚠️ Đạt giới hạn bước gọi công cụ (max steps = 4)."

# Giao diện chat
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Xin chào! Tôi là trợ lý AI của Đỉnh Vàng Computer. Bạn cần tìm sản phẩm, linh kiện hay tư vấn cấu hình nào hôm nay?"}
    ]

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "inference_time" in message and message["inference_time"] is not None:
            st.caption(f"⏱️ Thời gian suy luận: {message['inference_time']:.2f} giây")

def format_price(item):
    p_int = item.get("price_int")
    orig_int = item.get("orig_price_int")
    is_contact = item.get("is_contact_price", 0)
    
    if is_contact == 1 or p_int is None:
        return "**Giá: Liên Hệ** (Hotline tư vấn/báo giá: `0937.875.885`)"
    
    p_str = f"{p_int:,} đ".replace(",", ".")
    if orig_int and orig_int > p_int:
        orig_str = f"{orig_int:,} đ".replace(",", ".")
        return f"**Giá bán:** {p_str} (**Giá gốc:** {orig_str})"
    return f"**Giá bán:** {p_str}"

def generate_structured_response(results):
    total = getattr(results, "total_matched", len(results))
    if not results:
        return "Xin lỗi, tôi không tìm thấy sản phẩm hoặc thông tin phù hợp với yêu cầu của bạn. Bạn vui lòng thử lại với từ khóa khác hoặc liên hệ Hotline `0937.875.885` nhé!"
    
    display_count = min(len(results), total)
    lines = [f"💡 Tìm thấy tổng số **{total}** sản phẩm khớp điều kiện (hiển thị **{display_count}** mẫu hàng đầu):\n"]
    for idx, (item, score) in enumerate(results[:display_count], 1):
        src = item.get("source_file", "")
        if src.startswith("Danh_sach_"):
            price_line = format_price(item)
            content = item["content"]
            lines.append(
                f"**{idx}. [{item['category']}]**\n"
                f"- {content}\n"
                f"- {price_line}\n"
            )
        else:
            content = item["content"]
            lines.append(f"**{idx}. Thông tin hỗ trợ / Chính sách:**\n{content}\n")
    return "\n".join(lines)

if prompt := st.chat_input("Nhập câu hỏi của bạn:"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        start_time = time.time()
        query_lower = prompt.lower().strip()
        
        # Sửa is_simple_greeting dùng regex ranh giới từ (không dùng substring "hi", không chứa "đỉnh vàng"/"công ty")
        clean_q = re.sub(r'[^\w\s]', '', query_lower)
        greeting_pattern = r'\b(hi|hello|chào|xin chào|alo|bạn là ai|hey|hí)\b'
        is_simple_greeting = bool(re.search(greeting_pattern, clean_q)) and len(clean_q.split()) <= 5 and not any(k in query_lower for k in ["đỉnh vàng", "công ty", "ở đâu", "địa chỉ", "showroom"])
        
        is_product_intro = any(k in query_lower for k in ["sản phẩm", "danh mục", "mặt hàng", "linh kiện"]) and any(k in query_lower for k in ["giới thiệu", "có gì", "gồm", "danh sách", "các loại", "những gì", "nào"])

        response = ""
        if is_simple_greeting:
            response = (
                "Dạ em chào Anh/Chị! Em là trợ lý AI tư vấn bán hàng của **Đỉnh Vàng Computer**.\n\n"
                "Bên em chuyên cung cấp và tư vấn:\n"
                "- 💻 Laptop VP - Gaming, PC AI Agent, Máy tính để bàn & Server.\n"
                "- 🖥️ Màn hình máy tính, Linh kiện (CPU, Mainboard, RAM, SSD/HDD, VGA, Nguồn, Case).\n"
                "- 🖨️ Máy in, Mực in, Thiết bị văn phòng & Thiết bị mạng.\n\n"
                "Anh/Chị cần tư vấn sản phẩm, báo giá cấu hình hay hỗ trợ chính sách bảo hành cứ nhắn em nhé! "
                "Hoặc liên hệ nhanh Hotline/Zalo: **0937.875.885** ạ."
            )
        elif is_product_intro:
            response = (
                "Dạ tại **Đỉnh Vàng Computer**, hệ thống sản phẩm và linh kiện được phân chia theo các danh mục chính sau:\n\n"
                "1. 💻 **Laptop Văn Phòng & Gaming**: Laptop các thương hiệu lớn (MSI, Asus, Dell, HP,...).\n"
                "2. 🖥️ **Máy Tính Để Bàn & PC AI Agent**: PC đồng bộ, PC workstation, máy chủ server.\n"
                "3. 🖥️ **Màn Hình Máy Tính**: Đa dạng kích thước từ văn phòng đến gaming cao cấp.\n"
                "4. 🧩 **Linh Kiện Máy Tính**: CPU, Mainboard, RAM, SSD/HDD, VGA, Nguồn PSU, Case.\n"
                "5. 🖨️ **Thiết Bị Văn Phòng & Máy In**: Máy in laser/phun, mực in chính hãng.\n"
                "6. 🌐 **Thiết Bị Mạng & Camera**: Router, Switch, phát wifi, camera quan sát & báo động.\n"
                "7. 🎁 **Đồ Chơi Công Nghệ & Quà Tặng Tết**.\n\n"
                "Anh/Chị muốn tìm hiểu chi tiết hoặc xem báo giá của danh mục nào, cứ nhắn cụ thể để em hỗ trợ ngay nhé! Hoặc gọi Hotline: **0937.875.885** ạ."
            )
        else:
            cat_filter = None if selected_category == "Tất cả" else selected_category
            max_price_val = max_price_input if max_price_input > 0 else None
            
            if response_mode.startswith("LLM Agent"):
                if not llm_api_key or llm_api_key == "EMPTY":
                    response = "⚠️ Chưa cấu hình `LLM_API_KEY` hợp lệ trong cài đặt nâng cao hoặc `.env`. Hệ thống chuyển sang RAG Structured Summary:\n\n"
                    # Fallback to RAG
                    explicit_top_k = None
                    num_match = re.search(r'(?:gợi ý|top|lấy|cho xem|tìm|xem)\s*(\d+)', query_lower)
                    if not num_match:
                        num_match = re.search(r'(\d+)\s*(sản phẩm|mẫu|cái|chiếc)', query_lower)
                    if num_match:
                        for group in num_match.groups():
                            if group and group.isdigit():
                                val = int(group)
                                if 1 <= val <= 20:
                                    explicit_top_k = val
                                    break
                    query_top_k = explicit_top_k if explicit_top_k is not None else (5 if any(kw in query_lower for kw in ["laptop", "màn hình", "pc", "linh kiện", "cpu", "vga", "ram", "ssd", "hdd", "nguồn", "case", "máy in", "camera", "router", "switch", "danh sách"]) else 1)
                    results = agent.query(prompt, category_filter=cat_filter, top_k=query_top_k, max_price=max_price_val)
                    response += generate_structured_response(results)
                else:
                    with st.status("Đang tra cứu dữ liệu & thực thi tác vụ AI...", expanded=False) as trace_container:
                        llm_content, err_msg = run_agentic_llm(prompt, st.session_state.messages, cat_filter, max_price_val, trace_container)
                    
                    if err_msg:
                        response = err_msg + "\n\n*Hệ thống fallback sang RAG Structured Summary:*\n\n"
                        results = agent.query(prompt, category_filter=cat_filter, top_k=5, max_price=max_price_val)
                        response += generate_structured_response(results)
                    else:
                        response = llm_content
            else:
                # Chế độ RAG + Structured Summary thuần túy
                explicit_top_k = None
                num_match = re.search(r'(?:gợi ý|top|lấy|cho xem|tìm|xem)\s*(\d+)', query_lower)
                if not num_match:
                    num_match = re.search(r'(\d+)\s*(sản phẩm|mẫu|cái|chiếc)', query_lower)
                if num_match:
                    for group in num_match.groups():
                        if group and group.isdigit():
                            val = int(group)
                            if 1 <= val <= 20:
                                explicit_top_k = val
                                break
                query_top_k = explicit_top_k if explicit_top_k is not None else (5 if any(kw in query_lower for kw in ["laptop", "màn hình", "pc", "linh kiện", "cpu", "vga", "ram", "ssd", "hdd", "nguồn", "case", "máy in", "camera", "router", "switch", "danh sách"]) else 1)
                
                results = agent.query(prompt, category_filter=cat_filter, top_k=query_top_k, max_price=max_price_val)
                if not results:
                    response = (
                        "Xin lỗi, câu hỏi hoặc sản phẩm bạn tìm hiện không có trong cơ sở dữ liệu hoặc nằm ngoài phạm vi hỗ trợ tại Đỉnh Vàng Computer. "
                        "Bạn vui lòng kiểm tra lại từ khóa hoặc liên hệ trực tiếp Hotline/Zalo: **0937.875.885** để được nhân viên tư vấn chi tiết nhé!"
                    )
                else:
                    response = generate_structured_response(results)

        elapsed = time.time() - start_time
        st.markdown(response)
        st.caption(f"⏱️ Thời gian suy luận: {elapsed:.2f} giây")
        st.session_state.messages.append({"role": "assistant", "content": response, "inference_time": elapsed})
