#!/usr/bin/env python3
"""
Fetch YouTube video descriptions using YouTube Data API v3.
Rotates through multiple API keys to maximize quota.
Filters for "emma mattress" in title OR description.
"""

import pandas as pd
import requests
import time
import json
from datetime import datetime

# API KEYS - You will add your 5 keys here
API_KEYS = [
    "AIzaSyALFo-nmWGq_ddLwzwvhgM98nxvaWVygVg",
    "AIzaSyCVCOsCFbZXetUfJvLA6kYS0aZmineTH9w",
    "AIzaSyBpS1vmjPSM1jsy-aLLjaCEvKxYngzuzUQ",
    "AIzaSyCM2W7G5qDl1zuiYy-cBPnPfJjcGBg6OCw",
    "AIzaSyDfofpgC3-QNricm7uW5DIygv-aZeSDI4o"
]

# Configuration
INPUT_FILE = 'emma_mattress_videos_2026-02-04_16-33-45.csv'  # All 10,519 videos
OUTPUT_FILE = 'emma_mattress_with_descriptions.csv'
FILTER_PHRASE = "emma mattress"  # Filter for this in title OR description
TEST_MODE = False  # Set to False for full run
TEST_LIMIT = 10  # Number of videos to test with

# Stats tracking
stats = {
    'total': 0,
    'fetched': 0,
    'errors': 0,
    'quota_used': 0,
    'filtered_title': 0,
    'filtered_description': 0,
    'filtered_both': 0
}

# Current API key index
current_key_index = 0

def get_current_api_key():
    """Get current API key."""
    return API_KEYS[current_key_index % len(API_KEYS)]

def rotate_api_key():
    """Switch to next API key."""
    global current_key_index
    current_key_index += 1
    print(f"  🔄 Rotating to API key #{current_key_index % len(API_KEYS) + 1}")

def extract_video_id(url):
    """Extract video ID from YouTube URL."""
    if 'v=' in url:
        return url.split('v=')[1].split('&')[0]
    elif 'youtu.be/' in url:
        return url.split('youtu.be/')[1].split('?')[0]
    return None

def fetch_video_description(video_url):
    """Fetch video description using YouTube Data API v3."""
    video_id = extract_video_id(video_url)
    if not video_id:
        return None
    
    api_key = get_current_api_key()
    url = f"https://www.googleapis.com/youtube/v3/videos?part=snippet&id={video_id}&key={api_key}"
    
    try:
        response = requests.get(url, timeout=10)
        stats['quota_used'] += 3  # Each video.list call = 3 units
        
        if response.status_code == 403:
            # Quota exceeded for this key, rotate
            print(f"  ⚠️  API key #{current_key_index % len(API_KEYS) + 1} quota exceeded")
            rotate_api_key()
            # Retry with new key
            return fetch_video_description(video_url)
        
        if response.status_code == 200:
            data = response.json()
            if 'items' in data and len(data['items']) > 0:
                description = data['items'][0]['snippet'].get('description', '')
                return description
        
        return None
        
    except Exception as e:
        print(f"  ❌ Error fetching {video_id}: {e}")
        return None

def contains_phrase(text, phrase):
    """Check if text contains phrase (case-insensitive)."""
    if not text:
        return False
    return phrase.lower() in text.lower()

def main():
    global TEST_MODE
    
    print("="*70)
    print("YouTube Description Fetcher with API Key Rotation")
    print("="*70)
    print(f"Input file: {INPUT_FILE}")
    print(f"Filter phrase: '{FILTER_PHRASE}' (title OR description)")
    print(f"API keys configured: {len([k for k in API_KEYS if not k.startswith('YOUR')])}")
    print(f"Test mode: {'ON' if TEST_MODE else 'OFF'}")
    print("="*70)
    
    # Check API keys
    valid_keys = [k for k in API_KEYS if not k.startswith('YOUR')]
    if len(valid_keys) == 0:
        print("\n❌ ERROR: No valid API keys configured!")
        print("Please edit the script and add your YouTube Data API v3 keys.")
        return
    
    print(f"\n✅ Using {len(valid_keys)} API key(s)")
    
    # Read input CSV
    print(f"\n📖 Reading {INPUT_FILE}...")
    df = pd.read_csv(INPUT_FILE)
    stats['total'] = len(df)
    
    if TEST_MODE:
        df = df.head(TEST_LIMIT)
        print(f"🧪 TEST MODE: Processing only {len(df)} videos")
    
    print(f"Total videos to process: {len(df)}")
    
    # Add description column
    df['Description'] = ''
    df['Has_Emma_Mattress'] = False
    
    print(f"\n🚀 Starting to fetch descriptions...\n")
    start_time = time.time()
    
    for idx, row in df.iterrows():
        video_url = row['Video Link']
        video_title = row['Video Title']
        
        # Fetch description
        description = fetch_video_description(video_url)
        stats['fetched'] += 1
        
        if description is None:
            stats['errors'] += 1
            description = ''
        
        df.at[idx, 'Description'] = description
        
        # Check if video matches filter
        in_title = contains_phrase(video_title, FILTER_PHRASE)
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
        
        # Progress
        if (idx + 1) % 10 == 0:
            elapsed = time.time() - start_time
            rate = stats['fetched'] / elapsed
            remaining = (len(df) - stats['fetched']) / rate if rate > 0 else 0
            print(f"  Progress: {stats['fetched']}/{len(df)} | "
                  f"Quota: {stats['quota_used']} units | "
                  f"ETA: {remaining/60:.1f} min")
        
        # Rate limiting - be nice to API
        time.sleep(0.1)
    
    # Filter results
    filtered_df = df[df['Has_Emma_Mattress'] == True]
    
    # Save results
    if TEST_MODE:
        output_file = 'test_' + OUTPUT_FILE
    else:
        output_file = OUTPUT_FILE
    
    filtered_df.to_csv(output_file, index=False)
    
    elapsed = time.time() - start_time
    
    # Final stats
    print("\n" + "="*70)
    print("📈 FINAL STATISTICS")
    print("="*70)
    print(f"Videos processed: {stats['fetched']}")
    print(f"Errors: {stats['errors']}")
    print(f"Quota used: {stats['quota_used']} units")
    print(f"Time elapsed: {elapsed/60:.1f} minutes")
    print(f"\nFiltering Results:")
    print(f"  - '{FILTER_PHRASE}' in title only: {stats['filtered_title']}")
    print(f"  - '{FILTER_PHRASE}' in description only: {stats['filtered_description']}")
    print(f"  - '{FILTER_PHRASE}' in both: {stats['filtered_both']}")
    print(f"  - Total matched: {len(filtered_df)}")
    print("="*70)
    print(f"\n✅ Saved {len(filtered_df)} filtered videos to: {output_file}")
    
    if TEST_MODE:
        print("\n🧪 TEST MODE COMPLETE")
        print("If results look good, set TEST_MODE = False and run again for full dataset")

if __name__ == "__main__":
    main()
