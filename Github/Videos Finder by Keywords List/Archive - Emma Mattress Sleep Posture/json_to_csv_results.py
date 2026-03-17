import json
import csv
import sys

input_file = 'OutptforSleepAndPosture.json'
output_file = 'sleep_content_opportunities.csv'

try:
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
except Exception as e:
    print(f"Error reading JSON: {e}")
    sys.exit(1)

videos = data.get('top_videos', [])
print(f"Found {len(videos)} videos in JSON.")

# Define CSV columns
headers = [
    'rank', 'video_title', 'video_link', 'views', 'duration', 
    'relevance_score', 'content_category', 'reason_selected'
]

# Helper to normalize keys
def get_val(v, key):
    # Try snake_case
    val = v.get(key)
    if val is not None:
        return val
    
    # Try Title Case maps
    key_map = {
        'video_title': 'Video Title',
        'video_link': 'Video Link',
        'views': 'Views',
        'duration': 'Duration'
    }
    
    if key in key_map:
        val = v.get(key_map[key])
        if val is not None:
            return val
            
    return ""

with open(output_file, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=headers)
    writer.writeheader()
    
    for v in videos:
        row = {
            'rank': v.get('rank', ''),
            'video_title': get_val(v, 'video_title'),
            'video_link': get_val(v, 'video_link'),
            'views': get_val(v, 'views'),
            'duration': get_val(v, 'duration'),
            'relevance_score': v.get('relevance_score', ''),
            'content_category': v.get('content_category', ''),
            'reason_selected': v.get('reason_selected', '')
        }
        writer.writerow(row)

print(f"✅ Successfully converted {len(videos)} videos to {output_file}")
