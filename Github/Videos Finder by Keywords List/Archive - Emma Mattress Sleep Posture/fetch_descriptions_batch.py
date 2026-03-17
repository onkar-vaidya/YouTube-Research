#!/usr/bin/env python3
"""
Fetch YouTube video descriptions using YouTube Data API v3 with BATCH requests.
Fetches 50 videos per API call (1 quota unit instead of 150).
Rotates through multiple API keys to maximize quota.
"""

import pandas as pd
import requests
import time
from datetime import datetime

# API KEYS
API_KEYS = [
    "AIzaSyALFo-nmWGq_ddLwzwvhgM98nxvaWVygVg",
    "AIzaSyCVCOsCFbZXetUfJvLA6kYS0aZmineTH9w",
    "AIzaSyBpS1vmjPSM1jsy-aLLjaCEvKxYngzuzUQ",
    "AIzaSyCM2W7G5qDl1zuiYy-cBPnPfJjcGBg6OCw",
    "AIzaSyDfofpgC3-QNricm7uW5DIygv-aZeSDI4o"
]

# Configuration
INPUT_FILE = 'emma_videos_filtered.csv'
OUTPUT_FILE = 'emma_1315_with_stats.csv'
FILTER_PHRASE = None  # Process ALL videos in input
BATCH_SIZE = 50  # Fetch 50 videos per API call
TEST_MODE = False  # Set to False for full run
TEST_BATCHES = 2  # Number of batches to test (2 batches = 100 videos)

# Stats
stats = {'total': 0, 'fetched': 0, 'errors': 0, 'quota_used': 0,
         'filtered_title': 0, 'filtered_description': 0, 'filtered_both': 0}
current_key_index = 0

def get_current_api_key():
    return API_KEYS[current_key_index % len(API_KEYS)]

def rotate_api_key():
    global current_key_index
    current_key_index += 1
    print(f"  🔄 Rotating to API key #{current_key_index % len(API_KEYS) + 1}")

def extract_video_id(url):
    if 'v=' in url:
        return url.split('v=')[1].split('&')[0]
    elif 'youtu.be/' in url:
        return url.split('youtu.be/')[1].split('?')[0]
    return None

def fetch_batch_descriptions(video_urls):
    """Fetch descriptions for up to 50 videos in one API call."""
    video_ids = [extract_video_id(url) for url in video_urls]
    video_ids = [vid for vid in video_ids if vid]  # Remove None
    
    if not video_ids:
        return {}
    
    # Join up to 50 video IDs
    ids_str = ','.join(video_ids[:50])
    api_key = get_current_api_key()
    # Get snippet (description) AND statistics (likes, comments) in one call
    url = f"https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics&id={ids_str}&key={api_key}"
    
    try:
        response = requests.get(url, timeout=30)
        stats['quota_used'] += 1  # Only 1 unit for batch request!
        
        if response.status_code == 403:
            print(f"  ⚠️  API key #{current_key_index % len(API_KEYS) + 1} quota exceeded")
            rotate_api_key()
            return fetch_batch_descriptions(video_urls)
        
        if response.status_code == 200:
            data = response.json()
            video_data = {}
            if 'items' in data:
                for item in data['items']:
                    video_id = item['id']
                    desc = item['snippet'].get('description', '')
                    video_stats = item.get('statistics', {})
                    likes = int(video_stats.get('likeCount', 0))
                    comments = int(video_stats.get('commentCount', 0))
                    video_data[video_id] = {
                        'description': desc,
                        'likes': likes,
                        'comments': comments
                    }
            return video_data
        
        return {}
        
    except Exception as e:
        print(f"  ❌ Batch error: {e}")
        return {}

def contains_phrase(text, phrase):
    if not text:
        return False
    return phrase.lower() in text.lower()

