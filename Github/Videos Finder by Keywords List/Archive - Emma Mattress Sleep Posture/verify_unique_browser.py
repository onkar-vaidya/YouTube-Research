import json

FILE = 'emma_unique_browser_videos_clean.json'

print(f"📖 Reading {FILE}...")
with open(FILE, 'r', encoding='utf-8') as f:
    data = json.load(f)

total_count = len(data)
unique_ids = set()
duplicates = []

for item in data:
    vid = item.get('video_id')
    if vid in unique_ids:
        duplicates.append(vid)
    else:
        unique_ids.add(vid)

print("-" * 40)
print(f"Total Rows:     {total_count}")
print(f"Unique IDs:     {len(unique_ids)}")
print(f"Duplicates:     {len(duplicates)}")
print("-" * 40)

if len(duplicates) == 0:
    print("✅ CONFIRMED: All videos are unique.")
else:
    print(f"⚠️ FOUND {len(duplicates)} DUPLICATES!")
    print(duplicates[:10])
