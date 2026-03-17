
import json
import re

# Configuration
MASTER_FILE = 'emma_1166_complete.json'
TRANSCRIPT_FILES = [
    'new_batch_transcripts.json',
    'home_decor_transcripts.json',
    'sleep_transcripts_batch_final.json'
]
LINKS_FILE = 'left_ones_final.txt'
OUTPUT_FILE = 'emma_1166_final_v1.json'

def get_video_id(url):
    match = re.search(r"v=([a-zA-Z0-9_-]{11})", url)
    if match:
        return match.group(1)
    return None

def main():
    # 1. Load target IDs from left_ones_final.txt
    print(f"Loading IDs from {LINKS_FILE}...")
    target_ids = []
    with open(LINKS_FILE, 'r') as f:
        for line in f:
            vid = get_video_id(line.strip())
            if vid:
                target_ids.append(vid)
    print(f"Found {len(target_ids)} target IDs.")

    # 2. Gather transcripts from all source files
    all_new_transcripts = {}
    for filename in TRANSCRIPT_FILES:
        print(f"Loading transcripts from {filename}...")
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
                for item in data:
                    vid = item.get("video_id")
                    trans = item.get("transcript")
                    if vid and trans and trans != "44 44":
                        all_new_transcripts[vid] = trans
        except Exception as e:
            print(f"Error reading {filename}: {e}")

    print(f"Total unique transcripts gathered: {len(all_new_transcripts)}")
    print(f"Sample source IDs: {list(all_new_transcripts.keys())[:10]}")
    print(f"Sample target IDs: {target_ids[:10]}")

    # 3. Update Master File
    print(f"Loading master file {MASTER_FILE}...")
    with open(MASTER_FILE, 'r', encoding='utf-8') as f:
        master_data = json.load(f)

    updated_count = 0
    matched_target_count = 0
    
    target_id_set = set(target_ids)
    
    source_ids_found = 0
    for vid in all_new_transcripts:
        if vid in target_id_set:
            source_ids_found += 1
    print(f"Source IDs present in target set: {source_ids_found}")
    
    for item in master_data:
        vid = item["video_id"]
        if vid in all_new_transcripts:
            # If it's a target ID or if it currently has a placeholder
            is_target = vid in target_id_set
            current_trans = item.get("transcript", "").strip()
            
            if is_target or not current_trans or current_trans == "44 44" or " 44 44" in current_trans:
                item["transcript"] = all_new_transcripts[vid]
                updated_count += 1
                if is_target:
                    matched_target_count += 1

    # 4. Save
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(master_data, f, indent=2, ensure_ascii=False)

    print(f"Final results:")
    print(f" - Target IDs matched and updated: {matched_target_count} / {len(target_ids)}")
    print(f" - Total entries updated in master: {updated_count}")
    print(f" - Output file: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
