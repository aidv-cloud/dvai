import os
import requests
from dotenv import load_dotenv

# Load biến môi trường từ file .env
load_dotenv()

API_URL = os.getenv("CMS_API_URL", "")
USERNAME = os.getenv("CMS_USERNAME", "")
APP_PASSWORD = os.getenv("CMS_APP_PASSWORD", "")

def test_connection():
    """Kiểm tra kết nối và xác thực tới CMS REST API"""
    if not API_URL or "dinhvangcomputer.vn" in API_URL and not USERNAME:
        print("[CHẾ ĐỘ GIẢ LẬP / DRY-RUN] Chưa cấu hình CMS_API_URL hoặc thông tin xác thực.")
        print("Bạn có thể test luồng dữ liệu mà không cần gọi API thật.")
        return False

    endpoint = f"{API_URL}posts"
    try:
        response = requests.get(endpoint, auth=(USERNAME, APP_PASSWORD), timeout=10)
        if response.status_code == 200:
            print("Kết nối và xác thực API thành công!")
            return True
        else:
            print(f"Lỗi kết nối API: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"Lỗi kết nối: {e}")
        return False

def publish_product(product_data):
    """Đẩy bài viết/sản phẩm lên CMS (Draft) hoặc chạy Dry-Run nếu chưa có API URL"""
    payload = {
        "title": product_data.get("Ten_san_pham"),
        "content": product_data.get("Mo_ta_chi_tiet_HTML", ""),
        "status": "draft",
        "meta": {
            "sku": product_data.get("SKU"),
            "price": product_data.get("Gia_moi") or product_data.get("Gia_ban"),
            "stock_status": product_data.get("Trang_thai_Ton_kho"),
            "image": product_data.get("image", ""),
            "url": product_data.get("url", "")
        }
    }

    if not API_URL or not USERNAME or not APP_PASSWORD:
        print(f"\n[DRY-RUN PUBLISH] Giả lập đăng sản phẩm thành công:")
        print(f" - Tiêu đề: {payload['title']}")
        print(f" - SKU: {payload['meta']['sku']}")
        print(f" - Giá: {payload['meta']['price']}")
        print(f" - Trạng thái: {payload['status']}")
        return {"id": 9999, "status": "draft", "title": {"rendered": payload["title"]}}

    endpoint = f"{API_URL}posts"
    try:
        response = requests.post(endpoint, json=payload, auth=(USERNAME, APP_PASSWORD), timeout=15)
        if response.status_code in [200, 201]:
            created_data = response.json()
            print(f"[THÀNH CÔNG] Đã đăng bản nháp: {product_data.get('Ten_san_pham')}")
            print(f" - HTTP Status Code: {response.status_code}")
            print(f" - Phản hồi từ Server (JSON): {created_data}")
            return created_data
        else:
            print(f"[LỖI] Không thể đăng sản phẩm: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"[LỖI NGOẠI LỆ] {e}")
        return None

if __name__ == "__main__":
    print("Đang kiểm tra kết nối API (hoặc Dry-Run)...")
    if not test_connection():
        # Thử chạy dry-run với dữ liệu mẫu từ sync_plan.csv
        sample_product = {
            "SKU": "SKU-03-01",
            "Ten_san_pham": "Sản phẩm mẫu AI Agent Computer - Đỉnh Vàng Computer",
            "Gia_moi": "12000000",
            "Trang_thai_Ton_kho": "http://schema.org/InStock",
            "Mo_ta_chi_tiet_HTML": "<p>Mô tả chi tiết sản phẩm mẫu AI Agent Computer.</p>"
        }
        print("\nChạy thử nghiệm (Dry-Run) với sản phẩm mẫu:")
        publish_product(sample_product)
