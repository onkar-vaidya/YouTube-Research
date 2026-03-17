import csv
import json
import subprocess
import os
import concurrent.futures
import threading
import time

INPUT_CSV = "sleep_content_opportunities.csv"
OUTPUT_FILE = "sleep_comments_opportunities.jsonl"
LOG_FILE = "fetcher_ytdlp.log"
MAX_WORKERS = 4  # Adjust based on system capabilities and network

# Setup logging
import logging
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
console = logging.StreamHandler()
console.setLevel(logging.INFO)
logging.getLogger("").addHandler(console)
logger = logging.getLogger(__name__)

def get_video_id(url):
    """Extracts video ID from URL (simple version)."""
    if "v=" in url:
        return url.split("v=")[1].split("&")[0]
    elif "youtu.be" in url:
        return url.split("/")[-1].split("?")[0]
    return url

def fetch_comments_for_video(video_link, video_id):
    """
    Uses yt-dlp to fetch comments.
    Returns a list of comment dictionaries or None on failure.
    """
    cmd = [
        "yt-dlp",
        "--write-comments",
        "--dump-json",
        "--no-playlist",
        "--skip-download",
        video_link
    ]
    
    try:
        logger.info(f"Fetching comments for {video_id}...")
        # Capture logic: yt-dlp --dump-json prints JSON to stdout. 
        # Comments are inside the 'comments' key in that JSON.
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        
        comments = data.get("comments")
        if not comments:
            logger.warning(f"No comments found for {video_id}")
            return []
            
        # Simplify/Extract relevant fields to match previous format roughly
        processed_comments = []
        for c in comments:
            processed_comments.append({
                "video_id": video_id,
                "comment_id": c.get("id"),
                "parent_id": c.get("parent"), # yt-dlp uses 'parent' field for replies, usually 'root' or None for top-level
                "author": c.get("author"),
                "text": c.get("text"),
                "like_count": c.get("like_count"),
                "published_at": c.get("timestamp"), # typically unix timestamp
                "is_favorited": c.get("is_favorited"),
                "author_is_uploader": c.get("author_is_uploader"),
            })
            
        logger.info(f"Successfully fetched {len(processed_comments)} comments for {video_id}")
        return processed_comments

    except subprocess.CalledProcessError as e:
        logger.error(f"Error fetching {video_id}: {e.stderr}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error for {video_id}: {e}")
        return None

def main():
    # Read CSV
    videos = []
    if not os.path.exists(INPUT_CSV):
        logger.error(f"Input file {INPUT_CSV} not found.")
        return

    with open(INPUT_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("video_link"):
                videos.append(row)

    logger.info(f"Found {len(videos)} videos to process.")

    # Check for existing processed IDs to resume (optional but good)
    processed_ids = set()
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    data = json.loads(line)
                    processed_ids.add(data.get("video_id"))
                except:
                    pass
    logger.info(f"Already processed {len(processed_ids)} videos.")

    videos_to_process = [v for v in videos if get_video_id(v["video_link"]) not in processed_ids]
    logger.info(f"Remaining videos to process: {len(videos_to_process)}")

    # ThreadPool execution
    lock = threading.Lock()
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_map = {}
        for video in videos_to_process:
            link = video["video_link"]
            vid = get_video_id(link)
            future = executor.submit(fetch_comments_for_video, link, vid)
            future_map[future] = vid

        for future in concurrent.futures.as_completed(future_map):
            vid = future_map[future]
            results = future.result()
            
            if results:
                # Write to file immediately with lock
                with lock, open(OUTPUT_FILE, "a", encoding="utf-8") as f:
                    for comment in results:
                        f.write(json.dumps(comment) + "\n")
            
            # Simple progress log
            logger.info(f"Finished processing {vid}")

    logger.info("All tasks completed.")

if __name__ == "__main__":
    main()
