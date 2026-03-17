import json
import os
from collections import defaultdict

INPUT_FILE = "sleep_comments_opportunities.jsonl"
OUTPUT_FILE = "sleep_comments_grouped.json"

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found.")
        return

    # Dictionary to store comments grouped by video_id
    video_comments = defaultdict(list)
    
    print(f"Reading {INPUT_FILE}...")
    count = 0
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        for line in f:
            try:
                data = json.loads(line)
                vid = data.get("video_id")
                comment_text = data.get("text")
                
                if vid and comment_text:
                    video_comments[vid].append(comment_text)
                    count += 1
            except json.JSONDecodeError:
                continue

    print(f"Processed {count} comments across {len(video_comments)} videos.")
    
    # Convert to desired list format
    # [ {"video_id": "...", "comments": ["...", "..."]}, ... ]
    output_data = []
    for vid, comments in video_comments.items():
        output_data.append({
            "video_id": vid,
            "comments": comments
        })
        
    print(f"Writing to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=4, ensure_ascii=False)
        
    print("Done.")

if __name__ == "__main__":
    main()
