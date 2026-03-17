import csv
import json
import os

INPUT_CSV = "scraped_videos_fast_comments_top_50MB.csv"
OUTPUT_JSON = "scraped_videos_fast_comments_top_50MB.json"

def main():
    if not os.path.exists(INPUT_CSV):
        print(f"Error: {INPUT_CSV} not found.")
        return

    print(f"Reading {INPUT_CSV}...")
    
    data = []
    
    with open(INPUT_CSV, 'r', encoding='utf-8', errors='replace') as f:
        reader = csv.DictReader(f)
        for row in reader:
            data.append(row)
            
    print(f"Read {len(data)} rows.")
    print(f"Writing to {OUTPUT_JSON}...")
    
    with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        
    print("Done.")

if __name__ == "__main__":
    main()
