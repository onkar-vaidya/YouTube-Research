
import os
import sys
import subprocess
import time
import random

# List of 1 Missing Video ID
VIDEO_IDS = [
    "GxshNY1Ixac"
]

def install_ytdlp():
    print("Checking yt-dlp...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-U", "--pre", "yt-dlp"])
    except Exception as e:
        print(f"Failed to install yt-dlp: {e}")
        sys.exit(1)

def download_audio(video_id):
    url = f"https://www.youtube.com/watch?v={video_id}"
    output = f"{video_id}.m4a"
    
    if os.path.exists(output) and os.path.getsize(output) > 0:
        print(f"[SKIP] {video_id} exists")
        return True

    cmd = [
        sys.executable, "-m", "yt_dlp",
        "-f", "bestaudio[ext=m4a]/bestaudio",
        "-o", output,
        "--no-playlist",
        "--ignore-errors",
        "--no-check-certificate",
        # Use Android client to bypass n-challenge if web fails (uncomment if needed)
        # "--extractor-args", "youtube:player_client=android", 
        url
    ]
    
    print(f"[DOWNLOADING] {video_id}...")
    try:
        for i in range(3):
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode == 0:
                print(f"[OK] {video_id}")
                return True
            else:
                print(f"  Retry {i+1}/3... {res.stderr[:50]}...")
                time.sleep(5)
    except Exception as e:
        print(f"[ERR] {e}")
        
    return False

if __name__ == "__main__":
    install_ytdlp()
    print(f"Downloading {len(VIDEO_IDS)} videos...")
    
    for i, vid in enumerate(VIDEO_IDS, 1):
        download_audio(vid)
        if i % 5 == 0:
            print(f"--- Processed {i}/{len(VIDEO_IDS)} ---")
            
    print("\nDone! Copy these files back to your main laptop.")
