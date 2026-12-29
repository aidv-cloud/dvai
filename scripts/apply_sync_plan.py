import argparse
import csv
import os
import sys

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
default_output_dir = os.path.join(base_dir, "output")

def apply_sync_plan(plan_path, target_csv_path):
    if not os.path.exists(plan_path):
        print(f"[LỖI] Không tìm thấy file kế hoạch đồng bộ: {plan_path}")
        return 1

    # Load existing target products
    target_products = {}
    target_headers = ["SKU", "Ten_san_pham", "Gia_moi", "Trang_thai_Ton_kho", "Mo_ta_chi_tiet_HTML"]
    
    if os.path.exists(target_csv_path):
        with open(target_csv_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames:
                target_headers = reader.fieldnames
            for row in reader:
                sku = row.get("SKU", "").strip()
                if sku:
                    target_products[sku] = row

    # Read sync plan
    with open(plan_path, "r", encoding="utf-8-sig") as f:
        plan_reader = csv.DictReader(f)
        plan_rows = list(plan_reader)

    updated_count = 0
    created_count = 0

    for row in plan_rows:
        sku = row.get("SKU", "").strip()
        name = row.get("Ten_san_pham", "").strip()
        action = row.get("Hanh_dong", "").strip()
        price = row.get("Gia_moi", "").strip()
        availability = row.get("Trang_thai_Ton_kho", "").strip()
        note = row.get("Ghi_chu", "").strip()

        if sku in target_products:
            # Update price / stock
            target_products[sku]["Gia_moi"] = price
            target_products[sku]["Trang_thai_Ton_kho"] = availability
            if "Ten_san_pham" in target_products[sku] and name:
                target_products[sku]["Ten_san_pham"] = name
            updated_count += 1
            print(f"[CẬP NHẬT] SKU: {sku} -> Giá mới: {price}")
        else:
            # Create new draft record
            new_row = {
                "SKU": sku,
                "Ten_san_pham": name,
                "Gia_moi": price,
                "Trang_thai_Ton_kho": availability,
                "Mo_ta_chi_tiet_HTML": f"<p>{name} - Giá: {price}đ. {note}</p>"
            }
            # Fill any extra target headers with empty string
            for h in target_headers:
                if h not in new_row:
                    new_row[h] = ""
            target_products[sku] = new_row
            created_count += 1
            print(f"[TẠO MỚI] SKU: {sku} -> Đã thêm vào danh sách.")

    # Write back to target csv
    os.makedirs(os.path.dirname(os.path.abspath(target_csv_path)), exist_ok=True)
    with open(target_csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=target_headers)
        writer.writeheader()
        for row in target_products.values():
            writer.writerow(row)

    print(f"\n[HOÀN TẤT] Đã áp dụng kế hoạch thành công!")
    print(f" - Tạo mới: {created_count} sản phẩm")
    print(f" - Cập nhật: {updated_count} sản phẩm")
    print(f" - Tổng số sản phẩm trong {target_csv_path}: {len(target_products)}")
    return 0

def main():
    parser = argparse.ArgumentParser(description="Áp dụng sync_plan.csv vào file sản phẩm chính san_pham_moi.csv.")
    parser.add_argument(
        "--plan",
        default=os.path.join(default_output_dir, "sync_plan.csv"),
        help="Đường dẫn file kế hoạch đồng bộ (sync_plan.csv).",
    )
    parser.add_argument(
        "--target",
        default=os.path.join(default_output_dir, "san_pham_moi.csv"),
        help="Đường dẫn file sản phẩm đích (san_pham_moi.csv).",
    )
    args = parser.parse_args()
    sys.exit(apply_sync_plan(args.plan, args.target))

if __name__ == "__main__":
    main()
