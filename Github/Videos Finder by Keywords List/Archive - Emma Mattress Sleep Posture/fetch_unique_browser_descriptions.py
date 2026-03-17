#!/usr/bin/env python3
"""
Fetch FULL descriptions for unique videos from Browser Scraper results.
Input: emma_rankings_browser_FINAL.json
Output: emma_unique_browser_videos_full.json
"""

import json
import requests
import time
from datetime import datetime

# API KEYS (Rotated)
API_KEYS = [
    "AIzaSyALFo-nmWGq_ddLwzwvhgM98nxvaWVygVg",
    "AIzaSyCVCOsCFbZXetUfJvLA6kYS0aZmineTH9w",
    "AIzaSyBpS1vmjPSM1jsy-aLLjaCEvKxYngzuzUQ",
    "AIzaSyCM2W7G5qDl1zuiYy-cBPnPfJjcGBg6OCw",
    "AIzaSyDfofpgC3-QNricm7uW5DIygv-aZeSDI4o"
]

INPUT_FILE = 'emma_rankings_browser_FINAL.json'
OUTPUT_FILE = 'emma_unique_browser_videos_full.json'
BATCH_SIZE = 50

current_key_index = 0

def get_current_api_key():
    return API_KEYS[current_key_index % len(API_KEYS)]

def rotate_api_key():
    global current_key_index
    current_key_index += 1
    print(f"  🔄 Rotating to API key #{current_key_index % len(API_KEYS) + 1}")

def fetch_batch_details(video_ids):
    if not video_ids: return {}
    
    ids_str = ','.join(video_ids[:50])
    api_key = get_current_api_key()
    url = f"https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics,contentDetails&id={ids_str}&key={api_key}"
    
    try:
        response = requests.get(url, timeout=30)
        
        if response.status_code == 403:
            print(f"  ⚠️  Quota exceeded for key #{current_key_index+1}")
            rotate_api_key()
            return fetch_batch_details(video_ids) # Retry
            
        if response.status_code == 200:
            data = response.json()
            results = {}
            if 'items' in data:
                for item in data['items']:
                    vid = item['id']
                    snippet = item.get('snippet', {})
                    stats = item.get('statistics', {})
                    content = item.get('contentDetails', {})
                    
                    results[vid] = {
                        'description': snippet.get('description', ''),
                        'publishedAt': snippet.get('publishedAt', ''),
                        'viewCount': int(stats.get('viewCount', 0)),
                        'likeCount': int(stats.get('likeCount', 0)),
                        'commentCount': int(stats.get('commentCount', 0)),
                        'duration_iso': content.get('duration', '')
                    }
            return results
    except Exception as e:
        print(f"  ❌ Error: {e}")
        
    return {}

def main():
    print("="*60)
    print("🚀 Fetching Full Descriptions for Unique Browser Videos")
    print("="*60)
    
    # 1. Load Data
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            raw_data = json.load(f)
    except FileNotFoundError:
        print("❌ Input file not found."); return

    print(f"📖 Loaded {len(raw_data)} items from {INPUT_FILE}")

    # 2. Deduplicate
    unique_map = {}
    for item in raw_data:
        vid = item.get('video_id')
        if vid and vid not in unique_map:
            unique_map[vid] = item.copy() # Keep first occurrence
    
    unique_videos = list(unique_map.values())
    print(f"🔍 Found {len(unique_videos)} unique videos.")
    
    # 3. Fetch in Batches
    print(f"\n📡 Fetching details from API (Batch size: {BATCH_SIZE})...")
    
    total = len(unique_videos)
    processed = 0
    quota_used = 0
    
    for i in range(0, total, BATCH_SIZE):
        batch = unique_videos[i : i + BATCH_SIZE]
        batch_ids = [v['video_id'] for v in batch]
        
        details = fetch_batch_details(batch_ids)
        quota_used += 1
        
        # Merge details
        for video in batch:
            vid = video['video_id']
            if vid in details:
                # Update with full API data
                video.update(details[vid])
                video['api_enriched'] = True
            else:
                video['api_enriched'] = False
        
        processed += len(batch)
        print(f"   Batch {i//BATCH_SIZE + 1}: {processed}/{total} videos processed.")
        time.sleep(0.1)
        
    # 4. Save
    print("\n" + "="*60)
    print(f"💾 Saving to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(unique_videos, f, indent=2, ensure_ascii=False)
        
    print(f"✅ Done! Full descriptions fetched for {len(unique_videos)} unique videos.")

if __name__ == "__main__":
    main()
