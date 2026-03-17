
import os
import json
import csv
import math
import re
import difflib

TRANSCRIPTS_DIR = "outpt for the 89 transcripts"
MASTER_CSV = "aade9f3f-50ea-48b3-b716-8df654691ecd"
OUTPUT_CSV = "emma_89_transcripts_final.csv"
AUDIO_DIR = "Forced_Audio_Files_User"

def get_original_ids():
    files = [f for f in os.listdir(AUDIO_DIR) if f.endswith('.m4a') or f.endswith('.mp3')]
    files.sort()
    ids = [os.path.splitext(f)[0] for f in files]
    return ids

def get_batch_ids(all_ids, batch_num):
    total_files = len(all_ids)
    num_batches = 10
    batch_size = math.ceil(total_files / num_batches)
    start_idx = (batch_num - 1) * batch_size
    end_idx = min(batch_num * batch_size, total_files)
    return all_ids[start_idx:end_idx]

def clean_id(s):
    return re.sub(r'[^A-Z0-9]', '', str(s).upper())

def fuzzy_match(transcribed_id, candidate_ids):
    cleaned_transcribed = clean_id(transcribed_id)
    if not cleaned_transcribed: return None
    best_match = None
    highest_ratio = 0
    
    for cid in candidate_ids:
        cleaned_cid = clean_id(cid)
        ratio = difflib.SequenceMatcher(None, cleaned_transcribed, cleaned_cid).ratio()
        if ratio > highest_ratio:
            highest_ratio = ratio
            best_match = cid
            
    if highest_ratio > 0.4: # Lower threshold, we use batches to narrow it down anyway
        return best_match
    return None

def split_text(text, limit=5000):
    if not text:
        return [""]
    text = str(text)
    return [text[i:i+limit] for i in range(0, len(text), limit)]

def main():
    original_ids = get_original_ids()
    transcripts = {} # original_id -> text
    
    # Track used IDs across all batches? No, let's keep it per-file first
    used_ids = set()

    # Process the 10 files
    for i in range(1, 11):
        file_path = os.path.join(TRANSCRIPTS_DIR, f"{i}.txt")
        if not os.path.exists(file_path):
            continue
            
        current_candidates = list(get_batch_ids(original_ids, i))
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if not content: continue
                data = json.loads(content)
                
                for item in data.get("transcriptions", []):
                    transcribed_id = item.get("video_id", "")
                    text = item.get("transcript", "")
                    
                    # 1. Try matching within batch among unused candidates
                    match = fuzzy_match(transcribed_id, [c for c in current_candidates if c not in used_ids])
                    if match:
                        transcripts[match] = text
                        used_ids.add(match)
                    else:
                        # 2. Try global matching among unused
                        global_match = fuzzy_match(transcribed_id, [c for c in original_ids if c not in used_ids])
                        if global_match:
                            transcripts[global_match] = text
                            used_ids.add(global_match)
                        else:
                            print(f"Warning: Discovered '{transcribed_id}' in batch {i} but failed to map to any unused ID.")
                            
        except Exception as e:
            print(f"Error reading {file_path}: {e}")

    print(f"Total transcripts matched: {len(transcripts)} / {len(original_ids)}")

    # Prepare for CSV output
    with open(MASTER_CSV, 'r', encoding='utf-8') as f:
        reader = list(csv.reader(f))
    
    if not reader:
        return

    header = reader[0]
    try:
        lang_idx = header.index("Language")
    except ValueError:
        lang_idx = 1
        
    max_splits = 0
    for t in transcripts.values():
        val = str(t)
        splits = math.ceil(len(val) / 5000) if val else 1
        if splits > max_splits: max_splits = splits
    
    print(f"Max splits required: {max_splits}")
    
    new_cols = [f"Transcript {j+1}" for j in range(max_splits)]
    new_header = header[:lang_idx+1] + new_cols + header[lang_idx+1:]
    
    output_rows = [new_header]
    matched_count = 0
    
    for row in reader[1:]:
        if not row: continue
        
        # Consistent ID extraction
        video_id = ""
        if len(row) > 7 and row[7].strip():
            video_id = row[7].strip()
        elif row[0].strip():
            match_vid = re.search(r'v=([a-zA-Z0-9_-]{11})', row[0].strip())
            if match_vid:
                video_id = match_vid.group(1)
        
        splits = [""] * max_splits
        if video_id in transcripts:
            matched_count += 1
            t_splits = split_text(transcripts[video_id])
            for j in range(len(t_splits)):
                if j < max_splits:
                    splits[j] = t_splits[j]
        
        new_row = row[:lang_idx+1] + splits + row[lang_idx+1:]
        output_rows.append(new_row)

    with open(OUTPUT_CSV, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerows(output_rows)

    print(f"Final CSV written: {OUTPUT_CSV}")
    print(f"Matched in CSV: {matched_count} rows")

    # Final report of missing
    missing = [aid for aid in original_ids if aid not in transcripts]
    if missing:
        print("\nVideos Still Missing Transcripts (Not found in AI Studio output):")
        for m in missing:
            print(f" - {m}")

if __name__ == "__main__":
    main()
