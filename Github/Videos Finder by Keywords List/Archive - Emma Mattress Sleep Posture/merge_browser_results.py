import json

# Files
FILE_OLD = 'emma_rankings_browser_FULL_49k.json' # 49k items
FILE_NEW = 'emma_rankings_browser_raw.json'      # 2k items (first 14 keywords)
OUTPUT = 'emma_rankings_browser_FINAL.json'

def load_json(path):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"⚠️ File not found: {path}")
        return []

print("🔄 Loading data...")
data_old = load_json(FILE_OLD)
data_new = load_json(FILE_NEW)

print(f"   Old data: {len(data_old)} items")
print(f"   New data: {len(data_new)} items")

# Merge strategies:
# We want to KEEP the new data for the first 14 keywords (because it has higher count)
# And KEEP the old data for the REST of the keywords.

# 1. Identify keywords in new data
new_keywords = set(item['keyword'] for item in data_new)
print(f"   New data covers {len(new_keywords)} keywords.")

# 2. Filter old data to EXCLUDE these keywords (so we don't have duplicates or mixed low/high counts)
data_old_filtered = [item for item in data_old if item['keyword'] not in new_keywords]
print(f"   Old data after removing overlapping keywords: {len(data_old_filtered)} items")

# 3. Combine
combined = data_new + data_old_filtered

# 4. Global Deduplication by Video ID (just in case same video appears in different keywords)
# Actually, for "Rankings", we usually want to keep the entry for each keyword even if video is same.
# But if the user wants a unique video list, that's different.
# "make one json with all the data inside url and other thing of the videos"
# implies preserving the scraping results.
# Let's count unique videos just for stats.
unique_ids = set(item['video_id'] for item in combined if 'video_id' in item)

print(f"✅ Merged Total: {len(combined)} items")
print(f"📊 Unique Videos: {len(unique_ids)}")

# Save
with open(OUTPUT, 'w', encoding='utf-8') as f:
    json.dump(combined, f, indent=2, ensure_ascii=False)

print(f"💾 Saved to: {OUTPUT}")
