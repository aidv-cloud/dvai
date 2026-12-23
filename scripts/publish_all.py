import argparse
import csv
import os
import sys
from web_publisher import publish_product


def publish_all(csv_path, limit=None, dry_run=False):
    """Read products from a CSV file and publish them as drafts via web_publisher."""
    if not os.path.exists(csv_path):
        print(f"[LỖI] Không tìm thấy file CSV: {csv_path}")
        return 1

    with open(csv_path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        count = 0
        for row in reader:
            if limit is not None and count >= limit:
                break

            sku = (row.get("SKU") or "").strip()
            ten_sp = (row.get("Ten_san_pham") or "").strip()
            gia = (row.get("Gia_moi") or row.get("Gia_ban") or "").strip()
            ton_kho = (row.get("Trang_thai_Ton_kho") or "http://schema.org/InStock").strip()
            mo_ta = row.get("Mo_ta_chi_tiet_HTML") or f"<p>{row.get('Ghi_chu') or row.get('Mo_ta_ngan') or ''}</p>"

            product_data = {
                "Ten_san_pham": ten_sp,
                "SKU": sku,
                "Gia_moi": gia,
                "Trang_thai_Ton_kho": ton_kho,
                "Mo_ta_chi_tiet_HTML": mo_ta,
                "image": f"https://www.dinhvangcomputer.vn/upload/{sku.lower()}.jpg" if sku else "",
            }
            if dry_run:
                print(f"[DRY-RUN] Sẵn sàng đẩy Draft: {ten_sp} | SKU: {sku or '-'} | Giá: {gia}")
            else:
                print(f"Đang xử lý: {ten_sp}...")
                publish_product(product_data)
            count += 1

    print(f"\nHoàn thành xử lý {count} sản phẩm từ {csv_path}!")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Đẩy danh sách sản phẩm từ CSV lên CMS (hoặc Dry-Run).")
    parser.add_argument(
        "--input",
        default=os.path.join("output", "san_pham_moi.csv"),
        help="Đường dẫn file CSV sản phẩm đầu vào (mặc định: output/san_pham_moi.csv).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Giới hạn số sản phẩm xử lý (ví dụ --limit 1 để test trước).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Chỉ kiểm tra và in thông tin sản phẩm, không gọi API.",
    )
    args = parser.parse_args()
    sys.exit(publish_all(args.input, limit=args.limit, dry_run=args.dry_run))


if __name__ == "__main__":
    main()
