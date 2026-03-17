
import json
import os
import re

# Configuration
MASTER_FILE = 'Clean_Emma_Transcriber/emma_1096_complete.json'
OTHER_TRANSCRIPTS_FILE = 'other transcripts.json'
NEW_TRANSCRIPTS_DIR = 'got this new 6'
OUTPUT_FILE = 'emma_1166_complete.json'

# Fixed Mapping for got this new 6 (as discovered)
NEW_MAPPING = {
    '1.txt': '7eusuluLLgo',
    '2.txt': 'BAUZ1mrM6ug',
    '3.txt': 'GkZmQzKPK7c',
    '4.txt': 'ZqBACaSKf3M',
    '5.txt': 'aTQMXjPXtY0',
    '6.txt': 'zq-LDA2Ia_Q'
}

def clean_other_transcripts(filepath):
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
    print(f"Loading master data from {MASTER_FILE}...")
    with open(MASTER_FILE, 'r', encoding='utf-8') as f:
        master_data = json.load(f)
    print(f"Loaded {len(master_data)} items.")

    # 1. Process other transcripts.json
    print(f"Processing {OTHER_TRANSCRIPTS_FILE}...")
    other_items = clean_other_transcripts(OTHER_TRANSCRIPTS_FILE)
    print(f"Extracted {len(other_items)} unique transcripts.")

    id_to_transcript = {}

    for item in other_items:
        vid = os.path.splitext(item.get("Name", ""))[0]
        if not vid: continue
        
        full_transcript = item.get("Transcript", "")
        translation = item.get("Translation", "")
        if translation and translation != full_transcript:
            full_transcript += "\n\n[Translation]:\n" + translation
        
        id_to_transcript[vid] = full_transcript

    # 2. Process got this new 6
    print(f"Processing {NEW_TRANSCRIPTS_DIR}...")
    for filename, vid in NEW_MAPPING.items():
        file_path = os.path.join(NEW_TRANSCRIPTS_DIR, filename)
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                try:
                    data = json.load(f)
                    for trans in data.get("transcriptions", []):
                        text = trans.get("transcript", "")
                        if vid not in id_to_transcript:
                            id_to_transcript[vid] = text
                        else:
                            # If overlapping, just append or prefer new?
                            # For now, let's just use the new one if the old one was empty
                            if not id_to_transcript[vid]:
                                id_to_transcript[vid] = text
                except:
                    print(f"Error reading {file_path}")

    # 3. Merge into Master
    updated_count = 0
    skipped_count = 0
    not_found_count = 0
    not_found_ids = []
    
    master_lookup = {item["video_id"]: item for item in master_data}
    
    for vid, trans in id_to_transcript.items():
        if vid in master_lookup:
            item = master_lookup[vid]
            current_transcript = item.get("transcript", "").strip()
            # Relaxed check
            if not current_transcript or current_transcript == "44 44" or current_transcript == "44" or current_transcript.endswith(" 44 44"):
                item["transcript"] = trans
                updated_count += 1
            else:
                skipped_count += 1
        else:
            not_found_count += 1
            not_found_ids.append(vid)

    # 4. Save
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(master_data, f, indent=2, ensure_ascii=False)

    print(f"Final results:")
    print(f" - Total transcripts from sources: {len(id_to_transcript)}")
    print(f" - Successfully updated in master: {updated_count}")
    print(f" - Skipped (already had content): {skipped_count}")
    print(f" - Not found in master file: {not_found_count}")
    if not_found_ids:
        print(f" - Not found IDs: {not_found_ids}")
    print(f" - Output file: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
