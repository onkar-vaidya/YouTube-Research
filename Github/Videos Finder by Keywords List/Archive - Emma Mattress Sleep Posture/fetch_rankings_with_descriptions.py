#!/usr/bin/env python3
"""
Emma Mattress Expanded Rankings Scraper
Fetches top 50 videos for each keyword from emma_mattress_expanded.json with descriptions.
- Preserves rankings and duplicates per user request.
- Uses yt-dlp for fast ranking retrieval.
- Uses YouTube Data API v3 (Batch) for efficient description/likes fetching.
- Outputs final result as JSON.
"""

import json
import time
import random
import os
import sys
import threading
import requests
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

try:
    import pandas as pd
except ImportError:
    print("Error: pandas is not installed. Run: pip install pandas")
    sys.exit(1)

try:
    import yt_dlp
except ImportError:
    print("Error: yt-dlp is not installed. Run: pip install yt-dlp")
    sys.exit(1)

# --- CONFIGURATION ---
INPUT_JSON = 'emma_mattress_expanded.json'
OUTPUT_JSON = 'emma_rankings_expanded_with_descriptions.json'
MAX_RESULTS = 50  # Top 50 videos per keyword
MAX_WORKERS_YTDLP = 10  # Parallel threads for yt-dlp
BATCH_SIZE_API = 50     # Videos per API call (1 unit)

# API KEYS (Rotating)
API_KEYS = [
    "AIzaSyALFo-nmWGq_ddLwzwvhgM98nxvaWVygVg",
    "AIzaSyCVCOsCFbZXetUfJvLA6kYS0aZmineTH9w",
    "AIzaSyBpS1vmjPSM1jsy-aLLjaCEvKxYngzuzUQ",
    "AIzaSyCM2W7G5qDl1zuiYy-cBPnPfJjcGBg6OCw",
    "AIzaSyDfofpgC3-QNricm7uW5DIygv-aZeSDI4o"
]

# Global Data
current_key_index = 0
all_rankings = []  # List of {keyword, rank, info...}
unique_video_metadata = {}  # video_id -> {description, likes, comments}
results_lock = threading.Lock()
key_lock = threading.Lock()
print_lock = threading.Lock()

# Stats
stats = {
    'keywords_done': 0,
    'unique_videos': 0,
    'api_calls': 0,
    'descriptions_fetched': 0
}

def rotate_api_key():
    global current_key_index
    with key_lock:
        current_key_index = (current_key_index + 1) % len(API_KEYS)
        print(f"  🔄 Rotating to API key #{current_key_index + 1}")

def get_api_key():
    return API_KEYS[current_key_index]

def extract_video_id(url):
    if not url: return None
    patterns = [r'(?:v=|be/|embed/|v/)([^&\n?#]+)']
    for p in patterns:
        m = re.search(p, url)
        if m: return m.group(1)
    return url

def scrape_rankings(keyword):
    """Stage 1: Use yt-dlp to get the top 50 rankings."""
    ydl_opts = {
        'quiet': True,
        'extract_flat': True,
        'noplaylist': True,
        'ignoreerrors': True,
        'no_warnings': True,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    }
    
    query = f"ytsearch{MAX_RESULTS}:{keyword}"
    results = []
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(query, download=False)
            if 'entries' in info:
                for idx, entry in enumerate(info['entries']):
                    if not entry: continue
                    video_url = entry.get('url') or entry.get('webpage_url')
                    video_id = extract_video_id(video_url)
                    
                    results.append({
                        'keyword': keyword,
                        'rank': idx + 1,
                        'title': entry.get('title'),
                        'video_id': video_id,
                        'video_url': video_url,
                        'channel': entry.get('uploader') or entry.get('channel'),
                        'views': entry.get('view_count'),
                        'duration': entry.get('duration_string') or entry.get('duration')
                    })
    except Exception as e:
        with print_lock:
            print(f"❌ '{keyword}': Error - {e}")
        return

    with results_lock:
        all_rankings.extend(results)
        stats['keywords_done'] += 1
        if stats['keywords_done'] % 50 == 0:
            print(f"  Processed {stats['keywords_done']} keywords...")

    with print_lock:
        print(f"✅ '{keyword}': {len(results)} videos ranked")

