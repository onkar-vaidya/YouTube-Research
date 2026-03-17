import asyncio
import aiohttp
import json
import os
import time
import logging
from urllib.parse import urlparse, parse_qs
from collections import deque
from typing import List, Dict, Set, Optional

# --- CONFIGURATION ---

# 🚨 REPLACE THESE WITH YOUR ACTUAL API KEYS 🚨
API_KEYS = [
    "AIzaSyALFo-nmWGq_ddLwzwvhgM98nxvaWVygVg",
    "AIzaSyDfofpgC3-QNricm7uW5DIygv-aZeSDI4o",
    "AIzaSyCVCOsCFbZXetUfJvLA6kYS0aZmineTH9w",
    "AIzaSyCM2W7G5qDl1zuiYy-cBPnPfJjcGBg6OCw",
    "AIzaSyBpS1vmjPSM1jsy-aLLjaCEvKxYngzuzUQ"
]

INPUT_FILE = "new.txt"
OUTPUT_FILE = "comments_from_txt.jsonl"
PROGRESS_FILE = "fetch_progress_txt.json"

MAX_REQUESTS_PER_KEY = 1600
GLOBAL_CONCURRENCY = 20
KEY_CONCURRENCY = 4  # Max concurrent requests per key

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("fetcher_txt.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# --- STATE MANAGEMENT ---

class KeyManager:
    def __init__(self, keys: List[str]):
        self.keys = []
        for k in keys:
            self.keys.append({
                "key": k,
                "usage": 0,
                "active": True,
                "semaphore": asyncio.Semaphore(KEY_CONCURRENCY)
            })
        self.current_index = 0
        self.lock = asyncio.Lock()

    async def get_key_context(self):
        """Returns a context manager that provides a key and handles usage counting."""
        async with self.lock:
            start_index = self.current_index
            while True:
                key_data = self.keys[self.current_index]
                self.current_index = (self.current_index + 1) % len(self.keys)
                
                if key_data["active"] and key_data["usage"] < MAX_REQUESTS_PER_KEY:
                    return key_data
                
                if self.current_index == start_index:
                    # All keys exhausted or inactive
                    logger.error("All API keys are exhausted or inactive!")
                    raise Exception("QuotaExhausted")

    def mark_key_inactive(self, key_str: str):
        for k in self.keys:
            if k["key"] == key_str:
                k["active"] = False
                logger.warning(f"Key {key_str[:6]}... marked inactive.")

    def increment_usage(self, key_str: str):
        for k in self.keys:
            if k["key"] == key_str:
                k["usage"] += 1

class ProgressManager:
    def __init__(self, filepath: str):
        self.filepath = filepath
        self.data = {} # {video_id: {"status": "done" | "partial", "nextPageToken": ...}}
        self.load()

    def load(self):
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r") as f:
                    self.data = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load progress: {e}")

    def save(self):
        try:
            with open(self.filepath, "w") as f:
                json.dump(self.data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save progress: {e}")

    def is_done(self, video_id):
        return self.data.get(video_id, {}).get("status") == "done"

    def update(self, video_id, status, token=None):
        self.data[video_id] = {"status": status, "nextPageToken": token}

# --- FETCHER LOGIC ---

def extract_video_id(url):
    try:
        url = url.strip()
        if "v=" in url:
            return parse_qs(urlparse(url).query)['v'][0]
        elif "youtu.be" in url:
            return url.split("/")[-1]
        elif "shorts" in url:
            return url.split("/")[-1]
    except:
        return None
    return None

async def fetch_url(session, url, params, key_data, retry=0):
    request_url = f"{url}&key={key_data['key']}"
    
    async with key_data["semaphore"]: # Limit concurrency per key
        try:
            async with session.get(url, params={**params, "key": key_data["key"]}) as response:
                key_data["usage"] += 1
                
                if response.status == 200:
                    return await response.json()
                
                elif response.status in [403, 429]:
                    text = await response.text()
                    if "quotaExceeded" in text:
                        logger.warning(f"Key {key_data['key'][:6]}... quota exceeded.")
                        return "QUOTA_EXCEEDED"
                    elif "commentsDisabled" in text:
                        return "COMMENTS_DISABLED"
                    else:
                        logger.warning(f"Rate limited (403/429) on key {key_data['key'][:6]}... Retry {retry}. Body: {text}")
                        if retry < 3:
                            await asyncio.sleep(2 ** retry)
                            return "RETRY"
                        return "ERROR"
                        
                elif response.status >= 500:
                    logger.warning(f"Server error {response.status}. Retry {retry}")
                    if retry < 3:
                        await asyncio.sleep(2 ** retry)
                        return "RETRY"
                    return "ERROR"
                    
                elif response.status == 404:
                    return "NOT_FOUND" # Video deleted/private
                    
                else:
                    logger.error(f"HTTP {response.status} for {url}")
                    return "ERROR"
                    
        except Exception as e:
            logger.error(f"Network error: {e}")
            return "ERROR"

async def process_video(session, video_id, key_manager, progress_manager, writer_queue):
    if progress_manager.is_done(video_id):
        return

    logger.info(f"Starting video {video_id}")
    
    entry = progress_manager.data.get(video_id, {})
    next_page_token = entry.get("nextPageToken")
    
    base_url = "https://www.googleapis.com/youtube/v3/commentThreads"
    
    while True:
        try:
            key_data = await key_manager.get_key_context()
        except Exception:
             logger.critical("Aborting: No working keys.")
             return

        params = {
            "part": "snippet,replies",
            "videoId": video_id,
            "maxResults": 100,
            "textFormat": "plainText"
        }
        if next_page_token:
            params["pageToken"] = next_page_token

        result = await fetch_url(session, base_url, params, key_data)

        if result == "QUOTA_EXCEEDED":
            key_manager.mark_key_inactive(key_data["key"])
            continue 
        elif result == "RETRY":
            continue 
        elif result == "ERROR":
            logger.error(f"Failed to fetch comments for {video_id}")
            break
        elif result == "NOT_FOUND" or result == "COMMENTS_DISABLED":
            logger.info(f"Video {video_id} not found or comments disabled.")
            progress_manager.update(video_id, "done")
            return

        items = result.get("items", [])
        if not items:
            progress_manager.update(video_id, "done")
            break

        comments_to_save = []
        
        for item in items:
            top_comment = item["snippet"]["topLevelComment"]["snippet"]
            top_id = item["id"]
            
            comments_to_save.append({
                "video_id": video_id,
                "comment_id": top_id,
                "parent_id": None,
                "author": top_comment.get("authorDisplayName"),
                "text": top_comment.get("textDisplay"),
                "like_count": top_comment.get("likeCount"),
                "published_at": top_comment.get("publishedAt"),
                "reply_count": item["snippet"]["totalReplyCount"]
            })

            reply_count = item["snippet"]["totalReplyCount"]
            if reply_count > 0:
                raw_replies = item.get("replies", {}).get("comments", [])
                
                for rep in raw_replies:
                    rep_snip = rep["snippet"]
                    comments_to_save.append({
                        "video_id": video_id,
                        "comment_id": rep["id"],
                        "parent_id": top_id,
                        "author": rep_snip.get("authorDisplayName"),
                        "text": rep_snip.get("textDisplay"),
                        "like_count": rep_snip.get("likeCount"),
                        "published_at": rep_snip.get("publishedAt"),
                        "reply_count": 0
                    })
                
                if len(raw_replies) < reply_count:
                    await fetch_replies(session, top_id, video_id, key_manager, writer_queue)

        if comments_to_save:
            await writer_queue.put(comments_to_save)

        next_page_token = result.get("nextPageToken")
        if not next_page_token:
            progress_manager.update(video_id, "done")
            break
        else:
            progress_manager.update(video_id, "partial", next_page_token)


async def fetch_replies(session, parent_id, video_id, key_manager, writer_queue):
    base_url = "https://www.googleapis.com/youtube/v3/comments"
    page_token = None
    
    while True:
        try:
            key_data = await key_manager.get_key_context()
        except:
            return

        params = {
            "part": "snippet",
            "parentId": parent_id,
            "maxResults": 100,
            "textFormat": "plainText"
        }
        if page_token:
            params["pageToken"] = page_token

        result = await fetch_url(session, base_url, params, key_data)

        if result == "QUOTA_EXCEEDED":
            key_manager.mark_key_inactive(key_data["key"])
            continue
        elif result in ["RETRY", "ERROR", "NOT_FOUND"]:
            break

        items = result.get("items", [])
        if not items:
            break
            
        comments_to_save = []
        for item in items:
            snip = item["snippet"]
            comments_to_save.append({
                "video_id": video_id,
                "comment_id": item["id"],
                "parent_id": parent_id,
                "author": snip.get("authorDisplayName"),
                "text": snip.get("textDisplay"),
                "like_count": snip.get("likeCount"),
                "published_at": snip.get("publishedAt"),
                "reply_count": 0
            })
        
        if comments_to_save:
            await writer_queue.put(comments_to_save)

        page_token = result.get("nextPageToken")
        if not page_token:
            break

async def writer_worker(queue, filename):
    """Writes fetched comments to disk."""
    with open(filename, "a", encoding="utf-8") as f:
        while True:
            batch = await queue.get()
            if batch is None:
                queue.task_done()
                break
            
            for comment in batch:
                f.write(json.dumps(comment) + "\n")
            f.flush()
            queue.task_done()

async def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found.")
        return

    video_ids = []
    with open(INPUT_FILE, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.strip():
                vid = extract_video_id(line)
                if vid:
                    video_ids.append(vid)
    
    unique_ids = list(dict.fromkeys(video_ids))
    print(f"Found {len(unique_ids)} unique videos.")

    key_manager = KeyManager(API_KEYS)
    progress_manager = ProgressManager(PROGRESS_FILE)
    
    write_queue = asyncio.Queue()
    writer_task = asyncio.create_task(writer_worker(write_queue, OUTPUT_FILE))

    sem = asyncio.Semaphore(GLOBAL_CONCURRENCY)

    connector = aiohttp.TCPConnector(ssl=False)
    async with aiohttp.ClientSession(connector=connector) as session:
        tasks = []
        for vid in unique_ids:
            if progress_manager.is_done(vid):
                continue
                
            async def worker(v):
                async with sem:
                    await process_video(session, v, key_manager, progress_manager, write_queue)
                    progress_manager.save() 

            tasks.append(asyncio.create_task(worker(vid)))
        
        if not tasks:
            print("All videos processed.")
        else:
            print(f"Starting processing for {len(tasks)} videos...")
            done_count = 0
            for f in asyncio.as_completed(tasks):
                await f
                done_count += 1
                if done_count % 10 == 0:
                    print(f"Progress: {done_count}/{len(tasks)} videos completed this session.")
    
    await write_queue.put(None)
    await writer_task
    progress_manager.save()
    print("Done.")

if __name__ == "__main__":
    asyncio.run(main())