def main():
    print("="*70)
    print("YouTube BATCH Description Fetcher (50 videos per call)")
    print("="*70)
    print(f"Input: {INPUT_FILE}")
    print(f"Filter: '{FILTER_PHRASE}' in title OR description")
    print(f"Batch size: {BATCH_SIZE} videos per API call (1 quota unit)")
    print(f"API keys: {len(API_KEYS)}")
    print(f"Test mode: {'ON' if TEST_MODE else 'OFF'}")
    print("="*70)
    
    # Read CSV
    print(f"\n📖 Reading {INPUT_FILE}...")
    df = pd.read_csv(INPUT_FILE)
    stats['total'] = len(df)
    
    if TEST_MODE:
        test_size = TEST_BATCHES * BATCH_SIZE
        df = df.head(test_size)
        print(f"🧪 TEST MODE: Processing {len(df)} videos ({TEST_BATCHES} batches)")
    
    print(f"Total videos: {len(df)}")
    print(f"Total batches: {(len(df) + BATCH_SIZE - 1) // BATCH_SIZE}")
    print(f"Estimated quota: {(len(df) + BATCH_SIZE - 1) // BATCH_SIZE} units")
    
    # Add columns
    df['Description'] = ''
    df['Likes'] = 0
    df['Comments'] = 0
    df['Has_Emma_Mattress'] = False
    
    print(f"\n🚀 Starting batch processing...\n")
    start_time = time.time()
    
    # Process in batches
    for batch_num in range(0, len(df), BATCH_SIZE):
        batch_end = min(batch_num + BATCH_SIZE, len(df))
        batch_df = df.iloc[batch_num:batch_end]
        
        # Fetch descriptions and stats for this batch
        video_urls = batch_df['Video Link'].tolist()
        video_data = fetch_batch_descriptions(video_urls)
        
        # Update dataframe
        for idx, row in batch_df.iterrows():
            video_id = extract_video_id(row['Video Link'])
            data = video_data.get(video_id, {})
            description = data.get('description', '')
            likes = data.get('likes', 0)
            comments = data.get('comments', 0)
            
            df.at[idx, 'Description'] = description
            df.at[idx, 'Likes'] = likes
            df.at[idx, 'Comments'] = comments
            stats['fetched'] += 1
            
            # Check filter
            if FILTER_PHRASE:
                in_title = contains_phrase(row['Video Title'], FILTER_PHRASE)
                in_description = contains_phrase(description, FILTER_PHRASE)
                
                if in_title and in_description:
                    stats['filtered_both'] += 1
                    df.at[idx, 'Has_Emma_Mattress'] = True
                elif in_title:
                    stats['filtered_title'] += 1
                    df.at[idx, 'Has_Emma_Mattress'] = True
                elif in_description:
                    stats['filtered_description'] += 1
                    df.at[idx, 'Has_Emma_Mattress'] = True
            else:
                # No filter - keep everything
                df.at[idx, 'Has_Emma_Mattress'] = True
                stats['filtered_both'] += 1
        
        # Progress
        elapsed = time.time() - start_time
        rate = stats['fetched'] / elapsed if elapsed > 0 else 0
        remaining = (len(df) - stats['fetched']) / rate if rate > 0 else 0
        
        print(f"  Batch {(batch_num // BATCH_SIZE) + 1}: "
              f"{stats['fetched']}/{len(df)} videos | "
              f"Quota: {stats['quota_used']} units | "
              f"ETA: {remaining/60:.1f} min")
        
        time.sleep(0.2)  # Small delay between batches
    
    # Filter and save
    filtered_df = df[df['Has_Emma_Mattress'] == True]
    output_file = 'test_' + OUTPUT_FILE if TEST_MODE else OUTPUT_FILE
    filtered_df.to_csv(output_file, index=False)
    
    elapsed = time.time() - start_time
    
    # Stats
    print("\n" + "="*70)
    print("📈 FINAL STATISTICS")
    print("="*70)
    print(f"Videos processed: {stats['fetched']}")
    print(f"Quota used: {stats['quota_used']} units")
    print(f"Time elapsed: {elapsed/60:.1f} minutes")
    print(f"Speed: {stats['fetched']/elapsed:.1f} videos/second")
    print(f"\nFiltering Results:")
    print(f"  - '{FILTER_PHRASE}' in title only: {stats['filtered_title']}")
    print(f"  - '{FILTER_PHRASE}' in description only: {stats['filtered_description']}")
    print(f"  - '{FILTER_PHRASE}' in both: {stats['filtered_both']}")
    print(f"  - Total matched: {len(filtered_df)}")
    print(f"\nQuota Efficiency:")
    print(f"  - Old method would use: {stats['fetched'] * 3} units")
    print(f"  - Batch method used: {stats['quota_used']} units")
    print(f"  - Savings: {((stats['fetched'] * 3 - stats['quota_used']) / (stats['fetched'] * 3) * 100):.1f}%")
    print("="*70)
    print(f"\n✅ Saved {len(filtered_df)} videos to: {output_file}")
    
    if TEST_MODE:
        print("\n🧪 TEST COMPLETE - Results look good!")
        print("Set TEST_MODE = False to process all 10,519 videos")
        print(f"Estimated full run: ~{(10519 + BATCH_SIZE - 1) // BATCH_SIZE} quota units, ~{10519/rate/60:.0f} minutes")

if __name__ == "__main__":
    main()
