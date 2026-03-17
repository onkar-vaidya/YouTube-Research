#!/usr/bin/env python3
"""
YouTube Video Fetcher by Keywords (yt-dlp, Parallel)
Fetches YouTube videos for a list of keywords using yt-dlp.

Requirements:
- Reads keywords from a CSV file with a 'Keyword' column
- Fetches up to MAX_RESULTS_TO_CHECK videos per keyword
- Optional FILTER_PHRASE to only keep videos with a phrase in the title
- Deduplicates across all keywords
- Outputs to a timestamped CSV file
"""

import csv
import time
import random
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import re
import socket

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
INPUT_CSV = 'finance_keywords.xlsx'  # ← Input keywords file (CSV or XLSX)
OUTPUT_FILE = None  # Will be auto-generated with timestamp
MAX_RESULTS_TO_CHECK = 150  # Fetch up to 150 videos per keyword (3 pages)
FILTER_PHRASE = None  # No filtering - fetch ALL videos

# PARALLEL SETTINGS
MAX_WORKERS = 20  # Conservative default to reduce rate limiting

# PROXY SETTINGS (Optional)
PROXY_URL = None  # Set to 'http://user:pass@ip:port' if needed
# ----------------

# Thread-safe locks
csv_lock = threading.Lock()
print_lock = threading.Lock()
stats_lock = threading.Lock()
rate_limit_lock = threading.Lock()

# Deduplication tracking
seen_video_ids = set()
seen_videos_lock = threading.Lock()

# Rate limit tracking
rate_limit_until = 0.0

def wait_for_rate_limit():
    """Pause all workers when rate limited."""
    with rate_limit_lock:
        wait_seconds = max(0.0, rate_limit_until - time.time())
    if wait_seconds > 0:
        time.sleep(wait_seconds)

def can_resolve_host(hostname):
    """Return True if DNS resolution works for the given hostname."""
    try:
        socket.getaddrinfo(hostname, 443)
        return True
    except OSError:
        return False

# Statistics tracking
stats = {
    'total_fetched': 0,
    'filtered_out': 0,
    'duplicates': 0,
    'saved': 0,
    'keywords_processed': 0,
    'keywords_failed': 0
}

def normalize_text(text):
    """Normalize text for case-insensitive comparison."""
    if not text:
        return ""
    return text.lower().strip()

