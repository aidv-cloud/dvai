import os
import sys
import re
import csv
from pathlib import Path

# Ensure UTF-8 output on Windows terminal
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

def run_qa(all_errors=False, check_cross_dups=False):
    base_dir = Path(__file__).resolve().parent.parent
    data_dir = base_dir / "data"
    output_dir = base_dir / "output"
    logs_dir = base_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    report_path = logs_dir / "qa_report.md"

    fails = []
    warns = []
    passes = []

    # 1. Load broken links from link_loi.txt if exists
    broken_urls = set()
    link_loi_path = base_dir / "link_loi.txt"
    if link_loi_path.exists():
        try:
            with open(link_loi_path, "r", encoding="utf-8") as f:
                for line in f:
                    if "URL:" in line:
                        parts = line.split("URL:")
                        if len(parts) > 1:
                            url_part = parts[1].split("|")[0].strip()
                            if url_part:
                                broken_urls.add(url_part)
        except Exception as e:
            print(f"[Warning] Could not parse link_loi.txt: {e}")

    # Track global URLs and titles for duplicate checks across files
    global_urls = {} # url -> filename
    global_titles = {} # title -> filename
    cross_dups = []

    # 2. Check data/Danh_sach_*.md files
    md_files = list(data_dir.glob("Danh_sach_*.md"))
    if not md_files:
        warns.append(("General", "No Danh_sach_*.md files found in data/ directory.", 0, ""))

    md_line_pattern = re.compile(r'^\s*-\s*\[(.*?)\]\((.*?)\)\s*\|\s*(.*)$')

    for md_path in md_files:
        filename = md_path.name
        file_urls = {} # url -> line_no
        file_titles = {} # title -> line_no

        try:
            with open(md_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except UnicodeDecodeError:
            fails.append((filename, 1, "Encoding Error", "File is not valid UTF-8 encoding."))
            continue
        except Exception as e:
            fails.append((filename, 1, "Read Error", str(e)))
            continue

        for idx, line in enumerate(lines, start=1):
            line_str = line.strip()
            if not line_str.startswith("-"):
                continue
            
            match = md_line_pattern.match(line_str)
            if not match:
                # Might be header or note, but if it starts with - [
                if line_str.startswith("- ["):
                    warns.append((filename, idx, "Markdown Format Warning", f"Line does not match standard `- [Title](url) | Price` pattern: {line_str[:60]}"))
                continue

            title, url, price_str = match.groups()
            title = title.strip()
            url = url.strip()
            price_str = price_str.strip()

            # Check price format
            # Valid price: positive integer or "Liên hệ" / "Liên Hệ"
            is_valid_price = False
            clean_price = price_str.replace("đ", "").replace(".", "").replace(",", "").strip()
            if clean_price.lower() in ["liên hệ", "lien he"]:
                is_valid_price = True
            else:
                if clean_price.isdigit() and int(clean_price) > 0:
                    is_valid_price = True

            if not is_valid_price:
                fails.append((filename, idx, "Invalid Price Format", f"Price '{price_str}' is invalid or zero/negative for product '{title[:40]}'..."))

            # Check broken link from link_loi.txt
            if url in broken_urls or any(url.rstrip('/') == bu.rstrip('/') for bu in broken_urls):
                warns.append((filename, idx, "Broken Link in Markdown", f"URL '{url}' is marked as broken in link_loi.txt."))

            # Check duplicates within file (FAIL)
            if url in file_urls:
                fails.append((filename, idx, "Duplicate URL in File", f"URL '{url}' is duplicated (first seen at line {file_urls[url]})."))
            else:
                file_urls[url] = idx

            if title in file_titles:
                fails.append((filename, idx, "Duplicate Title in File", f"Product title '{title[:40]}' is duplicated (first seen at line {file_titles[title]})."))
            else:
                file_titles[title] = idx

            # Check duplicates across files (optional WARN with --cross-dups)
            if url in global_urls and global_urls[url] != filename:
                cross_dups.append((filename, idx, "Duplicate URL Across Files", f"URL '{url}' also exists in {global_urls[url]}."))
            else:
                global_urls[url] = filename

            if title in global_titles and global_titles[title] != filename:
                cross_dups.append((filename, idx, "Duplicate Title Across Files", f"Title '{title[:40]}' also exists in {global_titles[title]}."))
            else:
                global_titles[title] = filename

        passes.append(f"Checked MD file: {filename} ({len(lines)} lines)")

    if cross_dups:
        if check_cross_dups:
            warns.extend(cross_dups)
        else:
            passes.append(f"Cross-file category overlaps: {len(cross_dups)} (run with --cross-dups to inspect)")

    # 3. Check existing CSV files in output/
    csv_paths = sorted(output_dir.glob("*.csv")) if output_dir.exists() else []
    for csv_path in csv_paths:
        csv_name = csv_path.name

        try:
            with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                headers = reader.fieldnames
                if not headers:
                    fails.append((csv_name, 1, "Empty CSV", "CSV file has no headers."))
                    continue

                skus = {} # sku -> line_no
                for idx, row in enumerate(reader, start=2): # start=2 for header row
                    sku = row.get("SKU", "").strip()
                    name = row.get("Ten_san_pham", "").strip()
                    
                    # Determine price column
                    price = row.get("Gia_ban", "").strip() or row.get("Gia_moi", "").strip()

                    # Check required fields
                    if not name:
                        fails.append((csv_name, idx, "Missing Product Name", f"Row {idx} is missing 'Ten_san_pham'."))

                    # Check SKU duplicate in CSV
                    if sku:
                        if sku in skus:
                            fails.append((csv_name, idx, "Duplicate SKU", f"SKU '{sku}' is duplicated at row {idx} (first at row {skus[sku]})."))
                        else:
                            skus[sku] = idx

                    # Check price in CSV
                    if price:
                        clean_p = price.replace("đ", "").replace(".", "").replace(",", "").strip()
                        if clean_p.lower() not in ["liên hệ", "lien he"]:
                            if not (clean_p.isdigit() and int(clean_p) > 0):
                                fails.append((csv_name, idx, "Invalid CSV Price", f"Price '{price}' for SKU '{sku}' is invalid."))

                    # Check broken link in CSV (FAIL)
                    # Check if any URL or image in CSV matches broken link
                    for k, v in row.items():
                        if isinstance(v, str) and (v in broken_urls or any(v.rstrip('/') == bu.rstrip('/') for bu in broken_urls)):
                            fails.append((csv_name, idx, "Broken Link in CSV", f"Field '{k}' contains broken URL '{v}'."))

                passes.append(f"Checked CSV file: {csv_name} ({len(skus)} unique SKUs)")
        except Exception as e:
            fails.append((csv_name, 1, "CSV Parse Error", str(e)))

    # 4. Check logs/changes_log.txt tail
    changes_log_path = logs_dir / "changes_log.txt"
    if changes_log_path.exists():
        try:
            with open(changes_log_path, "r", encoding="utf-8") as f:
                log_lines = f.readlines()
            passes.append(f"Checked changes_log.txt ({len(log_lines)} lines)")
        except Exception as e:
            warns.append(("changes_log.txt", 1, "Read Warning", str(e)))

    # 5. Generate Report logs/qa_report.md
    with open(report_path, "w", encoding="utf-8") as rep:
        rep.write("# Data QA Report\n\n")
        rep.write(f"- **Total FAILs:** {len(fails)}\n")
        rep.write(f"- **Total WARNs:** {len(warns)}\n")
        rep.write(f"- **Total PASS checks:** {len(passes)}\n\n")

        rep.write("## 1. FAILures (Blocking Errors)\n")
        if fails:
            for item in (fails if all_errors else fails[:50]):
                filename, line, category, msg = item
                rep.write(f"- **[{category}]** `{filename}:{line}` - {msg}\n")
            if not all_errors and len(fails) > 50:
                rep.write(f"\n*...and {len(fails) - 50} more FAILs (run with --all to see all).* \n")
        else:
            rep.write("None. All checks passed successfully!\n")

        rep.write("\n## 2. WARNINGs (Non-blocking)\n")
        if warns:
            for item in (warns if all_errors else warns[:50]):
                filename, line, category, msg = item
                rep.write(f"- **[{category}]** `{filename}:{line}` - {msg}\n")
            if not all_errors and len(warns) > 50:
                rep.write(f"\n*...and {len(warns) - 50} more WARNs.* \n")
        else:
            rep.write("None.\n")

        rep.write("\n## 3. PASS Summary\n")
        for p in passes:
            rep.write(f"- {p}\n")

    # 6. Print terminal summary
    print("========================================")
    print("          DATA QA CHECK REPORT          ")
    print("========================================")
    print(f"FAILs : {len(fails)}")
    print(f"WARNs : {len(warns)}")
    print(f"PASSes: {len(passes)}")
    print(f"Report saved to: {report_path}")
    print("========================================")

    if fails:
        print("\n[!] Top FAIL examples:")
        for item in fails[:5]:
            print(f"  - [{item[2]}] {item[0]}:{item[1]} -> {item[3]}")
        sys.exit(1)
    else:
        print("\n[+] QA check PASSED (No blocking FAILs found).")
        sys.exit(0)

if __name__ == "__main__":
    all_flag = "--all" in sys.argv
    cross_dups_flag = "--cross-dups" in sys.argv
    run_qa(all_errors=all_flag, check_cross_dups=cross_dups_flag)
