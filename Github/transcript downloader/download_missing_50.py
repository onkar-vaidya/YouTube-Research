import subprocess
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

INPUT_FILE = "missing_50_links.txt"
OUTPUT_DIR = "missing_50_audio"
COOKIE_FILE = "www.youtube.com_cookies.txt"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def extract_id(url):
    m = re.search(r'v=([A-Za-z0-9_-]+)', url)
    return m.group(1) if m else url.strip()

def download_audio(video_id):
    output_path = f"{OUTPUT_DIR}/{video_id}.m4a"
    
    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        return ("SKIP", video_id)

    url = f"https://www.youtube.com/watch?v={video_id}"
    
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "-f", "bestaudio[ext=m4a]/bestaudio",
        "-o", output_path,
        "--no-playlist",
        "--quiet",
        "--no-check-certificate",
    ]
    
    if os.path.exists(COOKIE_FILE):
        cmd.extend(["--cookies", COOKIE_FILE])
    
    cmd.append(url)
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode == 0 and os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            return ("OK", video_id)
        else:
            return ("FAIL", video_id, result.stderr[:120])
    except Exception as e:
        return ("ERROR", video_id, str(e))

def main():
    with open(INPUT_FILE) as f:
        lines = [l.strip() for l in f if l.strip()]
    
    video_ids = [extract_id(l) for l in lines]
    
    print(f"FAST AUDIO DOWNLOADER - {len(video_ids)} videos (5 parallel)\n")
    
    success = 0
    skipped = 0
    failed = []
    done = 0
    
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(download_audio, vid): vid for vid in video_ids}
        for future in as_completed(futures):
            done += 1
            result = future.result()
            if result[0] == "OK":
                success += 1
                print(f"[{done}/{len(video_ids)}] OK: {result[1]}")
            elif result[0] == "SKIP":
                skipped += 1
                print(f"[{done}/{len(video_ids)}] SKIP: {result[1]}")
            else:
                failed.append(result[1])
                err = result[2] if len(result) > 2 else ""
                print(f"[{done}/{len(video_ids)}] FAIL: {result[1]} - {err}")
    
    print(f"\nDone: {success} downloaded, {skipped} skipped, {len(failed)} failed")
    if failed:
        print("Failed:")
        for v in failed:
            print(f"  - {v}")

if __name__ == "__main__":
    main()
