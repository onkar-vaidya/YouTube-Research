
import json
import os
import re

# Inputs
TRANSCRIPTS_LIST_FILE = "transcripts.txt"
METADATA_FILE = "sleep_content_full.json"
TRANSCRIPTS_DIR = "Transcripts"
SINGLE_TRANSCRIPTS_DIR = "Single_Transcripts"
OUTPUT_BATCH_FILE = "sleep_transcripts_batch_final.json"

def get_target_ids():
    ids = []
    if os.path.exists(TRANSCRIPTS_LIST_FILE):
        with open(TRANSCRIPTS_LIST_FILE, 'r') as f:
            for line in f:
                line = line.strip()
                m = re.search(r'v=([a-zA-Z0-9_-]{11})', line)
                if m:
                    ids.append(m.group(1))
    return ids

def load_metadata():
    meta = {}
    if os.path.exists(METADATA_FILE):
        with open(METADATA_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            for video in data.get("videos", []):
                raw_id = video.get("video_id", "")
                
                # Extract clean ID
                clean_id = raw_id
                m = re.search(r'([a-zA-Z0-9_-]{11})', raw_id)
                if m:
                    clean_id = m.group(1)
                
                meta[clean_id] = video.get("title", "")
    return meta

def main():
    target_ids = get_target_ids()
    metadata = load_metadata()
    
    final_batch = []
    
    print(f"Processing {len(target_ids)} videos...")
    
    found_count = 0
    missing_count = 0
    
    for vid in target_ids:
        item = {
            "video_id": vid,
            "title": metadata.get(vid, "Unknown Title"),
            "transcript": ""
        }
        
        # Check source 1: Transcripts/{ID}_data.json
        path1 = os.path.join(TRANSCRIPTS_DIR, f"{vid}_data.json")
        # Check source 2: Single_Transcripts/{ID}.txt
        path2 = os.path.join(SINGLE_TRANSCRIPTS_DIR, f"{vid}.txt")
        
        if os.path.exists(path1):
            with open(path1, 'r', encoding='utf-8') as f:
                data = json.load(f)
                item["transcript"] = data.get("transcript", "")
                # Prefer title from file if metadata missing
                if item["title"] == "Unknown Title":
                    item["title"] = data.get("title", "Unknown Title")
            found_count += 1
            
        elif os.path.exists(path2):
            with open(path2, 'r', encoding='utf-8') as f:
                item["transcript"] = f.read()
            found_count += 1
            
        else:
            print(f"[MISSING] Transcript not found for {vid}")
            missing_count += 1
            continue

        final_batch.append(item)
    
    # Save Output
    with open(OUTPUT_BATCH_FILE, 'w', encoding='utf-8') as f:
        json.dump(final_batch, f, indent=2, ensure_ascii=False)
        
    print("-" * 40)
    print(f"Batch compiled: {len(final_batch)} videos")
    print(f"Found: {found_count}")
    print(f"Missing: {missing_count}")
    print(f"Output: {OUTPUT_BATCH_FILE}")

if __name__ == "__main__":
    main()
