import streamlit as st
from pathlib import Path
import sys
import os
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
    page_icon="💻",
    layout="wide",
    initial_sidebar_state="collapsed"
)

@st.cache_resource
def load_rag_agent():
    return DinhVangRAGAgent()

st.title("💻 Đỉnh Vàng Computer - Trợ lý AI Tra cứu Sản phẩm & Dịch vụ")
st.markdown("Hệ thống RAG thông minh hỗ trợ tìm kiếm linh kiện, máy tính, laptop, thiết bị văn phòng và chính sách tại Đỉnh Vàng Computer.")

with st.spinner("Đang tải cơ sở tri thức sản phẩm..."):
    agent = load_rag_agent()

# Sidebar cấu hình gọn gàng
st.sidebar.header("⚙️ Tùy chọn Tra cứu")

# Danh mục sạch sẽ, dễ nhìn bên ngoài sidebar
raw_categories = sorted(list(set(item["category"] for item in agent.knowledge_base)))
category_options = ["Tất cả"] + raw_categories
selected_category = st.sidebar.selectbox("📂 Lọc theo danh mục", category_options)

max_price_input = st.sidebar.number_input("💰 Mức giá tối đa (VNĐ, 0 = Không giới hạn)", min_value=0, max_value=200000000, value=0, step=1000000)

st.sidebar.markdown("---")
if st.sidebar.button("🗑️ Xóa hội thoại"):
    st.session_state.messages = [
        {"role": "assistant", "content": "Xin chào! Tôi là trợ lý AI của Đỉnh Vàng Computer. Bạn cần tìm sản phẩm, linh kiện hay tư vấn cấu hình nào hôm nay?"}
    ]
    st.rerun()

# Gom các cài đặt nâng cao / dev vào expander duy nhất
with st.sidebar.expander("🛠️ Cài đặt nâng cao"):
    top_k = st.slider("📊 Số mẫu hiển thị tối đa", min_value=1, max_value=10, value=6, help="Theo SKILL.md: hiển thị 5-8 mẫu đại diện")
    response_mode = st.radio(
        "🤖 Chế độ trả lời",
        ["RAG + Structured Summary (Không cần GPU, Nhanh)", "LLM (Ollama / OpenAI / Local Qwen)"]
    )
    st.markdown("---")
    st.markdown("**Cấu hình API LLM**")
    llm_base_url = st.text_input("LLM Base URL", value=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"))
    llm_api_key = st.text_input("LLM API Key", value=os.getenv("LLM_API_KEY", "EMPTY"), type="password")
    llm_model = st.text_input("LLM Model Name", value=os.getenv("LLM_MODEL", "qwen2.5:3b"))

# Giao diện chat
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Xin chào! Tôi là trợ lý AI của Đỉnh Vàng Computer. Bạn cần tìm sản phẩm, linh kiện hay tư vấn cấu hình nào hôm nay?"}
    ]

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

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
        price_line = format_price(item)
        content = item["content"]
        score_str = f" *(Độ khớp: {score:.1f}%)*" if score is not None else ""
        lines.append(
            f"**{idx}. [{item['category']}]**{score_str}\n"
            f"- {content}\n"
            f"- {price_line}\n"
        )
    return "\n".join(lines)

def call_openai_compatible_llm(prompt, context_str):
    system_prompt_path = BASE_DIR / "prompts" / "sales_system.md"
    if system_prompt_path.exists():
        try:
            with open(system_prompt_path, "r", encoding="utf-8") as f:
                system_prompt = f.read().strip()
        except Exception:
            system_prompt = (
                "Bạn là nhân viên tư vấn bán hàng chuyên nghiệp của Đỉnh Vàng Computer. "
                "Luôn xưng em, gọi khách là anh/chị. "
                "Chỉ sử dụng thông tin từ [NGỮ CẢNH] được cung cấp để trả lời."
            )
    else:
        system_prompt = (
            "Bạn là nhân viên tư vấn bán hàng chuyên nghiệp của Đỉnh Vàng Computer. "
            "Luôn xưng em, gọi khách là anh/chị. "
            "Chỉ sử dụng thông tin từ [NGỮ CẢNH] được cung cấp để trả lời."
        )
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"[NGỮ CẢNH]:\n{context_str}\n\n[CÂU HỎI]:\n{prompt}"}
    ]
    
    headers = {
        "Authorization": f"Bearer {llm_api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": llm_model,
        "messages": messages,
        "temperature": 0.3,
        "max_tokens": 1024
    }
    
    try:
        url = llm_base_url.rstrip("/") + "/chat/completions"
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            return data["choices"][0]["message"]["content"]
        else:
            return f"⚠️ [Lỗi LLM API {response.status_code}]: {response.text}\n\n*Hệ thống tự động chuyển sang chế độ RAG Structured Summary bên dưới:*\n\n"
    except Exception as e:
        return f"⚠️ [Không kết nối được LLM API tại `{llm_base_url}`]: {e}\n*(Lưu ý: Nếu bạn chọn chế độ LLM, hãy đảm bảo Ollama hoặc server LLM cục bộ đang chạy. Hệ thống đã tự động fallback sang RAG Structured Summary bên dưới:)*\n\n"

if prompt := st.chat_input("Nhập câu hỏi của bạn (VD: Laptop dưới 15 triệu, Màn hình 27 inch, Xin chào...):"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Đang tra cứu cơ sở tri thức Đỉnh Vàng Computer..."):
            query_lower = prompt.lower().strip()
            greeting_keywords = ["hi", "hello", "chào", "xin chào", "công ty", "đỉnh vàng", "bạn là ai", "shop"]
            words = query_lower.split()
           
            is_simple_greeting = any(kw in query_lower for kw in greeting_keywords) and len(query_lower.split()) <= 5
            
            is_product_intro = any(k in query_lower for k in ["sản phẩm", "danh mục", "mặt hàng", "linh kiện"]) and any(k in query_lower for k in ["giới thiệu", "có gì", "gồm", "danh sách", "các loại", "những gì", "nào"])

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
                results = agent.query(prompt, category_filter=cat_filter, top_k=top_k, max_price=max_price_val)
                
                # Chốt chặn OOS theo kết quả trả về từ RAG agent
                if not results:
                    response = (
                        "Xin lỗi, câu hỏi hoặc sản phẩm bạn tìm hiện không có trong cơ sở dữ liệu hoặc nằm ngoài phạm vi hỗ trợ tại Đỉnh Vàng Computer. "
                        "Bạn vui lòng kiểm tra lại từ khóa hoặc liên hệ trực tiếp Hotline/Zalo: **0937.875.885** để được nhân viên tư vấn chi tiết nhé!"
                    )
                else:
                    if response_mode.startswith("LLM"):
                        context_str = ""
                        for idx, (item, score) in enumerate(results, 1):
                            context_str += f"\n--- Sản phẩm {idx} ---\n{item['content']}\n"
                        
                        llm_resp = call_openai_compatible_llm(prompt, context_str)
                        if "⚠️" in llm_resp:
                            response = llm_resp + generate_structured_response(results)
                        else:
                            response = llm_resp
                    else:
                        response = generate_structured_response(results)
                
            st.markdown(response)
            st.session_state.messages.append({"role": "assistant", "content": response})
