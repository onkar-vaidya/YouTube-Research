import subprocess
import os
import time
import random

INPUT_FILE = "video_ids.txt"
OUTPUT_DIR = "audio_downloads"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def download_audio_robust(video_id):
    """Download audio using yt-dlp with anti-bot measures"""
    output_path = f"{OUTPUT_DIR}/{video_id}.m4a"
    
    # Check if file exists and has size
    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        print(f"[SKIP] Already downloaded: {video_id}")
        return True

    url = f"https://www.youtube.com/watch?v={video_id}"
    
    # Anti-bot arguments
    # Use python -m yt_dlp to ensure we reference the installed package
    import sys
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "-f", "bestaudio[ext=m4a]/bestaudio",
        "-o", output_path,
        "--no-playlist",
        "--quiet",
        "--progress",
        "--sleep-interval", "5",       # Wait at least 5s between requests
        "--max-sleep-interval", "15",  # Wait up to 15s
        "--referer", "https://www.google.com/",
        "--no-check-certificate",
        "--cookies", "www.youtube.com_cookies.txt",
        url
    ]
    
    print(f"[DOWNLOADING] {video_id}...")
    
    try:
        # Retry logic: Try up to 3 times
        for attempt in range(1, 4):
            if attempt > 1:
                wait_time = random.randint(30, 60)
                print(f"   -> Retrying in {wait_time}s (Attempt {attempt}/3)...")
                time.sleep(wait_time)
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            
            if result.returncode == 0 and os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                print(f"[SUCCESS] Downloaded: {video_id}")
                return True
            else:
                error_msg = result.stderr.strip()
                # If blocked, maybe wait longer?
                if "Sign in" in error_msg or "HTTP Error 429" in error_msg:
                    print(f"   -> Blocked/Rate limited: {error_msg[:100]}...")
                else:
                    print(f"   -> Error: {error_msg[:100]}...")
        
        print(f"[FAIL] Could not download {video_id} after 3 attempts")
        return False
        
    except Exception as e:
        print(f"[ERROR] {video_id}: {e}")
        return False

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found!")
        return
    
    video_ids = []
    with open(INPUT_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("Video ID"):
                continue
            if len(line) == 11:
                video_ids.append(line)
    
    print(f"=" * 60)
    print(f"ROBUST AUDIO DOWNLOADER - Processing {len(video_ids)} videos")
    print(f"Strategy: Slow & Steady (5-15s sleep between downloads)")
    print(f"=" * 60)
    
    success = 0
    failed = []
    
    for i, vid in enumerate(video_ids, 1):
        if download_audio_robust(vid):
            success += 1
        else:
            failed.append(vid)
        
        # Extra random pause every 10 videos (human-like break)
        if i % 10 == 0:
            pause = random.randint(10, 20)
            # print(f"[PAUSE] Taking a {pause}s break...")
            time.sleep(pause)
    
    print(f"\n{'='*60}")
    print(f"✅ Completed: {success}/{len(video_ids)} successful")
    
    if failed:
        print(f"\nFailed IDs ({len(failed)}):")
        for vid in failed:
            print(f"  - {vid}")

if __name__ == "__main__":
    main()
