import os
import re
import subprocess
import time
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
LOGS_DIR = os.path.join(BASE_DIR, "logs")

BASE_URL = "https://www.dinhvangcomputer.vn/"
SEARCH_PAGE = "https://www.dinhvangcomputer.vn/tim-kiem.html?scat_id=&search=&q="
TARGET_MD = os.path.join(DATA_DIR, "01_Trang_chu.md")
LOG_FILE = os.path.join(LOGS_DIR, "changes_log.txt")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

# Rate limiting settings (delay in seconds between requests)
REQUEST_DELAY = 0.3


def rate_limited_get(url, headers=HEADERS, timeout=15):
    """Thực hiện HTTP GET kèm theo giới hạn tốc độ (rate limiting) để tránh quá tải server."""
    time.sleep(REQUEST_DELAY)
    return requests.get(url, headers=headers, timeout=timeout)


def fetch_live_categories():
    """Quét toàn bộ danh mục từ menu trái (.sub-menu-left a)."""
    try:
        res = rate_limited_get(SEARCH_PAGE)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")

        categories = []
        seen_urls = set()
        for a in soup.select(".sub-menu-left a"):
            name = a.get_text(strip=True)
            href = a.get("href", "").strip()
            if not name or not href:
                continue
            full_url = urljoin(BASE_URL, href)
            if full_url not in seen_urls:
                seen_urls.add(full_url)
                categories.append((name, full_url))
        return categories
    except Exception as e:
        print(f"Lỗi khi cào danh mục: {e}")
        return []


def fetch_products_for_category(cat_url):
    """Cào toàn bộ sản phẩm của một danh mục và lấy tổng số sản phẩm từ thông báo website (.count-pro)."""
    products = []
    seen_product_urls = set()
    total_reported = "Không rõ"
    page = 1

    while True:
        if page == 1:
            page_url = cat_url
        else:
            page_url = f"{cat_url}?p={page-1}" if "?" not in cat_url else f"{cat_url}&p={page-1}"

        try:
            res = rate_limited_get(page_url)
            if res.status_code != 200:
                break
            soup = BeautifulSoup(res.text, "html.parser")

            if page == 1:
                count_div = soup.select_one(".count-pro")
                if count_div:
                    match = re.search(r"(\d+)\s*sản phẩm", count_div.get_text(), re.IGNORECASE)
                    if match:
                        total_reported = match.group(1)

            items = soup.select(".producct-list-n .item-n")
            if not items:
                break

            page_items_count = 0
            for item in items:
                name_a = item.select_one("a.p-n-name")
                name = name_a.get_text(strip=True) if name_a else ""
                href = name_a.get("href") if name_a else ""
                if not name:
                    img = item.find("img")
                    if img:
                        name = img.get("alt", "")
                if not href:
                    img_a = item.select_one("a.p-n-img")
                    if img_a:
                        href = img_a.get("href", "")

                price_div = item.select_one(".p-n-price")
                if price_div:
                    spans = price_div.find_all(["span", "del", "ins", "b"])
                    if spans:
                        prices = [s.get_text(strip=True) for s in spans if s.get_text(strip=True)]
                        prices = [p for p in prices if 'đ' in p or 'Liên' in p]
                        if len(prices) >= 2:
                            price = f"{prices[0]} / {prices[1]}"
                        elif len(prices) == 1:
                            price = prices[0]
                        else:
                            price = price_div.get_text(strip=True)
                    else:
                        text = price_div.get_text(strip=True)
                        matches = re.findall(r'[\d\.,]+đ', text)
                        if len(matches) >= 2:
                            price = f"{matches[0]} / {matches[1]}"
                        else:
                            price = text
                else:
                    price = "Liên Hệ"

                if price.startswith("0đ") and len(price) > 2:
                    price = price[2:].strip()

                if name and href:
                    full_product_url = urljoin(BASE_URL, href)
                    if full_product_url not in seen_product_urls:
                        seen_product_urls.add(full_product_url)
                        products.append((name, href, price))
                        page_items_count += 1

            if page_items_count == 0:
                break
            page += 1
            if page > 301:
                break
        except Exception as e:
            print(f"Lỗi khi cào sản phẩm trang {page} của {cat_url}: {e}")
            break
    return products, total_reported


