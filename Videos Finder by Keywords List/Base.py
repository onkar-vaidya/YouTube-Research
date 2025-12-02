import csv
import time
import random
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
import datetime

try:
    import yt_dlp
except ImportError:
    print("Error: yt-dlp is not installed. Run: pip install yt-dlp")
    sys.exit(1)

# --- SPEED SETTINGS ---
# --- SPEED SETTINGS ---
# Default values, can be overridden by command line arguments
INPUT_FILE = 'keywords.txt'
OUTPUT_FILE = 'scraped_videos_fast.csv'
MAX_RESULTS_TO_CHECK = 25
STRICTNESS = "strict"

# PARALLEL SETTINGS
# If you don't use proxies, keep this at 3 or 4. 
# If you set this to 20 without proxies, your internet will get soft-banned by YouTube.
MAX_WORKERS = 50  

# PROXY SETTINGS (Optional)
# Format: 'http://user:pass@ip:port' or just 'http://ip:port'
# Leave as None to use your local connection.
PROXY_URL = None 

# ----------------

# A lock is needed so multiple threads don't write to the file at the exact same instant
csv_lock = threading.Lock()
print_lock = threading.Lock()

def normalize_text(text):
    if not text: return ""
    return text.lower().strip()

def is_video_relevant(keyword, video_title):
    k_norm = normalize_text(keyword)
    t_norm = normalize_text(video_title)
    
    if k_norm in t_norm: return True
        
    k_words = set(k_norm.split())
    t_words = set(t_norm.split())
    if not k_words: return False

    common_words = k_words.intersection(t_words)
    
    common_words = k_words.intersection(t_words)
    
    if STRICTNESS == "strict":
        # Relaxed Strictness:
        # If keyword has > 1 word, require (N-1) matches.
        # If keyword has 1 word, require 1 match.
        # This allows "funny cat" to match "Cat #shorts" (1 match).
        required_matches = len(k_words) - 1 if len(k_words) > 1 else 1
        return len(common_words) >= required_matches
    else:
        return (len(common_words) / len(k_words)) >= 0.5

