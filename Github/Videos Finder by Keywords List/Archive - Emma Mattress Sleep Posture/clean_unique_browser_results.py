import json

INPUT_FILE = 'emma_unique_browser_videos_full.json'
OUTPUT_FILE = 'emma_unique_browser_videos_clean.json'

# Fields to KEEP
# "views comments and video id title description and duration and channel name things you think is imp"
KEEP_FIELDS = [
    'video_id',
    'title',
    # 'url',         <-- Removed
    'description',
    'viewCount',
    'likeCount',
    # 'commentCount',
    'duration_iso',
    'type',  # video or short
    # 'publishedAt', <-- Removed
    # 'channel',
    # 'keyword',     <-- Removed
    # 'rank'         <-- Removed
]

def format_duration(iso_duration):
    # Basic ISO 8601 parser (PT1M30S -> 01:30)
    if not iso_duration.startswith('PT'):
        return iso_duration
    
    time_str = iso_duration[2:]
    h = 0
    m = 0
    s = 0
    
    if 'H' in time_str:
        h_str, time_str = time_str.split('H')
        h = int(h_str)
    if 'M' in time_str:
        m_str, time_str = time_str.split('M')
        m = int(m_str)
    if 'S' in time_str:
        s_str = time_str.split('S')[0]
        s = int(s_str)
        
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    else:
        return f"{m}:{s:02d}"

print(f"📖 Reading {INPUT_FILE}...")
with open(INPUT_FILE, 'r', encoding='utf-8') as f:
    data = json.load(f)

cleaned_data = []
for item in data:
    clean_item = {}
    
    # 1. Essential fields
    for field in KEEP_FIELDS:
        if field in item:
            clean_item[field] = item[field]
            
    # 2. Rename/Format for clarity
    if 'viewCount' in clean_item:
        clean_item['views'] = clean_item.pop('viewCount')
    if 'likeCount' in clean_item:
        clean_item['likes'] = clean_item.pop('likeCount')
    if 'commentCount' in clean_item:
        clean_item['comments'] = clean_item.pop('commentCount')
    if 'duration_iso' in clean_item:
        clean_item['duration'] = format_duration(clean_item.pop('duration_iso'))
        

        
    cleaned_data.append(clean_item)

print(f"🧹 Cleaned {len(cleaned_data)} items.")
print(f"💾 Saving to {OUTPUT_FILE}...")

with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
    json.dump(cleaned_data, f, indent=2, ensure_ascii=False)

print("✅ Done!")