def fetch_api_batch(video_ids):
    """Stage 2: Fetch descriptions for a batch of 50 video IDs."""
    ids_str = ','.join(video_ids)
    api_key = get_api_key()
    url = f"https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics&id={ids_str}&key={api_key}"
    
    try:
        resp = requests.get(url, timeout=30)
        with results_lock: stats['api_calls'] += 1
        
        if resp.status_code == 403:
            rotate_api_key()
            return fetch_api_batch(video_ids)
            
        if resp.status_code == 200:
            data = resp.json()
            batch_metadata = {}
            if 'items' in data:
                for item in data['items']:
                    vid = item['id']
                    snip = item.get('snippet', {})
                    stat = item.get('statistics', {})
                    batch_metadata[vid] = {
                        'description': snip.get('description', ''),
                        'likes': int(stat.get('likeCount', 0)),
                        'comments': int(stat.get('commentCount', 0))
                    }
            return batch_metadata
    except Exception as e:
        with print_lock: print(f"  ❌ API Batch Error: {e}")
    return {}

def main():
    print("="*70)
    print("YouTube Rankings + Description Combined Scraper")
    print("="*70)
    
    # 1. Load Keywords
    if not os.path.exists(INPUT_JSON):
        print(f"❌ Error: {INPUT_JSON} not found")
        return
        
    with open(INPUT_JSON, 'r') as f:
        keywords_data = json.load(f)
    
    keywords = [item.get('Keyword') for item in keywords_data if item.get('Keyword')]
    print(f"📖 Loaded {len(keywords)} keywords from JSON")
    
    # 2. Stage 1: Rankings
    print(f"\n🚀 Phase 1: Fetching Rankings (Top {MAX_RESULTS} each)...")
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=MAX_WORKERS_YTDLP) as executor:
        executor.map(scrape_rankings, keywords)
        
    print(f"\n✅ Phase 1 Complete. Found {len(all_rankings)} total ranking positions.")
    
    # 3. Phase 2: Descriptions
    unique_ids = list(set([r['video_id'] for r in all_rankings if r['video_id']]))
    print(f"\n🚀 Phase 2: Fetching Descriptions for {len(unique_ids)} unique videos...")
    
    for i in range(0, len(unique_ids), BATCH_SIZE_API):
        batch = unique_ids[i:i + BATCH_SIZE_API]
        metadata = fetch_api_batch(batch)
        unique_video_metadata.update(metadata)
        
        with results_lock:
            stats['descriptions_fetched'] += len(metadata)
            if stats['descriptions_fetched'] % 500 == 0 or i + BATCH_SIZE_API >= len(unique_ids):
                print(f"  Fetched {stats['descriptions_fetched']}/{len(unique_ids)} descriptions...")
        
        time.sleep(0.1)

    # 4. Phase 3: Merging
    print(f"\n🚀 Phase 3: Merging descriptions back to rankings...")
    for item in all_rankings:
        vid = item['video_id']
        meta = unique_video_metadata.get(vid, {})
        item['description'] = meta.get('description', '')
        item['likes'] = meta.get('likes', 0)
        item['comments'] = meta.get('comments', 0)
        
    # 5. Output
    print(f"\n💾 Saving final result to {OUTPUT_JSON}...")
    with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(all_rankings, f, indent=2, ensure_ascii=False)
        
    elapsed = time.time() - start_time
    print("\n" + "="*70)
    print("📈 FINAL SUMMARY")
    print("="*70)
    print(f"Keywords processed: {stats['keywords_done']}")
    print(f"Total entries:     {len(all_rankings)}")
    print(f"Unique videos:    {len(unique_ids)}")
    print(f"Time elapsed:      {elapsed/60:.1f} minutes")
    print("="*70)
    print(f"\n✅ DONE! File ready at {OUTPUT_JSON}")

if __name__ == "__main__":
    main()
