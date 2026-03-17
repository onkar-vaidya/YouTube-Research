import csv
import json
import os

INPUT_FILE = "comments_from_txt.jsonl"
OUTPUT_FILE = "comments_from_txt.csv"

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found.")
        return

    print(f"Converting {INPUT_FILE} to {OUTPUT_FILE}...")
    
    count = 0
    with open(INPUT_FILE, "r", encoding="utf-8") as fin, \
         open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as fout:
        
        # Define headers based on the JSON structure
        headers = ["video_id", "comment_id", "parent_id", "author", "text", "like_count", "published_at", "reply_count"]
        writer = csv.DictWriter(fout, fieldnames=headers)
        writer.writeheader()

        for line in fin:
            if not line.strip():
                continue
            
            try:
                data = json.loads(line)
                # json.loads automatically handles "\ud83e..." -> "🤦‍♂️"
                
                # Filter/Order dictionary to match headers
                row = {k: data.get(k) for k in headers}
                writer.writerow(row)
                count += 1
            except json.JSONDecodeError as e:
                print(f"Skipping invalid JSON line: {e}")
            except Exception as e:
                print(f"Error processing line: {e}")

    print(f"Done. Converted {count} comments to {OUTPUT_FILE}.")

if __name__ == "__main__":
    main()
