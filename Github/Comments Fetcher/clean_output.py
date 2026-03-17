
import csv
import os
import re

# File paths
INPUT_FILE = "scraped_videos_fast.csv"
OUTPUT_FILE = "scraped_videos_fast_comments.csv"

def extract_video_id(url):
    """Extracts the 11-character YouTube video ID from a URL."""
    if not url or not isinstance(url, str):
        return None
    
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
        if match:
            return match.group(1)
            
    # Fallback
    try:
        u = url.split('?')[0].split('#')[0]
        parts = u.split('/')
        last = parts[-1]
        if re.match(r'^[A-Za-z0-9_-]{11}$', last):
            return last
    except:
        pass
        
    return None

def clean_output():
    print("Starting cleaning process...")
    
    # 1. Get valid Video IDs from INPUT_FILE
    valid_video_ids = set()
    if os.path.exists(INPUT_FILE):
        print(f"Reading valid IDs from {INPUT_FILE}...")
        with open(INPUT_FILE, 'r', encoding='utf-8', errors='replace') as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) > 5:
                    url = row[5] # URL is at index 5 in input file
                    vid = extract_video_id(url)
                    if vid:
                        valid_video_ids.add(vid)
    else:
        print(f"Error: Input file {INPUT_FILE} not found!")
        return

    print(f"Found {len(valid_video_ids)} valid unique Video IDs in input.")

    # 2. Filter OUTPUT_FILE
    if not os.path.exists(OUTPUT_FILE):
        print(f"Output file {OUTPUT_FILE} does not exist. Nothing to clean.")
        return

    cleaned_rows = []
    header = []
    kept_count = 0
    removed_count = 0

    print(f"Filtering {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, 'r', encoding='utf-8', errors='replace') as f:
        reader = csv.reader(f)
        try:
            header = next(reader) # Read header
            cleaned_rows.append(header)
        except StopIteration:
            pass # Empty file

        for row in reader:
            if len(row) > 1:
                url = row[1] # Video Link is at index 1 in output file schema
                vid = extract_video_id(url)
                
                if vid and vid in valid_video_ids:
                    cleaned_rows.append(row)
                    kept_count += 1
                else:
                    removed_count += 1
                    # Optional: Print what's being removed for verification
                    # print(f"Removing: {vid} (not in input)")

    # 3. Write back to OUTPUT_FILE
    print(f"Writing {len(cleaned_rows)} rows back to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerows(cleaned_rows)

    print(f"Cleaning complete. Kept: {kept_count}, Removed: {removed_count}")

if __name__ == "__main__":
    clean_output()