def scrape_single_keyword(keyword):
    """
    The worker function that runs inside a thread.
    """
    ydl_opts = {
        'quiet': True,
        'extract_flat': True,
        'noplaylist': True,
        'ignoreerrors': False, # We need to catch errors for retry logic
        'no_warnings': True,
        'nocheckcertificate': True, # Ignore SSL errors
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    }

    # Add proxy if configured
    if PROXY_URL:
        ydl_opts['proxy'] = PROXY_URL

    query = f"ytsearch{MAX_RESULTS_TO_CHECK}:{keyword}"
    results_to_save = []
    rank_counter = 1
    
    max_retries = 3
    for attempt in range(max_retries):
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(query, download=False)
                if 'entries' in info:
                    for entry in info['entries']:
                        if not entry: continue
                        title = entry.get('title')
                        if not title: continue
                        
                        # if is_video_relevant(keyword, title):
                        if True: # Always include video
                            # Duration Logic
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

                            results_to_save.append([
                                keyword,
                                rank_counter, # Rank
                                title,
                                entry.get('uploader') or entry.get('channel') or 'N/A', # Channel Name
                                entry.get('view_count', 0),
                                entry.get('url') or entry.get('webpage_url'),
                                duration_str
                            ])
                            rank_counter += 1
            # If successful, break the retry loop
            break
        except Exception as e:
            # 429 errors usually mean "Too Many Requests"
            if "429" in str(e):
                with print_lock:
                    print(f"!!! CRITICAL: YouTube is blocking requests (Error 429). Pausing threads...")
                time.sleep(60) # Force a long sleep on this thread
                return # Stop trying for this keyword if 429
            
            # 403 Forbidden - Retry logic
            if "403" in str(e) or "Forbidden" in str(e):
                if attempt < max_retries - 1:
                    wait_time = random.uniform(5, 10) + (attempt * 5) # Backoff: 5-10s, then 10-15s, etc.
                    with print_lock:
                        print(f"[!] '{keyword}': 403 Forbidden. Retrying in {wait_time:.1f}s (Attempt {attempt+1}/{max_retries})")
                    time.sleep(wait_time)
                    continue
                else:
                    with print_lock:
                        print(f"[-] '{keyword}': Failed after {max_retries} attempts (403 Forbidden)")
                    return

            # Other errors
            # print(f"Error scraping '{keyword}': {e}")
            return

    # Write to file safely using the Lock
    if results_to_save:
        with csv_lock:
            with open(OUTPUT_FILE, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerows(results_to_save)
    
    # Visual Feedback
    with print_lock:
        if results_to_save:
            print(f"[+] '{keyword}': Found {len(results_to_save)} videos")
        else:
            print(f"[-] '{keyword}': No relevant matches")

    # Short random sleep per thread to feel "organic"
    # With 4 threads, this still moves fast.
    time.sleep(random.uniform(1.0, 3.0))

def main():
    global INPUT_FILE, OUTPUT_FILE
    import argparse
    parser = argparse.ArgumentParser(description='Scrape YouTube videos by keywords.')
    parser.add_argument('--input', default=INPUT_FILE, help='Input keywords file')
    parser.add_argument('--output', default=OUTPUT_FILE, help='Output CSV file')
    parser.add_argument('--upload-only', action='store_true', help='Upload existing CSV to Google Sheets without scraping')
    parser.add_argument('--no-upload', action='store_true', help='Skip uploading to Google Sheets')
    args = parser.parse_args()

    INPUT_FILE = args.input
    OUTPUT_FILE = args.output

    if args.upload_only:
        print(f"Upload-only mode enabled. Skipping scraping and uploading {OUTPUT_FILE} to Google Sheets...")
        update_sheet_from_csv()
        return
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found.")
        return

    # Load Keywords
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        keywords = [line.strip() for line in f if line.strip()]

    # Resume Logic
    processed_keywords = set()
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            try:
                next(reader) 
                for row in reader:
                    if row: processed_keywords.add(row[0])
            except: pass
    else:
        # Create file with header
        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Keyword', 'Rank', 'Video Title', 'Channel', 'Views', 'Video Link', 'Duration'])

    # Filter out already done keywords
    keywords_to_do = [k for k in keywords if k not in processed_keywords]
    
    print(f"Total Keywords: {len(keywords)}")
    print(f"Already Done:   {len(processed_keywords)}")
    print(f"Remaining:      {len(keywords_to_do)}")
    print(f"Active Threads: {MAX_WORKERS}")
    print("Starting in 3 seconds...")
    time.sleep(3)

    # THE PARALLEL EXECUTION ENGINE
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        executor.map(scrape_single_keyword, keywords_to_do)

    print("\n------------------------------------------------")
    print(f"Done! Saved to {OUTPUT_FILE}")

    # Update Google Sheet
    if not args.no_upload:
        try:
            print("Updating Google Sheet...")
            update_sheet_from_csv()
            print("Google Sheet updated successfully!")
        except Exception as e:
            print(f"Error updating Google Sheet: {e}")
    else:
        print("Skipping Google Sheet update as requested.")

def update_sheet_from_csv():
    import gspread
    from google.oauth2.service_account import Credentials

    SCOPES = [
        'https://www.googleapis.com/auth/spreadsheets',
        'https://www.googleapis.com/auth/drive'
    ]
    SERVICE_ACCOUNT_FILE = 'sooperblooper-llp-1c5047cbe8aa.json'
    SHEET_NAME = 'Videos by keywords'

    if not os.path.exists(SERVICE_ACCOUNT_FILE):
        print(f"Warning: Service account file '{SERVICE_ACCOUNT_FILE}' not found. Skipping Sheet update.")
        return

    credentials = Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES
    )
    gc = gspread.authorize(credentials)

    try:
        sh = gc.open(SHEET_NAME)
    except gspread.exceptions.SpreadsheetNotFound:
        print(f"Error: Spreadsheet '{SHEET_NAME}' not found. Please share it with the service account email.")
        return

    with open(OUTPUT_FILE, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        data = list(reader)

    if data:
        # Create a new worksheet with a timestamp
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        sheet_title = f"Run_{timestamp}"
        
        try:
            # Create new worksheet. Rows/Cols are just initial size, gspread handles resizing usually,
            # but setting them to match data is good practice.
            rows = len(data) + 5 # Add a buffer
            cols = len(data[0]) if data else 5
            
            worksheet = sh.add_worksheet(title=sheet_title, rows=rows, cols=cols)
            worksheet.update(data)
            print(f"Successfully created and updated new worksheet: '{sheet_title}'")
        except Exception as e:
            print(f"Error creating/updating worksheet: {e}")
    else:
        print("CSV is empty, nothing to update.")

if __name__ == "__main__":
    main()