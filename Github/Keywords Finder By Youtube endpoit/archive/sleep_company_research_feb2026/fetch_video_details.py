
import requests
import json
import os
import time
import argparse

# Configuration
API_KEY = "AIzaSyALFo-nmWGq_ddLwzwvhgM98nxvaWVygVg"
INPUT_LOG = "youtube_search_full_log.json"
OUTPUT_METRICS = "video_metrics.json"
BATCH_SIZE = 50  # Max allowed by YouTube API

def get_unique_videos():
    """Extract unique video IDs from the main search log."""
    if not os.path.exists(INPUT_LOG):
        print(f"❌ Input log {INPUT_LOG} not found.")
        return set()
    
    unique_ids = set()
    try:
        with open(INPUT_LOG, "r") as f:
            data = json.load(f)
            for kw, info in data.items():
                for result in info.get("results", []):
                    vid = result.get("video_id") or result.get("id")
                    if vid:
                        unique_ids.add(vid)
    except json.JSONDecodeError:
        print("⚠️ Log file might be incomplete or busy. Trying line-by-line recovery if needed, or just skipping.")
        return set()
    except Exception as e:
        print(f"❌ Error reading log: {e}")
        return set()
    
    return unique_ids

def fetch_batch_details(video_ids):
    """Fetch details for a batch of video IDs using YouTube Data API."""
    if not video_ids:
        return {}

    ids_string = ",".join(video_ids)
    url = f"https://www.googleapis.com/youtube/v3/videos?part=statistics,snippet&id={ids_string}&key={API_KEY}"
    
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"⚠️ API Error {response.status_code}: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Request failed: {e}")
        return None

def main():
    print("🚀 Starting Video Metrics Fetcher (API Mode)...")
    
    # 1. Load Existing Metrics
    metrics = {}
    if os.path.exists(OUTPUT_METRICS):
        try:
            with open(OUTPUT_METRICS, "r") as f:
                metrics = json.load(f)
            print(f"📂 Loaded {len(metrics)} existing metric records.")
        except:
            print("⚠️ Could not load existing metrics, starting fresh.")

    # 2. Identify Missing Videos
    print("🔍 Scanning search log for videos...")
    all_vids = get_unique_videos()
    to_fetch = [vid for vid in all_vids if vid not in metrics]
    
    print(f"📊 Found {len(all_vids)} total unique videos.")
    print(f"⚡ To fetch: {len(to_fetch)} videos.")
    
    if not to_fetch:
        print("✅ All videos already fetched!")
        return

    # 3. Fetch in Batches
    total_fetched = 0
    
    # Process in chunks of 50
    for i in range(0, len(to_fetch), BATCH_SIZE):
        batch = to_fetch[i : i + BATCH_SIZE]
        print(f"⏳ Fetching batch {i//BATCH_SIZE + 1} ({len(batch)} videos)...")
        
        data = fetch_batch_details(batch)
        
        if data and "items" in data:
            for item in data["items"]:
                vid = item["id"]
                stats = item.get("statistics", {})
                snippet = item.get("snippet", {})
                
                metrics[vid] = {
                    "video_id": vid,
                    "title": snippet.get("title", ""),
                    "channel_title": snippet.get("channelTitle", ""),
                    "published_at": snippet.get("publishedAt", ""),
                    "view_count": int(stats.get("viewCount", 0)),
                    "like_count": int(stats.get("likeCount", 0)),
                    "comment_count": int(stats.get("commentCount", 0)),
                    "fetched_at": time.time()
                }
            total_fetched += len(data["items"])
        else:
            print("⚠️ No data or error for this batch.")

        # Save periodically
        with open(OUTPUT_METRICS, "w") as f:
            json.dump(metrics, f, indent=2)
            
        # Respect rate limits (though 50/req is efficient)
        time.sleep(0.5)

    print(f"✅ Done! Fetched info for {total_fetched} videos.")
    print(f"💾 Saved to {OUTPUT_METRICS}")

if __name__ == "__main__":
    main()
