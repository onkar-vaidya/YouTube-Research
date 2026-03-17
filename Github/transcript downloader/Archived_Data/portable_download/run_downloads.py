import subprocess
import os
import sys

# Configuration
INPUT_FILE = "video_ids.txt"
OUTPUT_DIR = "audio_downloads"

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

def install_ytdlp():
    """Check if yt-dlp is installed, if not, try to install it."""
    try:
        subprocess.run(["yt-dlp", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        print("[SETUP] yt-dlp is already installed.")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("[SETUP] yt-dlp not found. Installing via pip...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "yt-dlp"])
            print("[SETUP] yt-dlp installed successfully.")
        except Exception as e:
            print(f"[ERROR] Could not install yt-dlp: {e}")
            print("Please install it manually: pip install yt-dlp")
            sys.exit(1)

def download_audio(video_id):
    """Download audio for a single video using yt-dlp"""
    output_path = os.path.join(OUTPUT_DIR, f"{video_id}.m4a")
    
    # Skip if already exists
    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        print(f"[SKIP] Already downloaded: {video_id}")
        return True
    
    url = f"https://www.youtube.com/watch?v={video_id}"
    
    # yt-dlp command for best audio (m4a preferred)
    cmd = [
        "yt-dlp",
        "-f", "bestaudio[ext=m4a]/bestaudio",
        "-o", output_path,
        "--no-playlist",
        "--progress",
        url
    ]
    
    print(f"[DOWNLOADING] {video_id}...")
    
    try:
        result = subprocess.run(cmd, capture_output=False, timeout=300)
        if result.returncode == 0 and os.path.exists(output_path):
            print(f"[SUCCESS] Downloaded: {video_id}")
            return True
        else:
            print(f"[FAIL] Return code {result.returncode} for {video_id}")
            return False
    except Exception as e:
        print(f"[ERROR] {video_id}: {e}")
        return False

def main():
    install_ytdlp()
    
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found!")
        print("Please make sure video_ids.txt is in the same folder.")
        return
    
    # Read video IDs
    video_ids = []
    with open(INPUT_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("Video ID"):
                video_ids.append(line)
    
    print(f"\nStarting download for {len(video_ids)} videos...")
    
    success = 0
    failed = []
    
    for i, vid in enumerate(video_ids, 1):
        print(f"\n[{i}/{len(video_ids)}] Processing {vid}")
        if download_audio(vid):
            success += 1
        else:
            failed.append(vid)
            
    print(f"\n{'='*50}")
    print(f"Download Complete")
    print(f"Success: {success}/{len(video_ids)}")
    
    if failed:
        print(f"\nFailed IDs ({len(failed)}):")
        for vid in failed:
            print(f"  - {vid}")

if __name__ == "__main__":
    main()
