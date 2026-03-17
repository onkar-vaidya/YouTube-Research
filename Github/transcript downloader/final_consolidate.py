
import json
import os
import re

# Configuration
MASTER_FILE = 'emma_1166_complete.json'
BATCH_89_DIR = 'outpt for the 89 transcripts'
batch_70_FILE = 'other transcripts.json'
OUTPUT_FILE = 'emma_1166_final_consolidated.json'

def clean_id(s):
    if not s: return ""
    # Extract the first 11-char alphanumeric sequence if possible
    # Some IDs in the 89-batch look like "10IQVSID8hours" or a bit mangled.
    # We'll try to keep them as is first, then maybe strip if they don't match.
    return str(s).strip()

def robust_load_json(filepath):
    """Parses a file that might contain multiple JSON blocks or messy text."""
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            
        final_list = []
        
        # 1. Look for "transcriptions": [...] pattern (Source A)
        trans_matches = re.findall(r'"transcriptions":\s*(\[.*?\])', content, re.DOTALL)
        for m in trans_matches:
            try:
                data = json.loads(m)
                if isinstance(data, list):
                    final_list.extend(data)
            except: continue
            
        # 2. Look for top-level arrays [...] (Source B)
        array_matches = re.findall(r'(\[.*?\])', content, re.DOTALL)
        for m in array_matches:
            try:
                data = json.loads(m)
                if isinstance(data, list):
                    # Dedup by content if needed, but for now just extend
                    final_list.extend(data)
            except: continue
            
        # 3. Look for individual objects { "video_id": ..., "transcript": ... }
        obj_matches = re.findall(r'(\{\s*"video_id":.*?"transcript":.*?\})', content, re.DOTALL)
        for m in obj_matches:
            try:
                data = json.loads(m)
                if isinstance(data, dict):
                    final_list.append(data)
            except: continue

        return final_list
    except Exception as e:
        print(f"Error reading {filepath}: {e}")
        return []

def clean_id(s, master_vids_lower):
    if not s: return ""
    s = str(s).strip()
    
    # Check if any 11-char substring matches a master ID
    for i in range(len(s) - 10):
        sub = s[i:i+11]
        if sub.lower() in master_vids_lower:
            return master_vids_lower[sub.lower()]
            
    # Try even shorter if we suspect truncation (dangerous, but let's stick to 11 for now)
    return s

def main():
    # Load Master First to get IDs for matching
    if not os.path.exists(MASTER_FILE):
        print(f"Error: Master file {MASTER_FILE} not found.")
        return

    with open(MASTER_FILE, 'r', encoding='utf-8') as f:
        master_data = json.load(f)

    master_vids = {item["video_id"]: i for i, item in enumerate(master_data)}
    master_vids_lower = {vid.lower(): vid for vid in master_vids}

    transcripts_map = {} # video_id -> transcript text

    # 1. Process 89-batch (Source A)
    print(f"Processing directory: {BATCH_89_DIR}")
    if os.path.exists(BATCH_89_DIR):
        for filename in sorted(os.listdir(BATCH_89_DIR)):
            if filename.endswith(".txt"):
                filepath = os.path.join(BATCH_89_DIR, filename)
                items = robust_load_json(filepath)
                for item in items:
                    vid_raw = item.get("video_id")
                    if not vid_raw: continue
                    vid = clean_id(vid_raw, master_vids_lower)
                    trans = item.get("transcript")
                    if vid and trans:
                        transcripts_map[vid] = trans
    print(f"Total unique transcripts in map after Source A: {len(transcripts_map)}")

    # 2. Process 70-batch (Source B)
    print(f"Processing file: {batch_70_FILE}")
    if os.path.exists(batch_70_FILE):
        items = robust_load_json(batch_70_FILE)
        for item in items:
            name = item.get("Name", "")
            # vid from Name (e.g. vid.m4a or vid.mp4)
            vid_raw = re.sub(r'\.(m4a|mp4|wav|txt)$', '', name).strip()
            if not vid_raw:
                # Maybe it's directly in video_id?
                vid_raw = item.get("video_id", "")
                
            if not vid_raw: continue
            
            vid = clean_id(vid_raw, master_vids_lower)
            trans = item.get("Transcript") or item.get("transcript")
            if vid and trans:
                # Don't overwrite Source A if already present
                if vid not in transcripts_map:
                    transcripts_map[vid] = trans

    print(f"Total unique transcripts in map after Source B: {len(transcripts_map)}")

    # 3. Merge into Master
    updated_ids = []
    skipped_ids = [] # Already have a transcript
    missing_ids = [] # Not in master
    
    for vid, trans in transcripts_map.items():
        if not trans or trans.strip() == "44 44" or trans.strip() == "":
            continue
            
        # The clean_id already returns the correct cased ID from master if matched
        if vid in master_vids:
            idx = master_vids[vid]
            current_trans = master_data[idx].get("transcript", "").strip()
            
            # Update if empty, placeholder, or marked for redo
            if not current_trans or current_trans == "44 44" or " 44 44" in current_trans:
                master_data[idx]["transcript"] = trans
                updated_ids.append(vid)
            else:
                skipped_ids.append(vid)
        else:
            missing_ids.append(vid)

    # 4. Save and Report
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(master_data, f, indent=2, ensure_ascii=False)

    print(f"\nFinal Merge Results:")
    print(f" - Successfully updated in master: {len(updated_ids)}")
    print(f" - Already had transcript (skipped): {len(skipped_ids)}")
    print(f" - IDs not found in master: {len(missing_ids)}")
    if missing_ids:
        print(f"   Sample missing IDs: {sorted(list(set(missing_ids)))[:15]}")
    print(f" - Output file created: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()

if __name__ == "__main__":
    main()
