import subprocess
import os

INPUT_FILE = "video_ids.txt"
OUTPUT_DIR = "audio_downloads"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def download_audio(video_id):
    """Download audio for a single video using yt-dlp
    Returns the path to the downloaded .m4a file if successful, otherwise None."""
    output_path = f"{OUTPUT_DIR}/{video_id}.m4a"
    
    # Skip if already exists
    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        print(f"[SKIP] Already downloaded: {video_id}")
        return output_path
    
    url = f"https://www.youtube.com/watch?v={video_id}"
    
    cmd = [
        "yt-dlp",
        "-f", "bestaudio[ext=m4a]/bestaudio",
        "-o", output_path,
        "--no-playlist",
        "--quiet",
        "--progress",
        url
    ]
    
    print(f"[DOWNLOADING] {video_id}...")
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode == 0 and os.path.exists(output_path):
            print(f"[SUCCESS] Downloaded: {video_id}")
            return output_path
        else:
            print(f"[FAIL] {video_id}: {result.stderr.strip()}")
            return None
    except subprocess.TimeoutExpired:
        print(f"[TIMEOUT] {video_id}")
        return None
    except Exception as e:
        print(f"[ERROR] {video_id}: {e}")
        return None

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
            # Assume each line is a video ID (11 chars)
            if len(line) == 11:
                video_ids.append(line)
    
    print(f"Found {len(video_ids)} video IDs to download\n")
    
    success = 0
    failed = []
    
    for vid in video_ids:
        if download_audio(vid):
            success += 1
        else:
            failed.append(vid)
    
    print(f"\n{'='*50}")
    print(f"Completed: {success}/{len(video_ids)} successful")
    
    if failed:
        print(f"\nFailed IDs ({len(failed)}):")
        for vid in failed:
            print(f"  - {vid}")

if __name__ == "__main__":
    main()
