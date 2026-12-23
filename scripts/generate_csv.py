import argparse
import csv
import json
import os
import sys

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
default_output_dir = os.path.join(base_dir, "output")


def load_existing_products(csv_path):
    """Load existing products keyed by SKU from a CSV file."""
    existing = {}
    if not csv_path or not os.path.exists(csv_path):
        return existing
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            sku = row.get("SKU", "").strip()
            if sku:
                existing[sku] = row
    return existing


def build_sync_plan(json_path, existing_csv_path, plan_path):
    """Compare F12 JSON-LD items against existing CSV products and write a sync plan."""
    if not os.path.exists(json_path):
        print(f"[LỖI] Không tìm thấy file JSON đầu vào: {json_path}")
        return 1

    os.makedirs(os.path.dirname(os.path.abspath(plan_path)), exist_ok=True)
    existing_products = load_existing_products(existing_csv_path)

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

        if color.lower() == "black" and "xám" in name.lower():
            color = "Xám (đã đối chiếu với tên sản phẩm)"

        if sku in existing_products:
            old_price = existing_products[sku].get("Gia_ban", "")
            if "OutOfStock" in availability:
                action = "UPDATE_OUT_OF_STOCK"
                note = "Sản phẩm hết hàng (OutOfStock). Đổi trạng thái tồn kho, TUYỆT ĐỐI KHÔNG XÓA bản ghi."
            else:
                action = "UPDATE_PRICE_STOCK"
                note = f"Cập nhật giá mới ({price}), giữ nguyên mô tả tối ưu và slug/url cũ."
            summary_reports.append(
                f"[CẬP NHẬT] SKU: {sku} | Tên: {name} | Hành động: {action} | Giá cũ: {old_price} -> Giá mới: {price}"
            )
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
            "Ghi_chu": note,
        })

    plan_headers = ["SKU", "Ten_san_pham", "Hanh_dong", "Gia_moi", "Trang_thai_Ton_kho", "Ghi_chu"]
    with open(plan_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=plan_headers)
        writer.writeheader()
        writer.writerows(plan_rows)

    print("\n".join(summary_reports))
    print(f"\nĐã lưu kế hoạch đồng bộ ({len(plan_rows)} sản phẩm) tại: {plan_path}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Đối chiếu dữ liệu JSON-LD F12 và xuất kế hoạch đồng bộ CSV.")
    parser.add_argument("--input", required=True, help="Đường dẫn file JSON đầu vào (F12/ldJson).")
    parser.add_argument(
        "--existing",
        default=os.path.join(default_output_dir, "san_pham_moi.csv"),
        help="Đường dẫn file CSV sản phẩm hiện có để đối chiếu SKU.",
    )
    parser.add_argument(
        "--output",
        default=os.path.join(default_output_dir, "sync_plan.csv"),
        help="Đường dẫn file CSV kế hoạch đồng bộ đầu ra.",
    )
    args = parser.parse_args()
    sys.exit(build_sync_plan(args.input, args.existing, args.output))


if __name__ == "__main__":
    main()
