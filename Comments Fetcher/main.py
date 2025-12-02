import os
import sys
import time
import re
import concurrent.futures
import csv
from yt_dlp import YoutubeDL

import time
import random

from datetime import datetime

# Configuration
CSV_FILE = "comments_20251130_115143.csv" # Resume from this file
URLS_FILE = "urls.txt"
PROXIES_FILE = "proxies.txt"
CHARACTER_LIMIT_PER_CELL = 5000
MAX_WORKERS = 50   
MAX_RETRIES = 10
RETRY_DELAY_BASE = 5 

USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.101 Safari/537.36'
]


PROXIES = []
if os.path.exists(PROXIES_FILE):
    with open(PROXIES_FILE, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            parts = line.split(':')
            if len(parts) == 4:
                # Format: IP:PORT:USER:PASS
                ip, port, user, password = parts
                PROXIES.append(f"http://{user}:{password}@{ip}:{port}")
            else:
                # Assume already in correct format or simple IP:PORT
                PROXIES.append(line)

print(f"Loaded {len(PROXIES)} proxies.")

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
    Fetches video title and comments using yt-dlp.
    Returns a dictionary with 'title', 'comment_count', 'comments_text'.
    """
    
    # yt-dlp requires a full URL usually, or we can pass just the ID
    url = f"https://www.youtube.com/watch?v={video_id}"
    
    # Check for cookies file
    cookies_file = 'cookies.txt'
    use_cookies = os.path.exists(cookies_file)
    if use_cookies:
        print(f"Using cookies from {cookies_file}")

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
        
        if use_cookies:
            ydl_opts['cookiefile'] = cookies_file

        # Use a random proxy if available
        current_proxy = None
        if PROXIES:
            current_proxy = random.choice(PROXIES)
            ydl_opts['proxy'] = current_proxy
        
        # Add random delay to avoid throttling - Increased to avoid bot detection
        time.sleep(random.uniform(5, 10)) 
        
        if attempt > 0:
            print(f"Retry {attempt}/{MAX_RETRIES} for {video_id}..." + (f" (Proxy: {current_proxy})" if current_proxy else ""))
        else:
            print(f"Fetching data for {video_id}..." + (f" (Proxy: {current_proxy})" if current_proxy else ""))
        
        try:
            with YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                if info is None:
                    return {'error': 'Video unavailable or restricted'}
                
                title = info.get('title', 'Unknown Title')
                comments_data = info.get('comments', [])
                
                if comments_data is None:
                    comments_data = []
                    
                processed_comments = []
                for c in comments_data:
                    text = c.get('text', '').replace('\n', ' ').replace('\r', ' ')
                    like_count = c.get('like_count', 0)
                    processed_comments.append(f"{text} (likes: {like_count})")
                
                full_text = "\n".join(processed_comments)
                
                return {
                    'title': title,
                    'comment_count': len(processed_comments),
                    'comments_text': full_text
                }
                
        except Exception as e:
            error_msg = str(e)
            if "Sign in to confirm" in error_msg or "bot" in error_msg:
                 print(f"Bot detection for {video_id} on {current_proxy}. Waiting 60s...")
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
    input_urls = []
    if os.path.exists(URLS_FILE):
        print(f"Reading URLs from {URLS_FILE}...")
        with open(URLS_FILE, 'r') as f:
            lines = f.readlines()
            # Filter valid URLs
            for line in lines:
                line = line.strip()
                if line and "youtu" in line.lower():
                    input_urls.append(line)
    
    if not input_urls:
        print(f"No URLs found in {URLS_FILE}.")
        sys.exit(1)

    # Identify already processed URLs to skip
    processed_urls = set()
    if os.path.exists(CSV_FILE):
        print(f"Reading existing progress from {CSV_FILE}...")
        try:
            with open(CSV_FILE, 'r', encoding='utf-8', errors='replace') as f:
                reader = csv.reader(f)
                next(reader, None) # Skip header
                for row in reader:
                    if row:
                        url = row[0]
                        status = row[1] # Title or "Error"
                        # If it's NOT an error, mark as processed. 
                        # If it IS an error, we want to retry it, so don't add to processed_urls.
                        if status != "Error":
                            processed_urls.add(url)
        except Exception as e:
            print(f"Error reading existing CSV: {e}")

    # Filter input_urls
    urls_to_process = [url for url in input_urls if url not in processed_urls]
    print(f"Total URLs: {len(input_urls)}. Already done: {len(processed_urls)}. Remaining to process: {len(urls_to_process)}")

    if not urls_to_process:
        print("All URLs have been processed successfully.")
        return

    # Initialize CSV with header ONLY if it doesn't exist
    file_exists = os.path.exists(CSV_FILE)
    if not file_exists:
        print(f"Initializing {CSV_FILE}...")
        with open(CSV_FILE, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            header = ['Video Link', 'Title', 'Comment Count', 'Comments']
            writer.writerow(header)
    else:
        print(f"Appending to existing {CSV_FILE}...")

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
                
                # Write result IMMEDIATELY to CSV
                with open(CSV_FILE, 'a', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    
                    if 'error' in data:
                        writer.writerow([url, "Error", f"Error: {data.get('error')}"])
                        print(f"Failed: {video_id} - {data.get('error')}")
                    else:
                        # Prepare row data
                        row_values = [url, data['title'], str(data['comment_count'])]
                        
                        # Split comments into chunks
                        text = data['comments_text']
                        chunks = []
                        if text:
                            for i in range(0, len(text), CHARACTER_LIMIT_PER_CELL):
                                chunks.append(text[i:i + CHARACTER_LIMIT_PER_CELL])
                        
                        row_values.extend(chunks)
                        writer.writerow(row_values)
                        print(f"Saved: {video_id} - Comments: {data.get('comment_count', 0)}")
                        
            except Exception as exc:
                print(f"{url} generated an exception: {exc}")

    print("Done processing URLs.")
    return



if __name__ == "__main__":
    main()
