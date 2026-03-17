import csv
import json
import re
import os

INPUT_FILE = "Videos - Comments.tsv"
OUTPUT_FILE = "Videos - Comments.json"

def parse_comment(comment_str):
    # Regex to match "Comment text (likes: N)"
    # We assume the comment text does not contain the exact sequence " (likes: N)" at the end often,
    # but the script generation logic appended it at the end.
    match = re.match(r'^(.*) \(likes: (\d+)\)$', comment_str)
    if match:
        return {
            "text": match.group(1).strip(),
            "likes": int(match.group(2))
        }
    return {
        "text": comment_str,
        "likes": 0
    }

def convert():
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found.")
        return

    data = []
    
    print(f"Reading {INPUT_FILE}...")
    with open(INPUT_FILE, 'r', encoding='utf-8', errors='replace') as f:
        reader = csv.DictReader(f, delimiter='\t')
        
        for row in reader:
            # Map keys
            item = {
                "search_query": row.get("Search Query", ""),
                "video_link": row.get("Video Link", ""),
                "title": row.get("Title", ""),
                "keywords": [k.strip() for k in row.get("Keywords", "").split(",") if k.strip()],
                "comment_count": 0,
                "comments": []
            }
            
            # Parse Comment Count
            try:
                item["comment_count"] = int(row.get("Comment Count", 0))
            except ValueError:
                item["comment_count"] = 0
            
            # Parse Comments
            raw_comments = row.get("Comments", "")  
            # The comments are separated by '\n' in the script that generated them (likely),
            # but usually CSV/TSV readers preserve newlines inside fields.
            # Let's split by newline.
            if raw_comments:
                comment_lines = raw_comments.split('\n')
                for line in comment_lines:
                    if line.strip():
                        parsed = parse_comment(line.strip())
                        item["comments"].append(parsed)
            
            data.append(item)
            
    print(f"Read {len(data)} rows.")
    print(f"Writing to {OUTPUT_FILE}...")
    
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
        
    print("Done.")

if __name__ == "__main__":
    convert()
