
import csv
import re
import os

INPUT_FILE = "scraped_videos_fast.csv"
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
    
    try:
        parts = url.split('/')
        if len(parts[-1]) == 11: return parts[-1]
    except: pass
    return None

def main():
    # 1. Get Target IDs from Input
    target_ids = {} # ID -> (first_query, title)
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8', errors='replace') as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) > 5:
                    url = row[5]
                    title = row[2] if len(row) > 2 else "Unknown"
                    query = row[0] if len(row) > 0 else "Unknown"
                    vid = extract_video_id(url)
                    if vid:
                        target_ids[vid] = (query, title, url)
    except FileNotFoundError:
        return

    # 2. Check Output for these IDs
    found_ids = set()
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, 'r', encoding='utf-8', errors='replace') as f:
                reader = csv.reader(f)
                next(reader, None) 
                for row in reader:
                    if len(row) > 1:
                        url = row[1]
                        vid = extract_video_id(url)
                        if vid:
                             found_ids.add(vid)
        except Exception: pass

    # 3. List Missing
    missing = []
    for vid, info in target_ids.items():
        if vid not in found_ids:
            missing.append(info)
            
    print(f"Missing Count: {len(missing)}")
    if missing:
        print("Missing Videos:")
        for m in missing:
            print(f" - Query: {m[0]}, Title: {m[1]}, URL: {m[2]}")

if __name__ == "__main__":
    main()
