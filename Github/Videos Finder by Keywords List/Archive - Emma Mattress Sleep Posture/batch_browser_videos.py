import json
import math
import os
import csv

INPUT_FILE = 'emma_unique_browser_videos_clean.json'
BATCH_COUNT = 4

def get_word_count(text):
    if not text:
        return 0
    return len(text.split())

print(f"📖 Reading {INPUT_FILE}...")
with open(INPUT_FILE, 'r', encoding='utf-8') as f:
    data = json.load(f)

# Calculate weight for each item
weighted_items = []
total_weight = 0
filtered_count = 0

for item in data:
    title = item.get('title', '')
    desc = item.get('description', '')
    

    title_words = get_word_count(title)
    desc_words = get_word_count(desc)
    weight = title_words + desc_words

    # FILTER: Keep only if "emma" is in title or description (case-insensitive)
    if 'emma' not in title.lower() and 'emma' not in desc.lower():
        continue
    
    # Store minimal info needed for batches + weight
    weighted_items.append({
        'item': item,
        'weight': weight
    })
    total_weight += weight

print(f"📊 Total items in batches: {len(weighted_items)}")

target_weight = total_weight / BATCH_COUNT
print(f"📊 Total items: {len(data)}")
print(f"⚖️  Total word count (weight): {total_weight}")
print(f"🎯 Target weight per batch: {target_weight:.0f}")

# Distribure into batches
batches = [[] for _ in range(BATCH_COUNT)]
batch_weights = [0] * BATCH_COUNT
current_batch = 0

for w_item in weighted_items:
    item = w_item['item']
    weight = w_item['weight']
    
    # Add to current batch
    batches[current_batch].append(item)
    batch_weights[current_batch] += weight
    
    # Check if current batch is full (but don't overflow last batch)
    if current_batch < BATCH_COUNT - 1 and batch_weights[current_batch] >= target_weight:
        current_batch += 1

print(f"\n💾 Saving {BATCH_COUNT} batches (JSON):")

import os
OUTPUT_DIR = "Emma videos for colabe"
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

for i, batch in enumerate(batches):
    filename = os.path.join(OUTPUT_DIR, f"emma_browser_batch_{i+1}.json")
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(batch, f, indent=2, ensure_ascii=False)
        
    print(f"  - {filename}: {len(batch)} videos ({batch_weights[i]} words)")

print("\n✅ Done!")
