import csv
import json

input_csv = 'sleep_posture_all_videos.csv'
output_json = 'sleep_posture_all_videos.json'

videos = []

try:
    with open(input_csv, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Clean up views to be integer
            try:
                row['Views'] = int(float(row['Views']))
            except:
                row['Views'] = 0
            videos.append(row)
except Exception as e:
    print(f"Error reading CSV: {e}")

# Deduplicate for the count (by Video Link)
unique_links = set()
unique_videos = []
for v in videos:
    link = v.get('Video Link')
    if link and link not in unique_links:
        unique_links.add(link)
        unique_videos.append(v)

data = {
    "summary": {
        "total_rows_in_csv": len(videos),
        "unique_videos_count": len(unique_videos)
    },
    "videos": unique_videos
}

with open(output_json, 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2)

print(f"✅ Converted {input_csv} to {output_json}")
print(f"Total Rows: {len(videos)}")
print(f"Unique Videos: {len(unique_videos)}")
