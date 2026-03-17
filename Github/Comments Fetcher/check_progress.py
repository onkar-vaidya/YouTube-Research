
import csv
import re
import os

INPUT_FILE = "scraped_videos_fast.csv"
OUTPUT_FILE = "scraped_videos_fast_comments_converted.csv" 
# Wait, user said "scraped_videos_fast_comments.csv", but main.py said that too.
# However, I saw "scraped_videos_fast_comments_converted.csv" which is huge (299MB) 
# and "scraped_videos_fast_comments.csv" (23MB).
# Let's check main.py again. line 15: CSV_FILE = "scraped_videos_fast_comments.csv".
# Using that.

OUTPUT_FILE = "scraped_videos_fast_comments.csv"

def extract_video_id(url):
    if not url or not isinstance(url, str): return None
    url = url.strip()
    patterns = [
        r'(?:v=|vi=)([A-Za-z0-9_-]{11})',
        r'youtu\.be\/([A-Za-z0-9_-]{11})',
        r'\/embed\/([A-Za-z0-9_-]{11})',
        r'\/shorts\/([A-Za-z0-9_-]{11})',
        r'\/v\/([A-Za-z0-9_-]{11})'
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match: return match.group(1)
    
    # Fallback minimal
    try:
        parts = url.split('/')
        if len(parts[-1]) == 11: return parts[-1]
    except: pass
    return None

def main():
    # 1. Get Target IDs from Input
    target_ids = set()
    total_input_lines = 0
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8', errors='replace') as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) > 5:
                    url = row[5]
                    vid = extract_video_id(url)
                    if vid:
                        target_ids.add(vid)
                    total_input_lines += 1
    except FileNotFoundError:
        print(f"Input file {INPUT_FILE} not found.")
        return

    print(f"Total input videos (unique IDs): {len(target_ids)} (from {total_input_lines} lines)")

    # 2. Check Output for these IDs
    processed_count = 0
    found_ids = set()
    
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, 'r', encoding='utf-8', errors='replace') as f:
                # We can just iterate lines and search for IDs to be faster? 
                # Or csv parse. CSV parse is safer.
                reader = csv.reader(f)
                next(reader, None) # header
                for row in reader:
                    if len(row) > 1:
                        # URL is index 1 in output according to main.py
                        url = row[1]
                        vid = extract_video_id(url)
                        if vid and vid in target_ids:
                             found_ids.add(vid)
        except Exception as e:
            print(f"Error reading output: {e}")

    remaining = len(target_ids) - len(found_ids)
    print(f"Processed: {len(found_ids)}")
    print(f"Remaining: {remaining}")

if __name__ == "__main__":
    main()
