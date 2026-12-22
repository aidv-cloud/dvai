import requests

API_URL = "https://6b28e3094c7d6cb62fd2c8d9.mockapi.io/posts"

def clear_all():
    print("Đang lấy danh sách bài viết từ MockAPI...")
    res = requests.get(API_URL)
    if res.status_code != 200:
        print(f"Lỗi khi lấy dữ liệu: {res.status_code}")
        return

    posts = res.json()
    print(f"Tìm thấy {len(posts)} bài viết. Đang tiến hành xóa...")

    for post in posts:
        post_id = post.get("id")
        del_url = f"{API_URL}/{post_id}"
        del_res = requests.delete(del_url)
        if del_res.status_code in [200, 204]:
            print(f"Đã xóa thành công bài viết ID: {post_id}")
        else:
            print(f"Lỗi khi xóa bài viết ID {post_id}: {del_res.status_code}")

    print("Đã xóa sạch toàn bộ dữ liệu trên MockAPI!")

if __name__ == "__main__":
    clear_all()
