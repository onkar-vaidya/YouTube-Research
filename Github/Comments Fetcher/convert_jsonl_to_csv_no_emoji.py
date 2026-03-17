import csv
import json
import os
import re

INPUT_FILE = "comments_from_txt.jsonl"
OUTPUT_FILE = "comments_from_txt_no_emoji.csv"

def remove_emojis(text):
    if not text:
        return ""
    # Remove generic supplementary plane characters (covers most modern emojis)
    text = re.sub(r'[\U00010000-\U0010ffff]', '', text)
    # Remove specific BMP emoji ranges (optional, but covers older ones)
    # Dingbats, Emoticons, Misc Symbols (caution: might target some math symbols)
    # For now, relying on Supplementary plane + a few common blocks if needed.
    # The user example \ud83e... is in supplementary.
    return text

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found.")
        return

    print(f"Converting {INPUT_FILE} to {OUTPUT_FILE} (removing emojis)...")
    
    count = 0
    skipped = 0
    
    with open(INPUT_FILE, "r", encoding="utf-8") as fin, \
         open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as fout:
        
        headers = ["video_id", "like_count", "text", "reply_count"]
        writer = csv.DictWriter(fout, fieldnames=headers)
        writer.writeheader()

        for line in fin:
            if not line.strip():
                continue
            
            try:
                data = json.loads(line)
                
                original_text = data.get("text", "")
                # Remove emojis
                cleaned_text = remove_emojis(original_text)
                
                # Check if empty after cleaning (and trimming)
                if not cleaned_text.strip():
                    skipped += 1
                    continue
                
                data["text"] = cleaned_text
                
                row = {k: data.get(k) for k in headers}
                writer.writerow(row)
                count += 1
            except json.JSONDecodeError as e:
                print(f"Skipping invalid JSON line: {e}")
            except Exception as e:
                print(f"Error processing line: {e}")

    print(f"Done. Converted {count} comments to {OUTPUT_FILE}. Skipped {skipped} emoji-only/empty comments.")

if __name__ == "__main__":
    main()
