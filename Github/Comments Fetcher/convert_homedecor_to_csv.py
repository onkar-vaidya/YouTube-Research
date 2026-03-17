import json
import csv

INPUT_JSON = "homedecor_comments_grouped.json"
OUTPUT_CSV = "homedecor_comments.csv"

def main():
    print(f"Reading {INPUT_JSON}...")
    with open(INPUT_JSON, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print(f"Found {len(data)} videos")
    
    # Prepare CSV
    headers = ['video_id', 'video_link', 'title', 'search_query', 'comment_count', 'comments']
    
    print(f"Writing to {OUTPUT_CSV}...")
    with open(OUTPUT_CSV, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        
        for video in data:
            # Join all comments with newline separator
            comments_text = '\n'.join(video.get('comments', []))
            
            row = {
                'video_id': video.get('video_id', ''),
                'video_link': video.get('video_link', ''),
                'title': video.get('title', ''),
                'search_query': video.get('search_query', ''),
                'comment_count': len(video.get('comments', [])),
                'comments': comments_text
            }
            writer.writerow(row)
    
    print(f"Done! Created {OUTPUT_CSV} with {len(data)} videos")

if __name__ == "__main__":
    main()
