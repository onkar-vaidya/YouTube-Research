#!/usr/bin/env python3
"""
Verification script with cookie support for personalized results.
"""

import subprocess
import json

TEST_KEYWORDS = [
    "emma mattress review",
    "emma hybrid mattress unboxing",
]

COOKIE_FILE = "www.youtube.com_cookies.txt"

def fetch_videos_for_keyword(keyword, max_results=10):
    """Fetch top videos using yt-dlp with cookies."""
    print(f"\n{'='*70}")
    print(f"🔍 Keyword: '{keyword}'")
    print(f"{'='*70}")
    
    cmd = [
        'yt-dlp',
        f'ytsearch{max_results}:{keyword}',
        '--cookies', COOKIE_FILE,  # Use your cookies!
        '--dump-json',
        '--no-warnings',
        '--quiet'
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        if result.returncode != 0:
            print(f"❌ Error: {result.stderr}")
            return []
        
        videos = []
        for line in result.stdout.strip().split('\n'):
            if line:
                try:
                    data = json.loads(line)
                    videos.append({
                        'rank': len(videos) + 1,
                        'title': data.get('title', 'N/A'),
                        'channel': data.get('uploader', 'N/A'),
                        'views': data.get('view_count', 0),
                        'url': f"https://www.youtube.com/watch?v={data.get('id', '')}"
                    })
                except:
                    continue
        
        return videos
        
    except subprocess.TimeoutExpired:
        print("⏱️ Timeout!")
        return []
    except Exception as e:
        print(f"❌ Error: {e}")
        return []

def display_results(videos):
    """Display results."""
    if not videos:
        print("⚠️ No videos found!\n")
        return
    
    print(f"\n📹 Found {len(videos)} videos:\n")
    
    for v in videos:
        print(f"Rank {v['rank']}: {v['title']}")
        print(f"  Channel: {v['channel']}")
        print(f"  Views: {v['views']:,}")
        print(f"  URL: {v['url']}")
        print()

def main():
    print("\n" + "="*70)
    print("🧪 yt-dlp Accuracy Check (With Cookies)")
    print("="*70)
    print("\nUsing your cookies for personalized results.\n")
    
    input("Press ENTER to start...")
    
    for keyword in TEST_KEYWORDS:
        videos = fetch_videos_for_keyword(keyword, max_results=10)
        display_results(videos)
        
        print("\n" + "-"*70)
        response = input("✅ Match YouTube? (yes/no/quit): ").strip().lower()
        
        if response in ['quit', 'q']:
            break
        elif response in ['no', 'n']:
            print("⚠️ Still a mismatch. YouTube's algorithm is highly dynamic.")
        else:
            print("✅ Match!")
    
    print("\n🏁 Done!")

if __name__ == "__main__":
    main()
