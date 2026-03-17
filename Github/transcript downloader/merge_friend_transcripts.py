
import json
import os
import re

TRANSCRIPT_FILE = "other transcripts.json"
MASTER_FILE = "emma_1096_complete.json" # Existing 982 + 114
OUTPUT_FILE = "emma_1166_complete.json"

def clean_json_file(filepath):
    """Repair the file with multiple JSON arrays and descriptive text."""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Extract all JSON arrays [...]
    arrays = re.findall(r'\[\s*\{.*?\}\s*\]', content, re.DOTALL)
    
    all_items = []
    for arr_str in arrays:
        try:
            items = json.loads(arr_str)
            all_items.extend(items)
        except json.JSONDecodeError:
            continue
    
    # Deduplicate by Name
    unique_items = {}
    for item in all_items:
        name = item.get("Name", "")
        if name:
            unique_items[name] = item
            
    return list(unique_items.values())

def main():
    print(f"Loading and cleaning {TRANSCRIPT_FILE}...")
    friend_data = clean_json_file(TRANSCRIPT_FILE)
    print(f"Extracted {len(friend_data)} unique transcripts from friend's file.")
    
    if os.path.exists(MASTER_FILE):
        with open(MASTER_FILE, 'r', encoding='utf-8') as f:
            master_data = json.load(f)
        print(f"Loaded master data with {len(master_data)} items.")
    else:
        master_data = []
        print("Master file not found, starting fresh.")

    # Convert friend's data to master schema
    # Friend schema: {"Name": "vid.m4a", "Transcript": "...", "Translation": "..."}
    # Master schema: {"video_id": "...", "title": "...", "description": "...", "transcript": "..."}
    
    master_vids = {item["video_id"] for item in master_data}
    new_count = 0
    
    for item in friend_data:
        vid = os.path.splitext(item.get("Name", ""))[0]
        if not vid: continue
        
        # Combine Transcript and Translation if they differ
        full_transcript = item.get("Transcript", "")
        translation = item.get("Translation", "")
        if translation and translation != full_transcript:
            full_transcript += "\n\n[Translation]:\n" + translation
            
        if vid not in master_vids:
            master_data.append({
                "video_id": vid,
                "title": "", # Will need enrichment later if needed
                "description": "",
                "transcript": full_transcript
            })
            new_count += 1
            master_vids.add(vid)
        else:
            # Update existing if transcript was empty
            for m_item in master_data:
                if m_item["video_id"] == vid:
                    if not m_item.get("transcript"):
                        m_item["transcript"] = full_transcript
                        new_count += 1
                    break

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(master_data, f, indent=2, ensure_ascii=False)
        
    print(f"Successfully merged {new_count} transcripts.")
    print(f"Total items in {OUTPUT_FILE}: {len(master_data)}")

if __name__ == "__main__":
    main()
