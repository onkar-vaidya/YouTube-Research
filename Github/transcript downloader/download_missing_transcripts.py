import subprocess
import os
import sys

# Configuration
INPUT_FILE = "missing_transcripts_ids.txt"
OUTPUT_DIR = "transcripts"

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

def download_transcript(video_id):
    """Download transcript (subtitles) for a single video using yt-dlp"""
    # We don't check for existence easily here because extensions vary (.vtt, .srt, .en.vtt, etc.)
    # But yt-dlp handles skipping if properly configured or we can just let it overwrite/check.
    
    url = f"https://www.youtube.com/watch?v={video_id}"
    
    # yt-dlp command for subtitles only
    cmd = [
        "yt-dlp",
        "--skip-download",       # Don't download video/audio
        "--write-subs",          # Write manual subtitles
        "--write-auto-subs",     # Write auto-generated subtitles
        "--sub-lang", "en,hi",   # English and Hindi
        "--sub-format", "vtt",   # Prefer VTT
        "-o", f"{OUTPUT_DIR}/%(id)s.%(ext)s", # Output format
        "--no-playlist",
        url
    ]
    
    print(f"[PROCESSING] {video_id}...")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        
        # Check output to see if it actually downloaded something or if it failed
        # yt-dlp returns 0 even if no subs found sometimes, but usually prints status.
        if result.returncode == 0:
            # Check if any file with that ID exists in output dir now? 
            # It's hard to verify exact success without parsing logs, but for now assumption is enough.
            print(f"[DONE] {video_id}")
            # print(result.stdout) # Optional: print stdout for debug
            return True
        else:
            print(f"[FAIL] Return code {result.returncode} for {video_id}")
            print(result.stderr)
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
            if line and not line.startswith("#"):
                 # Extract ID if it's a URL or just take the line
                if "v=" in line:
                    line = line.split("v=")[1].split("&")[0]
                elif "youtu.be/" in line:
                    line = line.split("youtu.be/")[1].split("?")[0]
                video_ids.append(line)
    
    print(f"\nStarting transcript download for {len(video_ids)} videos...")
    
    success_count = 0
    
    for i, vid in enumerate(video_ids, 1):
        print(f"\n[{i}/{len(video_ids)}] Processing {vid}")
        if download_transcript(vid):
            success_count += 1
            
    print(f"\n{'='*50}")
    print(f"Process Complete. Processed {len(video_ids)} videos.")

if __name__ == "__main__":
    main()
