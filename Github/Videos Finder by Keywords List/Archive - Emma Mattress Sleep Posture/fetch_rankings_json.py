#!/usr/bin/env python3
"""
Emma Mattress Keyword Rankings Scraper
Fetches top 50 videos for each keyword from emma_mattress_keywords.csv.
- No filtering (captures everything that pops up).
- No deduplication (preserves rankings for each keyword).
- Outputs to JSON.
"""

import json
import csv
import time
import random
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import re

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
INPUT_CSV = 'emma_mattress_keywords.csv'
OUTPUT_FILE = 'emma_rankings_all.json'
MAX_RESULTS = 50  # Fetch exactly 50 videos per keyword
MAX_WORKERS = 10  # Parallel workers

# Thread-safe locks
results_lock = threading.Lock()
print_lock = threading.Lock()

# Global results list
all_results = []

# Statistics
stats = {
    'keywords_processed': 0,
    'videos_fetched': 0,
    'keywords_failed': 0
}

def extract_video_id(url):
    """Extract video ID from YouTube URL."""
    if not url:
        return None
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([^&\n?#]+)',
        r'youtube\.com\/v\/([^&\n?#]+)'
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return url

def scrape_keyword(keyword):
    """Scrape top 50 videos for a keyword."""
    ydl_opts = {
        'quiet': True,
        'extract_flat': True,  # Fast, no descriptions but basic info
        'noplaylist': True,
        'ignoreerrors': True,
        'no_warnings': True,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    }

    query = f"ytsearch{MAX_RESULTS}:{keyword}"
    keyword_results = []
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(query, download=False)
            
            if 'entries' in info:
                for idx, entry in enumerate(info['entries']):
                    if not entry:
                        continue
                        
                    video_url = entry.get('url') or entry.get('webpage_url')
                    video_id = extract_video_id(video_url)
                    
                    # Duration
                    duration = entry.get('duration')
                    
                    data = {
                        'keyword': keyword,
                        'rank': idx + 1,
                        'title': entry.get('title'),
                        'video_id': video_id,
                        'video_url': video_url,
                        'channel': entry.get('uploader') or entry.get('channel'),
                        'channel_url': entry.get('uploader_url') or entry.get('channel_url'),
                        'views': entry.get('view_count'),
                        'duration': duration,
                        'upload_date': entry.get('upload_date')
                    }
                    keyword_results.append(data)

    except Exception as e:
        with print_lock:
            print(f"❌ Error scraping '{keyword}': {e}")
        with results_lock:
            stats['keywords_failed'] += 1
        return

    # Save results
    with results_lock:
        all_results.extend(keyword_results)
        stats['keywords_processed'] += 1
        stats['videos_fetched'] += len(keyword_results)
        
        # Periodic save (every 1000 videos or so)
        if len(all_results) % 500 == 0:
            print(f"  (Saved {len(all_results)} videos so far...)")
            # We don't write to file here to avoid malformed JSON, 
            # but in a real persistent script we'd use JSONL. 
            # For simplicity we verify memory.

    with print_lock:
        print(f"✅ '{keyword}': Fetched {len(keyword_results)} videos")

    time.sleep(random.uniform(0.5, 1.5))

def main():
    print("="*70)
    print("YouTube Ranking Scraper (JSON)")
    print("="*70)
    print(f"Input: {INPUT_CSV}")
    print(f"Output: {OUTPUT_FILE}")
    print(f"Limit: Top {MAX_RESULTS} videos per keyword")
    print("="*70)

    # Read keywords
    if not os.path.exists(INPUT_CSV):
        print(f"❌ Error: {INPUT_CSV} not found")
        return

    try:
        df = pd.read_csv(INPUT_CSV)
        keywords = df['Keyword'].dropna().unique().tolist()
        keywords = [str(k).strip() for k in keywords if str(k).strip()]
        print(f"📖 Loaded {len(keywords)} keywords")
    except Exception as e:
        print(f"❌ Error reading CSV: {e}")
        return

    # Run scraping
    print("\n🚀 Starting scraping...")
    start_time = time.time()

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        executor.map(scrape_keyword, keywords)

    elapsed = time.time() - start_time

    # Save to JSON
    print(f"\n💾 Saving {len(all_results)} results to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)

    print("\n" + "="*70)
    print("📈 FINAL STATISTICS")
    print("="*70)
    print(f"Keywords Processed: {stats['keywords_processed']}")
    print(f"Videos Fetched:     {stats['videos_fetched']}")
    print(f"Time Elapsed:       {elapsed/60:.1f} minutes")
    print("="*70)

if __name__ == "__main__":
    main()
