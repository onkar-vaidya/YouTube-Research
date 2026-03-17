import os
import sys
import time
import re
import concurrent.futures
import csv
import json
from yt_dlp import YoutubeDL
from collections import defaultdict
import random
from datetime import datetime

# Configuration
JSON_FILE = "video_data_from_sheet1.json" # Output JSON file
URLS_FILE = "Videos - Sheet1.csv" # Input CSV file

MAX_WORKERS = 50   
MAX_RETRIES = 10
RETRY_DELAY_BASE = 20 

USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.101 Safari/537.36'
]

def extract_video_id(url):
    """Extracts the 11-character YouTube video ID from a URL."""
    if not url or not isinstance(url, str):
        return None
    
    url = url.strip()
    
    patterns = [
        r'(?:v=|vi=)([A-Za-z0-9_-]{11})',
        r'youtu\.be\/([A-Za-z0-9_-]{11})',
        r'\/embed\/([A-Za-z0-9_-]{11})',
        r'\/shorts\/([A-Za-z0-9_-]{11})',
        r'\/v\/([A-Za-z0-9_-]{11})'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
            
    # Fallback
    try:
        u = url.split('?')[0].split('#')[0]
        parts = u.split('/')
        last = parts[-1]
        if re.match(r'^[A-Za-z0-9_-]{11}$', last):
            return last
    except:
        pass
        
    return None

def fetch_video_data(video_id):
    """
    Fetches video title, keywords, and comments using yt-dlp.
    Returns a dictionary with 'title', 'keywords', 'comment_count', 'comments_list'.
    """
    
    # yt-dlp requires a full URL usually, or we can pass just the ID
    url = f"https://www.youtube.com/watch?v={video_id}"
    

    for attempt in range(MAX_RETRIES):
        ydl_opts = {
            'quiet': True,
            'extract_flat': True, # Don't download video
            'getcomments': True,
            'skip_download': True,
            'no_warnings': True,
            'ignoreerrors': False, # We want to catch errors to retry
            'user_agent': random.choice(USER_AGENTS), # Rotate UA
        }
        
        # Add random delay to avoid throttling - Increased to avoid bot detection
        time.sleep(random.uniform(10, 20)) 
        
        if attempt > 0:
            print(f"Retry {attempt}/{MAX_RETRIES} for {video_id}...")
        else:
            print(f"Fetching data for {video_id}...")
        
        try:
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                if info is None:
                    return {'error': 'Video unavailable or restricted'}
                
                title = info.get('title', 'Unknown Title')
                tags = info.get('tags', [])
                keywords = tags if tags else []
                
                comments_data = info.get('comments', [])
                
                if comments_data is None:
                    comments_data = []
                    
                processed_comments = []
                for c in comments_data:
                    text = c.get('text', '').replace('\n', ' ').replace('\r', ' ')
                    like_count = c.get('like_count', 0)
                    processed_comments.append({
                        'text': text,
                        'likes': like_count
                    })
                
                return {
                    'title': title,
                    'keywords': keywords,
                    'comment_count': len(processed_comments),
                    'comments': processed_comments
                }
                
        except Exception as e:
            error_msg = str(e)
            if "Sign in to confirm" in error_msg or "bot" in error_msg:
                 print(f"Bot detection for {video_id}. Waiting 60s...")
                 time.sleep(60)
                 continue
            elif "403" in error_msg or "Forbidden" in error_msg or "Too Many Requests" in error_msg:
                wait_time = RETRY_DELAY_BASE * (attempt + 1) + random.uniform(1, 5)
                print(f"Got 403/Rate Limit for {video_id}. Waiting {wait_time:.2f}s before retry...")
                time.sleep(wait_time)
                continue # Retry loop
            else:
                # For other errors (e.g. video not found), don't retry endlessly
                print(f"Error for {video_id}: {error_msg}")
                return {'error': error_msg}
    
    return {'error': f'Failed after {MAX_RETRIES} retries due to 403/Rate Limit'}

def main():
    # Determine input source
    url_to_queries = defaultdict(list)
    
    if os.path.exists(URLS_FILE):
        print(f"Reading URLs from {URLS_FILE}...")
        with open(URLS_FILE, 'r', encoding='utf-8', errors='replace') as f:
            # Check if it's a TSV or CSV by extension
            is_tsv = URLS_FILE.lower().endswith('.tsv')
            is_csv = URLS_FILE.lower().endswith('.csv')
            
            if is_tsv or is_csv:
                delimiter = '\t' if is_tsv else ','
                reader = csv.reader(f, delimiter=delimiter)
                
                for row in reader:
                    if len(row) > 5:
                        query = row[0].strip()
                        url_candidate = row[5]
                        if "youtu" in url_candidate:
                            url = url_candidate.strip()
                            url_to_queries[url].append(query)
            else:
                # Fallback to line-by-line (no query support in this mode really)
                lines = f.readlines()
                for line in lines:
                    line = line.strip()
                    if line and "youtu" in line.lower():
                        url_to_queries[line].append("Unknown")
    
    if not url_to_queries:
        print(f"No URLs found in {URLS_FILE}.")
        sys.exit(1)

    # Identify already processed URLs to skip
    processed_urls = set()
    if os.path.exists(JSON_FILE):
        print(f"Reading existing progress from {JSON_FILE}...")
        try:
            with open(JSON_FILE, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        record = json.loads(line)
                        processed_urls.add(record.get('video_link'))
                    except json.JSONDecodeError:
                        pass
        except Exception as e:
            print(f"Error reading existing JSON: {e}")

    # Unique URLs to process
    unique_input_urls = list(url_to_queries.keys())
    urls_to_process = [url for url in unique_input_urls if url not in processed_urls]
    
    print(f"Total unique URLs: {len(unique_input_urls)}. Already done: {len(processed_urls)}. Remaining to process: {len(urls_to_process)}")

    if not urls_to_process:
        print("All URLs have been processed successfully.")
        return

    # Process input URLs with ThreadPoolExecutor
    print(f"Processing {len(urls_to_process)} URLs with {MAX_WORKERS} threads...")
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Submit all tasks
        future_to_url = {executor.submit(fetch_video_data, extract_video_id(url)): url for url in urls_to_process if extract_video_id(url)}
        
        for future in concurrent.futures.as_completed(future_to_url):
            url = future_to_url[future]
            video_id = extract_video_id(url)
            try:
                data = future.result()
                
                # Write result IMMEDIATELY to JSON (JSON Lines format)
                with open(JSON_FILE, 'a', newline='', encoding='utf-8') as jsonfile:
                    queries = url_to_queries.get(url, ["Unknown"])
                    
                    if 'error' in data:
                        for query in queries:
                            record = {
                                "search_query": query,
                                "video_link": url,
                                "status": "Error",
                                "error_message": data.get('error')
                            }
                            jsonfile.write(json.dumps(record) + "\n")
                        print(f"Failed: {video_id} - {data.get('error')}")
                    else:
                        for query in queries:
                            record = {
                                "search_query": query,
                                "video_link": url,
                                "title": data['title'],
                                "keywords": data['keywords'], # List of keywords
                                "comment_count": data['comment_count'],
                                "comments": data['comments'] # List of {text, likes} objects
                            }
                            jsonfile.write(json.dumps(record) + "\n")
                            
                        print(f"Saved: {video_id} - Comments: {data.get('comment_count', 0)} - Queries: {len(queries)}")
                        
            except Exception as exc:
                print(f"{url} generated an exception: {exc}")

    print("Done processing URLs.")
    return

if __name__ == "__main__":
    main()
