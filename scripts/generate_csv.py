import os
import csv
import json

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
output_dir = os.path.join(base_dir, "output")
os.makedirs(output_dir, exist_ok=True)

csv_path = os.path.join(output_dir, "san_pham_moi.csv")
json_path = os.path.join(base_dir, "f12_sync_test.json")
plan_path = os.path.join(output_dir, "sync_plan.csv")

# Load existing CSV products
existing_products = {}
if os.path.exists(csv_path):
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sku = row.get("SKU", "").strip()
            if sku:
                existing_products[sku] = row

# Load F12 JSON test cases
with open(json_path, "r", encoding="utf-8") as f:
    f12_items = json.load(f)

plan_rows = []
summary_reports = []

print("=== BÁO CÁO DRY-RUN ĐỐI CHIẾU F12 / JSON VỚI HỆ THỐNG ===")

for item in f12_items:
    sku = item.get("sku", "").strip()
    name = item.get("name", "").strip()
    offers = item.get("offers", {})
    price = str(offers.get("price", "")).strip()
    availability = offers.get("availability", "")
    color = item.get("color", "").strip()
    
    # Reconcile color with name if needed
    if color.lower() == "black" and "xám" in name.lower():
        color = "Xám (đã đối chiếu với tên sản phẩm)"
    
    action = ""
    note = ""
    
    if sku in existing_products:
        old_row = existing_products[sku]
        old_price = old_row.get("Gia_ban", "")
        if "OutOfStock" in availability:
            action = "UPDATE_OUT_OF_STOCK"
            note = f"Sản phẩm hết hàng (OutOfStock). Đổi trạng thái tồn kho, TUYỆT ĐỐI KHÔNG XÓA bản ghi."
        else:
            action = "UPDATE_PRICE_STOCK"
            note = f"Cập nhật giá mới ({price}), giữ nguyên mô tả tối ưu và slug/url cũ."
        summary_reports.append(f"[CẬP NHẬT] SKU: {sku} | Tên: {name} | Hành động: {action} | Giá cũ: {old_price} -> Giá mới: {price}")
    else:
        action = "CREATE_DRAFT"
        note = f"Sản phẩm mới chưa có trong hệ thống. Tạo mới với Trang_thai=Draft. Màu sắc đã đối chiếu: {color}."
        summary_reports.append(f"[TẠO MỚI] SKU: {sku} | Tên: {name} | Hành động: {action} | Giá: {price}")

    plan_rows.append({
        "SKU": sku,
        "Ten_san_pham": name,
        "Hanh_dong": action,
        "Gia_moi": price,
        "Trang_thai_Ton_kho": availability,
        "Ghi_chu": note
    })

# Write plan to sync_plan.csv
plan_headers = ["SKU", "Ten_san_pham", "Hanh_dong", "Gia_moi", "Trang_thai_Ton_kho", "Ghi_chu"]
with open(plan_path, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=plan_headers)
    writer.writeheader()
    writer.writerows(plan_rows)

print("\n".join(summary_reports))
print(f"\nĐã lưu kế hoạch đồng bộ (Dry-Run) thành công tại: {plan_path}")
