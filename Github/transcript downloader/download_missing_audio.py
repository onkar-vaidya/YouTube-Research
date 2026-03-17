import subprocess
import os
import sys

# Configuration
INPUT_FILE = "missing_transcripts_ids.txt"
OUTPUT_DIR = "missing_audios"

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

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
        # "--progress", # Optional: can clarify output if removed or kept
        url
    ]
    
    print(f"[DOWNLOADING] {video_id}...")
    
    try:
        # Using capture_output=False to show progress to user if run in terminal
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
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found!")
        return
    
    # Read video IDs
    video_ids = []
    with open(INPUT_FILE, "r") as f:
        for line in f:
            line = line.strip()
            # Basic validation: ignore comments or empty lines, or lines with spaces if not ID
            if line and not line.startswith("#"):
                 # Extract ID if it's a URL or just take the line
                if "v=" in line:
                    line = line.split("v=")[1].split("&")[0]
                elif "youtu.be/" in line:
                    line = line.split("youtu.be/")[1].split("?")[0]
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
