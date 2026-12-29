import os
os.environ["TRANSFORMERS_VERBOSITY"] = "error"
import transformers
transformers.logging.set_verbosity_error()

import torch
from pathlib import Path
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel
import sys

# Thêm thư mục scripts vào path
sys.path.append(str(Path(__file__).resolve().parent))
from rag_agent import DinhVangRAGAgent

# --- Cấu hình ---
BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_NAME = "unsloth/Qwen2.5-3B-Instruct-bnb-4bit"
ADAPTER_DIR = BASE_DIR / "models" / "qwen25_3b_dinhvang_lora"
SYSTEM_PROMPT_PATH = BASE_DIR / "prompts" / "sales_system.md"
DEFAULT_SYSTEM_PROMPT = "Bạn là nhân viên tư vấn bán hàng chuyên nghiệp của Đỉnh Vàng Computer. Luôn xưng em, gọi khách là anh/chị."
MAX_NEW_TOKENS = int(os.getenv("MAX_NEW_TOKENS", 150))
USE_GRAPH_CONTEXT = os.getenv("USE_GRAPH_CONTEXT", "0") == "1"
HOTLINE_MSG = "Hiện em chưa tìm thấy thông tin sản phẩm này trong kho tri thức. Anh/Chị vui lòng liên hệ Hotline 0937.875.885 để được hỗ trợ nhanh nhất nhé!"

