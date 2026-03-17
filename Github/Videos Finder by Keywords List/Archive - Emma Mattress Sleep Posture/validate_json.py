import json
import re
import sys

input_json = 'sleep_posture_all_videos.json'

def validate_youtube_url(url):
    # Basic check for youtube.com/watch?v= or youtu.be/
    pattern = r'^(https?://)?(www\.)?(youtube\.com/watch\?v=|youtu\.be/|youtube\.com/shorts/)[\w-]{11}'
    return re.match(pattern, url) is not None

try:
    with open(input_json, 'r', encoding='utf-8') as f:
        data = json.load(f)
except Exception as e:
    print(f"❌ Critical Error: Invalid JSON file. {e}")
    sys.exit(1)

videos = data.get('videos', [])
total = len(videos)
print(f"Total Videos in JSON: {total}")

missing_links = 0
invalid_links = 0
missing_titles = 0
zero_views = 0

print("\n--- Sampling First 3 Entries ---")
for i, v in enumerate(videos[:3]):
    print(f"[{i+1}] {v.get('Video Title', 'N/A')} | {v.get('Video Link', 'N/A')}")

for v in videos:
    link = v.get('Video Link', '')
    title = v.get('Video Title', '')
    views = v.get('Views', 0)

    if not link:
        missing_links += 1
    elif not validate_youtube_url(link):
        invalid_links += 1
        # Print first few invalid for debugging
        if invalid_links <= 3:
            print(f"⚠️ Invalid Link Detected: {link}")

    if not title:
        missing_titles += 1
    
    if views == 0:
        zero_views += 1

print("\n--- Validation Report ---")
if missing_links == 0 and invalid_links == 0 and missing_titles == 0:
    print("✅ All data links and titles look valid.")
else:
    print(f"❌ Issues Found:")
    print(f"   Missing Links: {missing_links}")
    print(f"   Invalid Links: {invalid_links}")
    print(f"   Missing Titles: {missing_titles}")

print(f"ℹ️ Videos with 0 views parsed (check if expected): {zero_views}")
