import os
import glob
import re
import urllib.request
import urllib.error
import socket

def check_links():
    pattern = re.compile(r'https://www.dinhvangcomputer.vn/[^\s\)\]\>\"]+')
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, 'data')
    md_files = glob.glob(os.path.join(data_dir, 'Danh_sach_*.md'))
    if not md_files:
        md_files = glob.glob('Danh_sach_*.md')
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    broken_links = []
    checked_urls = {} # url -> (status, err)

    for filepath in md_files:
        print(f"Scanning {filepath}...")
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except Exception as e:
            print(f"Error reading {filepath}: {e}")
            continue
            
        for line_idx, line in enumerate(lines, start=1):
            urls = pattern.findall(line)
            for url in urls:
                url = url.rstrip('`.,;:!?')
                
                if url in checked_urls:
                    status, err = checked_urls[url]
                    if (status and status >= 400) or err:
                        broken_links.append((filepath, line_idx, url, status, err))
                    continue
                
                status = None
                err = None
                try:
                    req = urllib.request.Request(url, headers=headers, method='GET')
                    with urllib.request.urlopen(req, timeout=10) as response:
                        status = response.status
                except urllib.error.HTTPError as e:
                    status = e.code
                except urllib.error.URLError as e:
                    if isinstance(e.reason, socket.timeout):
                        err = "Timeout"
                    else:
                        err = str(e.reason)
                except socket.timeout:
                    err = "Timeout"
                except Exception as e:
                    err = str(e)
                
                checked_urls[url] = (status, err)
                
                if (status and status >= 400) or err:
                    broken_links.append((filepath, line_idx, url, status, err))
                    print(f"[BROKEN] {filepath}:{line_idx} - {url} (Status: {status}, Err: {err})")
                else:
                    print(f"[OK] {filepath}:{line_idx} - {url} (Status: {status})")

    # Write to link_loi.txt
    with open('link_loi.txt', 'w', encoding='utf-8') as out:
        out.write(f"Tổng số link lỗi phát hiện: {len(broken_links)}\n\n")
        for filepath, line_idx, url, status, err in broken_links:
            reason = f"HTTP {status}" if status else err
            out.write(f"- File: {filepath} | Dòng: {line_idx} | URL: {url} | Lỗi: {reason}\n")
            
    print(f"\nHoàn thành! Đã lưu {len(broken_links)} link lỗi vào file link_loi.txt.")

if __name__ == '__main__':
    check_links()