class DinhVangChat:
    def __init__(self):
        # 1. Load System Prompt
        if SYSTEM_PROMPT_PATH.exists():
            with open(SYSTEM_PROMPT_PATH, "r", encoding="utf-8") as f:
                self.sys_msg = f.read().strip()
        else:
            self.sys_msg = DEFAULT_SYSTEM_PROMPT

        # 2. Load Model & Tokenizer (ưu tiên tokenizer local từ ADAPTER_DIR)
        tokenizer_src = ADAPTER_DIR if ADAPTER_DIR.exists() else MODEL_NAME
        self.tokenizer = AutoTokenizer.from_pretrained(tokenizer_src, trust_remote_code=True)

        device_map = "auto" if torch.cuda.is_available() else "cpu"
        base_model = AutoModelForCausalLM.from_pretrained(
            MODEL_NAME,
            device_map=device_map,
            trust_remote_code=True
        )

        # 3. Load Adapter (LoRA)
        if ADAPTER_DIR.exists():
            self.model = PeftModel.from_pretrained(base_model, ADAPTER_DIR)
        else:
            self.model = base_model

        if hasattr(self.model, "generation_config"):
            self.model.generation_config.max_length = None

        # 4. Load RAG Agent
        self.rag = DinhVangRAGAgent()
        self.history = []  # Lưu tối đa 4 lượt hội thoại (8 messages)

    def generate_response(self, user_query):
        # 0. Kiểm tra câu chào hỏi hoặc giới thiệu sản phẩm chung
        query_lower = user_query.lower()
        greetings = ["chào", "hello", "hi", "xin chào", "alô", "alo", "hey"]
        intro_keywords = ["shop bán", "công ty bán", "bán gì", "sản phẩm gì", "mặt hàng", "danh mục", "có những gì", "giới thiệu", "cửa hàng bán", "bên mình bán"]
        
        is_greeting = any(g in query_lower for g in greetings) and len(query_lower.split()) <= 4
        is_intro = any(k in query_lower for k in intro_keywords)
        
        if is_greeting or is_intro:
            intro_response = (
                "Dạ, em chào anh/chị! Em là trợ lý ảo của **Đỉnh Vàng Computer**. "
                "Cửa hàng bên em chuyên cung cấp sỉ và lẻ các sản phẩm và thiết bị công nghệ chính hãng:\n\n"
                "1. **Laptop & Máy tính xách tay** (Gaming, Văn phòng, Đồ họa)\n"
                "2. **Máy tính để bàn (PC), PC Server & AI Agent Computer**\n"
                "3. **Linh kiện máy tính:** CPU (Bộ vi xử lý), Mainboard, RAM, Ổ cứng (SSD/HDD/NAS), Card màn hình (VGA), Nguồn (PSU), Vỏ máy tính (Case)\n"
                "4. **Màn hình máy tính** các loại\n"
                "5. **Thiết bị văn phòng & Máy in** (Máy in laser, máy in màu, mực in...)\n"
                "6. **Thiết bị mạng & Camera quan sát / Báo động**\n"
                "7. **Gaming Gear** (Bàn phím, chuột, tai nghe...) & Đồ chơi công nghệ\n"
                "8. **Dịch vụ kỹ thuật:** Sửa chữa máy tính, đổ mực máy in, thanh lý thiết bị cũ.\n\n"
                "Anh/Chị đang quan tâm đến dòng sản phẩm hay cần tư vấn cấu hình nào cụ thể cứ nói em hỗ trợ ngay nhé!"
            )
            self.history.append({"role": "user", "content": user_query})
            self.history.append({"role": "assistant", "content": intro_response})
            return intro_response

        # 1. Tra cứu ngữ cảnh
        rag_results = self.rag.query(user_query, top_k=5)
        
        # Guardrail: Nếu không có kết quả khớp hoặc score quá thấp
        if not rag_results or rag_results[0][1] < 25:
            return HOTLINE_MSG

        context_str = ""
        for i, (item, score) in enumerate(rag_results, 1):
            context_str += f"\n--- Sản phẩm {i} ---\n{item['content']}\n"

        # 2. Graph Context (nếu bật)
        if USE_GRAPH_CONTEXT:
            graph_nodes = self.rag.query_graph(user_query)
            if graph_nodes:
                graph_lines = [
                    f"- {node.get('label', 'N/A')} (Nguồn: {node.get('source_file', 'N/A')})"
                    for node, _ in graph_nodes
                ]
                context_str += "\n[Mối quan hệ liên quan]:\n" + "\n".join(graph_lines)

        # 3. Xây dựng prompt hội thoại
        # Giữ 4 lượt gần nhất (8 tin nhắn)
        messages = [{"role": "system", "content": self.sys_msg}]
        
        # Thêm lịch sử (history chứa các cặp role:content)
        for h in self.history[-8:]:
            messages.append(h)

        # Thêm câu hỏi hiện tại kèm ngữ cảnh RAG (định dạng đồng nhất với tập train: [NGỮ CẢNH] và [CÂU HỎI] không có dấu hai chấm)
        prompt_with_context = f"[NGỮ CẢNH]\n{context_str}\n\n[CÂU HỎI]\n{user_query}"
        messages.append({"role": "user", "content": prompt_with_context})

        # 4. Inference
        inputs = self.tokenizer.apply_chat_template(
            messages, 
            add_generation_prompt=True, 
            return_tensors="pt",
            return_dict=True
        )
        input_ids = inputs["input_ids"].to(self.model.device)
        attention_mask = inputs["attention_mask"].to(self.model.device)

        with torch.no_grad():
            output_ids = self.model.generate(
                input_ids,
                attention_mask=attention_mask,
                max_new_tokens=MAX_NEW_TOKENS,
                do_sample=True,
                temperature=0.3,
                top_p=0.9,
                repetition_penalty=1.1,
                pad_token_id=self.tokenizer.eos_token_id
            )

        response = self.tokenizer.decode(output_ids[0][len(input_ids[0]):], skip_special_tokens=True).strip()

        # 5. Cập nhật lịch sử (chỉ lưu query gốc, không lưu prompt kèm context)
        self.history.append({"role": "user", "content": user_query})
        self.history.append({"role": "assistant", "content": response})
        if len(self.history) > 8:
            self.history = self.history[-8:]

        return response

if __name__ == "__main__":
    import time
    chat_system = DinhVangChat()
    print("\n[AI Đỉnh Vàng] Đã sẵn sàng! (Gõ 'exit' để thoát)")
    
    while True:
        try:
            query = input("\nUser: ").strip()
            if query.lower() in ['exit', 'quit', 'thoát']:
                break
            if not query:
                continue
                
            start_t = time.time()
            resp = chat_system.generate_response(query)
            elapsed = time.time() - start_t
            print(f"Trợ lý: {resp}\n⏱️ Thời gian suy luận: {elapsed:.2f}s")
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Lỗi: {e}")
