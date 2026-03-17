import json
import os

INPUT_FILE = "sleep_comments_opportunities.jsonl"
OUTPUT_FILE = "sleep_comments_simple.json"

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found.")
        return

    simple_comments = []
    print(f"Reading {INPUT_FILE}...")
    
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        for line in f:
            try:
                data = json.loads(line)
                simple_comments.append({
                    "video_id": data.get("video_id"),
                    "comment": data.get("text")
                })
            except json.JSONDecodeError:
                continue

    print(f"extracted {len(simple_comments)} comments.")
    
    print(f"Writing to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(simple_comments, f, indent=4, ensure_ascii=False)
        
    print("Done.")

if __name__ == "__main__":
    main()
