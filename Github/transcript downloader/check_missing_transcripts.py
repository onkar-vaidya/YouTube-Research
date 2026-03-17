
import json
import os
import math

# Paths
TRANSCRIPTS_DIR = "Transcripts"
JSON_FILE = "sleep_content_full.json"
OUTPUT_FILE = "missing_transcripts_batches.txt"

def get_downloaded_ids():
    ids = set()
    if not os.path.exists(TRANSCRIPTS_DIR):
        print(f"Directory {TRANSCRIPTS_DIR} not found.")
        return ids
    
    for filename in os.listdir(TRANSCRIPTS_DIR):
        if filename.endswith("_data.json"):
            # Extract ID: "VIDEOID_data.json"
            vid_id = filename.replace("_data.json", "")
            ids.add(vid_id)
        elif filename.endswith(".txt"):
             # Extract ID: "VIDEOID.txt" (if any exist in this format)
            vid_id = filename.replace(".txt", "")
            ids.add(vid_id)
    return ids

def get_all_ids():
    ids = []
    if not os.path.exists(JSON_FILE):
        print(f"File {JSON_FILE} not found.")
        return ids
        
    with open(JSON_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
        for video in data.get("videos", []):
            # Handle both "video_id": "ID" and "video_id": "URL" cases I saw in previous steps
            raw_id = video.get("video_id", "")
            # Robust ID extraction using regex for v=, shorts/, or plain ID
            import re
            match = re.search(r'([a-zA-Z0-9_-]{11})', raw_id)
            if match:
                 ids.append(match.group(1))
            else:
                 # Fallback if strict regex fails (unlikely for valid YT IDs)
                 ids.append(raw_id)
    return ids

def main():
    downloaded = get_downloaded_ids()
    all_videos = get_all_ids()
    
    # Preserve order from JSON for batches
    missing = [vid for vid in all_videos if vid not in downloaded]
    
    print(f"Total Videos in JSON: {len(all_videos)}")
    print(f"Total Downloaded: {len(downloaded)}")
    print(f"Missing: {len(missing)}")
    
    # Create Batches of 50
    BATCH_SIZE = 50
    num_batches = math.ceil(len(missing) / BATCH_SIZE)
    
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(f"Total Missing: {len(missing)}\n")
        f.write("="*40 + "\n\n")
        
        for i in range(num_batches):
            batch = missing[i*BATCH_SIZE : (i+1)*BATCH_SIZE]
            f.write(f"Batch {i+1} ({len(batch)} videos):\n")
            f.write("-" * 20 + "\n")
            # Comma separated for easy copy-pasting into python lists
            batch_str = ", ".join([f'"{vid}"' for vid in batch])
            f.write(batch_str + "\n\n")
            
            # Also list them one per line for other tools
            # f.write("\n".join(batch) + "\n\n")
            
    print(f"Batches written to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
