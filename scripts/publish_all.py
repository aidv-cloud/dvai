import csv
from web_publisher import publish_product

def publish_all():
    with open('output/sync_plan.csv', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        count = 0
        for r in reader:
            product_data = {
                "Ten_san_pham": r["Ten_san_pham"],
                "SKU": r["SKU"],
                "Gia_moi": r["Gia_moi"],
                "Trang_thai_Ton_kho": r["Trang_thai_Ton_kho"],
                "Mo_ta_chi_tiet_HTML": f"<p>{r['Ghi_chu']}</p>",
                "image": f"https://www.dinhvangcomputer.vn/upload/{r['SKU'].lower()}.jpg"
            }
            print(f"Đang đẩy: {r['Ten_san_pham']}...")
            publish_product(product_data)
            count += 1
        print(f"Đã đẩy thành công tổng cộng {count} sản phẩm lên MockAPI!")

if __name__ == "__main__":
    publish_all()
