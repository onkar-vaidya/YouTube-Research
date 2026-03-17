import csv
import os
import re

# Configuration
INPUT_CSV = "emma_1315_clean.csv"
TRANSCRIPT_DIR = "Emma_Transcripts"
OUTPUT_CSV = "missing_transcripts.csv"

def extract_video_id(url):
    """Extract video ID from YouTube URL"""
    shorts_match = re.search(r'/shorts/([a-zA-Z0-9_-]{11})', url)
    watch_match = re.search(r'v=([a-zA-Z0-9_-]{11})', url)
    
    if shorts_match:
        return shorts_match.group(1)
    elif watch_match:
        return watch_match.group(1)
    elif len(url) == 11 and "youtube.com" not in url:
        return url
    return None

def main():
    # 1. Get list of all expected video IDs
    print(f"Reading {INPUT_CSV}...")
    all_videos = []
    try:
        with open(INPUT_CSV, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                vid_id = extract_video_id(row.get('Video Link', ''))
                if vid_id:
                    row['video_id'] = vid_id
                    all_videos.append(row)
    except FileNotFoundError:
        print(f"Error: {INPUT_CSV} not found.")
        return

    print(f"Found {len(all_videos)} videos in CSV.")

    # 2. Get list of existing transcripts
    print(f"Scanning {TRANSCRIPT_DIR}...")
    existing_ids = set()
    if os.path.exists(TRANSCRIPT_DIR):
        for filename in os.listdir(TRANSCRIPT_DIR):
            if filename.endswith(".txt"):
                vid_id = filename.replace(".txt", "")
                existing_ids.add(vid_id)
    else:
        print(f"Warning: {TRANSCRIPT_DIR} does not exist.")

    print(f"Found {len(existing_ids)} existing transcripts.")

    # 3. Find missing
    missing_videos = []
    for video in all_videos:
        if video['video_id'] not in existing_ids:
            missing_videos.append(video)

    print(f"Missing: {len(missing_videos)}")

    # 4. Write to output CSV
    if missing_videos:
        keys = missing_videos[0].keys()
        with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(missing_videos)
        print(f"Saved missing videos list to {OUTPUT_CSV}")
    else:
        print("No missing videos found! All transcripts are present.")

if __name__ == "__main__":
    main()