def url_to_filename(url, name=""):
    """Chuyển URL danh mục thành tên file chuẩn: Danh_sach_<slug>.md"""
    if "agent-computer" in url or "AI Agent" in name:
        return "Danh_sach_ai_agent_computer.md"
    slug = urlparse(url).path.strip("/")
    slug = re.sub(r"[^a-zA-Z0-9_-]", "_", slug)
    slug = slug.replace("-", "_")
    return f"Danh_sach_{slug}.md"


def slug_valid(filename):
    return filename not in ("Danh_sach_.md", "Danh_sach__.md")


def update_category_files(categories):
    """Cập nhật hoặc tạo mới các file Danh_sach_<slug>.md kèm danh sách sản phẩm và tổng số trên web."""
    updated_files = []
    for name, url in categories:
        filename = url_to_filename(url, name)
        if not slug_valid(filename):
            continue

        print(f"Đang cào sản phẩm cho danh mục: {name} ({url})")
        products, total_reported = fetch_products_for_category(url)
        print(f" -> Web báo: {total_reported} sản phẩm | Thu thập thực tế: {len(products)} sản phẩm.")

        content = (
            f"# Danh sách sản phẩm: {name}\n\n"
            f"- **Danh mục gốc:** {url}\n"
            f"- **Tổng số sản phẩm trên web:** {total_reported}\n"
            f"- **Số sản phẩm thu thập thực tế:** {len(products)}\n"
            f"- **Trạng thái:** Được cập nhật tự động bởi `auto_scraper.py`\n\n"
            f"> Base URL: `{url}` | Mặc định: BH 12T | Còn hàng\n\n"
        )

        if products:
            for prod_name, prod_href, prod_price in products:
                content += f"- [{prod_name}]({prod_href}) | {prod_price}\n"
        else:
            content += "*(Không có sản phẩm nào hoặc danh mục chỉ chứa thông tin liên hệ)*\n"

        os.makedirs(DATA_DIR, exist_ok=True)
        filepath = os.path.join(DATA_DIR, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        updated_files.append((filename, name, url, total_reported, len(products)))
        print(f"[CẬP NHẬT FILE] {filepath} (Web: {total_reported}, Thu thập: {len(products)})")

    return updated_files


def update_home_and_log(categories, updated_files):
    """Ghi nhận vào 01_Trang_chu.md và changes_log.txt."""
    if os.path.exists(TARGET_MD):
        with open(TARGET_MD, "r", encoding="utf-8") as f:
            home_content = f.read()

        new_links = []
        for name, url in categories:
            if url not in home_content and name not in home_content:
                new_links.append(f"- [{name}]({url})")

        if new_links:
            with open(TARGET_MD, "a", encoding="utf-8") as f:
                f.write("\n\n### Danh mục phát hiện tự động\n")
                f.write("\n".join(new_links) + "\n")
            print(f"Đã thêm {len(new_links)} danh mục mới vào {TARGET_MD}.")

    os.makedirs(LOGS_DIR, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as log:
        log.write(f"\n--- Cập nhật danh mục & sản phẩm tự động ({len(updated_files)} danh mục) ---\n")
        for filename, name, url, total_rep, count in updated_files:
            log.write(f"- {filename} | {name} | Web báo: {total_rep} | Thu thập: {count} sản phẩm | {url}\n")


def rebuild_graph():
    """Chạy lại build_graph_finalize.py và graphify update ."""
    script_finalize = os.path.join(BASE_DIR, "scripts", "build_graph_finalize.py")
    if os.path.exists(script_finalize):
        print("Đang cập nhật Knowledge Graph...")
        subprocess.run(["python", script_finalize], cwd=BASE_DIR, check=False)
        subprocess.run(["graphify", "update", "."], cwd=BASE_DIR, check=False)
        print("Hoàn tất cập nhật Graph!")


if __name__ == "__main__":
    cats = fetch_live_categories()
    print(f"Quét được tổng cộng {len(cats)} danh mục từ website.")
    if cats:
        updated_files = update_category_files(cats)
        update_home_and_log(cats, updated_files)
        rebuild_graph()
    else:
        print("Không quét được danh mục nào.")
