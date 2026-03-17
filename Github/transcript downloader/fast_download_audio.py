import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

# Configuration
INPUT_FILE = "video_ids.txt"
OUTPUT_DIR = "audio"
MAX_WORKERS = 8  # Number of parallel downloads

def get_video_ids():
    ids = []
    if os.path.exists(INPUT_FILE):
        with open(INPUT_FILE, "r") as f:
            for line in f:
                line = line.strip()
                if len(line) == 11 and not line.startswith("Video ID"):
                    ids.append(line)
    return list(set(ids))

def download_single(video_id):
    output_path = f"{OUTPUT_DIR}/{video_id}.m4a"
    
    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        return f"[SKIP] {video_id}"
        
    url = f"https://www.youtube.com/watch?v={video_id}"
    cmd = [
        "yt-dlp",
        "-f", "bestaudio[ext=m4a]/bestaudio",
        "-o", output_path,
        "--no-playlist",
        "--quiet",
        "--no-warnings",
        url
    ]
    
    try:
        subprocess.run(cmd, check=True, timeout=300)
        return f"[DONE] {video_id}"
    except Exception as e:
        return f"[FAIL] {video_id}"

def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    ids = get_video_ids()
    print(f"Starting parallel download for {len(ids)} videos with {MAX_WORKERS} workers...")
    
    completed = 0
    total = len(ids)
    
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        for result in executor.map(download_single, ids):
            completed += 1
            print(f"[{completed}/{total}] {result}")

if __name__ == "__main__":
    main()