def extract_video_id(url):
    """Extract video ID from YouTube URL."""
    if not url:
        return None
    # Handle various YouTube URL formats
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([^&\n?#]+)',
        r'youtube\.com\/v\/([^&\n?#]+)'
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return url  # Return as-is if no pattern matches

def contains_filter_phrase(title):
    """Check if title contains the required filter phrase."""
    if FILTER_PHRASE is None:
        return True  # No filter - accept all videos
    return FILTER_PHRASE.lower() in normalize_text(title)

def scrape_single_keyword(keyword):
    """
    Scrape videos for a single keyword.
    If FILTER_PHRASE is set, only saves videos containing that phrase in the title.
    """
    global rate_limit_until
    ydl_opts = {
        'quiet': True,
        'extract_flat': True,
        'noplaylist': True,
        'ignoreerrors': True,
        'no_warnings': True,
        'nocheckcertificate': True,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    }

    if PROXY_URL:
        ydl_opts['proxy'] = PROXY_URL

    query = f"ytsearch{MAX_RESULTS_TO_CHECK}:{keyword}"
    results_to_save = []
    rank_counter = 1
    
    local_stats = {
        'fetched': 0,
        'filtered': 0,
        'duplicates': 0
    }

    max_retries = 3
    for attempt in range(max_retries):
        try:
            wait_for_rate_limit()
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(query, download=False)
                if info and 'entries' in info:
                    for entry in info['entries']:
                        if not entry:
                            continue
                        
                        title = entry.get('title')
                        if not title:
                            continue
                        
                        local_stats['fetched'] += 1
                        
                        # Filter by title if FILTER_PHRASE is set
                        if not contains_filter_phrase(title):
                            local_stats['filtered'] += 1
                            continue
                        
                        # Get video URL and extract ID
                        video_url = entry.get('webpage_url') or entry.get('url') or ''
                        video_id = extract_video_id(video_url)

                        # Skip entries without a usable ID
                        if not video_id:
                            continue

                        # Ensure full watch URL when only ID is available
                        if 'youtube.com' not in video_url and 'youtu.be' not in video_url:
                            video_url = f"https://www.youtube.com/watch?v={video_id}"
                        
                        # Check for duplicates using video ID
                        with seen_videos_lock:
                            if video_id in seen_video_ids:
                                local_stats['duplicates'] += 1
                                continue
                            seen_video_ids.add(video_id)
                        
                        # Duration handling
                        duration_str = entry.get('duration_string')
                        if not duration_str:
                            duration_sec = entry.get('duration')
                            if duration_sec:
                                m, s = divmod(duration_sec, 60)
                                h, m = divmod(m, 60)
                                if h > 0:
                                    duration_str = f"{int(h)}:{int(m):02d}:{int(s):02d}"
                                else:
                                    duration_str = f"{int(m)}:{int(s):02d}"
                            else:
                                duration_str = 'N/A'

                        # Channel info
                        channel_name = entry.get('uploader') or entry.get('channel') or 'N/A'
                        channel_id = entry.get('channel_id') or entry.get('uploader_id')
                        channel_url = f'https://www.youtube.com/channel/{channel_id}' if channel_id else 'N/A'
                        
                        results_to_save.append([
                            keyword,
                            rank_counter,
                            title,
                            channel_name,
                            channel_url,
                            entry.get('view_count', 0),
                            video_url,
                            duration_str
                        ])
                        rank_counter += 1
            
            # Success - break retry loop
            break
            
        except Exception as e:
            error_str = str(e)
            
            # Handle rate limiting
            if "429" in error_str:
                with print_lock:
                    print(f"⚠️  RATE LIMITED: YouTube blocking requests. Waiting 60s...")
                backoff_seconds = 60
                with rate_limit_lock:
                    rate_limit_until = max(rate_limit_until, time.time() + backoff_seconds)
                if attempt < max_retries - 1:
                    wait_for_rate_limit()
                    continue
                with stats_lock:
                    stats['keywords_failed'] += 1
                return
            
            # Handle 403 Forbidden with retry
            if "403" in error_str or "Forbidden" in error_str:
                if attempt < max_retries - 1:
                    wait_time = random.uniform(5, 10) + (attempt * 5)
                    with print_lock:
                        print(f"⚠️  '{keyword}': 403 error. Retry {attempt+1}/{max_retries} in {wait_time:.1f}s")
                    time.sleep(wait_time)
                    continue
                else:
                    with print_lock:
                        print(f"❌ '{keyword}': Failed after {max_retries} retries")
                    with stats_lock:
                        stats['keywords_failed'] += 1
                    return
            
            # Other errors
            with print_lock:
                print(f"❌ '{keyword}': Error - {error_str}")
            with stats_lock:
                stats['keywords_failed'] += 1
            return

    # Update global statistics
    with stats_lock:
        stats['total_fetched'] += local_stats['fetched']
        stats['filtered_out'] += local_stats['filtered']
        stats['duplicates'] += local_stats['duplicates']
        stats['saved'] += len(results_to_save)
        stats['keywords_processed'] += 1

    # Write results to CSV
    if results_to_save:
        with csv_lock:
            with open(OUTPUT_FILE, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerows(results_to_save)
    
    # Progress feedback
    with print_lock:
        if results_to_save:
            print(f"✅ '{keyword}': {len(results_to_save)} videos saved "
                  f"(filtered: {local_stats['filtered']}, duplicates: {local_stats['duplicates']})")
        else:
            print(f"⚪ '{keyword}': No videos matched filter "
                  f"(fetched: {local_stats['fetched']}, filtered: {local_stats['filtered']}, dups: {local_stats['duplicates']})")

    # Random sleep to avoid detection
    time.sleep(random.uniform(0.5, 2.0))

def main():
    global OUTPUT_FILE
    global MAX_RESULTS_TO_CHECK
    global FILTER_PHRASE
    global PROXY_URL
    
    import argparse
    parser = argparse.ArgumentParser(description='Fetch YouTube videos by keywords using yt-dlp.')
    parser.add_argument('--input', default=INPUT_CSV, help='Input CSV file with keywords')
    parser.add_argument('--output', default=None, help='Output CSV file (auto-generated if not provided)')
    parser.add_argument('--test-mode', action='store_true', help='Test mode: only process first 5 keywords')
    parser.add_argument('--limit', type=int, default=None, help='Limit number of keywords to process')
    parser.add_argument('--workers', type=int, default=MAX_WORKERS, help='Number of parallel workers')
    parser.add_argument('--max-results', type=int, default=MAX_RESULTS_TO_CHECK, help='Max results per keyword')
    parser.add_argument('--filter-phrase', default=FILTER_PHRASE, help='Only keep titles containing this phrase')
    parser.add_argument('--proxy', default=None, help='Proxy URL (overrides env HTTP(S)_PROXY)')
    parser.add_argument('--skip-network-check', action='store_true', help='Skip DNS connectivity precheck')
    
    args = parser.parse_args()
    
    input_file = args.input
    workers = args.workers
    MAX_RESULTS_TO_CHECK = args.max_results
    FILTER_PHRASE = args.filter_phrase if args.filter_phrase not in ('', None) else None
    if args.proxy:
        PROXY_URL = args.proxy
    else:
        PROXY_URL = os.getenv('HTTPS_PROXY') or os.getenv('HTTP_PROXY') or PROXY_URL
    
    # Check if input file exists
    if not os.path.exists(input_file):
        print(f"❌ Error: {input_file} not found.")
        return

    # Connectivity precheck
    if not args.skip_network_check:
        if not can_resolve_host('www.youtube.com'):
            print("❌ Network check failed: cannot resolve www.youtube.com.")
            print("   Fix DNS or set a proxy (use --proxy or HTTPS_PROXY/HTTP_PROXY), then retry.")
            return
    
    # Read keywords from CSV
    print(f"📖 Reading keywords from {input_file}...")
    try:
        if input_file.endswith('.xlsx') or input_file.endswith('.xls'):
            df = pd.read_excel(input_file)
        else:
            df = pd.read_csv(input_file)
        
        if 'Keyword' not in df.columns:
            print("❌ Error: File must have a 'Keyword' column")
            return
        
        keywords = df['Keyword'].dropna().tolist()
        keywords = [str(k).strip() for k in keywords if str(k).strip()]
        
    except Exception as e:
        print(f"❌ Error reading file: {e}")
        return
    
    # Apply test mode or limit
    if args.test_mode:
        keywords = keywords[:5]
        print(f"🧪 TEST MODE: Processing first 5 keywords only")
    elif args.limit:
        keywords = keywords[:args.limit]
        print(f"📊 LIMITED MODE: Processing first {args.limit} keywords")
    
    # Generate output filename
    if args.output:
        OUTPUT_FILE = args.output
    else:
        timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        OUTPUT_FILE = f"finance_videos_{timestamp}.csv"
    
    print(f"💾 Output file: {OUTPUT_FILE}")
    
    # Resume logic - check for existing output
    processed_keywords = set()
    if os.path.exists(OUTPUT_FILE):
        print(f"📂 Found existing output file - will resume...")
        with open(OUTPUT_FILE, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            try:
                next(reader)  # Skip header
                for row in reader:
                    if row:
                        processed_keywords.add(row[0])
                        # Seed dedupe set from existing output
                        if len(row) > 6:
                            existing_id = extract_video_id(row[6])
                            if existing_id and existing_id != 'N/A':
                                seen_video_ids.add(existing_id)
            except:
                pass
    else:
        # Create new file with header
        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Keyword', 'Rank', 'Video Title', 'Channel', 'Channel URL', 'Views', 'Video Link', 'Duration'])
    
    # Filter out already processed keywords
    keywords_to_do = [k for k in keywords if k not in processed_keywords]
    
    # Display summary
    print("\n" + "="*70)
    print("📊 SCRAPING SUMMARY")
    print("="*70)
    print(f"Total Keywords:     {len(keywords)}")
    print(f"Already Processed:  {len(processed_keywords)}")
    print(f"Remaining:          {len(keywords_to_do)}")
    print(f"Videos per Keyword: Up to {MAX_RESULTS_TO_CHECK}")
    print(f"Filter Phrase:      '{FILTER_PHRASE}' (must be in title)")
    print(f"Parallel Workers:   {workers}")
    print("="*70)
    
    if not keywords_to_do:
        print("✅ All keywords already processed!")
        return
    
    print("\n🚀 Starting in 3 seconds...")
    time.sleep(3)
    
    # Start time
    start_time = time.time()
    
    # Execute parallel scraping
    with ThreadPoolExecutor(max_workers=workers) as executor:
        executor.map(scrape_single_keyword, keywords_to_do)
    
    # Calculate elapsed time
    elapsed = time.time() - start_time
    
    # Final statistics
    print("\n" + "="*70)
    print("📈 FINAL STATISTICS")
    print("="*70)
    print(f"Keywords Processed:  {stats['keywords_processed']}")
    print(f"Keywords Failed:     {stats['keywords_failed']}")
    print(f"Videos Fetched:      {stats['total_fetched']}")
    print(f"Filtered Out:        {stats['filtered_out']} (no '{FILTER_PHRASE}' in title)")
    print(f"Duplicates Skipped:  {stats['duplicates']}")
    print(f"Videos Saved:        {stats['saved']}")
    print(f"Elapsed Time:        {elapsed/60:.1f} minutes")
    print("="*70)
    print(f"\n✅ Done! Results saved to: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
