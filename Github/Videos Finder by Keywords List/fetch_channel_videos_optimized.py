import requests
import pandas as pd
import time
import sys
import isodate

API_KEY = "AIzaSyALFo-nmWGq_ddLwzwvhgM98nxvaWVygVg"
CHANNEL_ID = "UCVhLjuXs5z5ZYJBxpeRbI1g"
OUTPUT_FILE = "northstar_academy_videos.csv"

def get_channel_uploads_playlist(channel_id):
    url = f"https://www.googleapis.com/youtube/v3/channels?part=contentDetails,snippet&id={channel_id}&key={API_KEY}"
    r = requests.get(url).json()
    items = r.get("items", [])
    if items:
        channel_name = items[0]["snippet"]["title"]
        print(f"Channel Name: {channel_name}")
        return items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    return None

def fetch_all_videos(playlist_id):
    videos = []
    page_token = ""
    print(f"Fetching all video IDs from playlist: {playlist_id}")
    while True:
        url = f"https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&playlistId={playlist_id}&maxResults=50&key={API_KEY}"
        if page_token:
            url += f"&pageToken={page_token}"
        r = requests.get(url).json()
        items = r.get("items", [])
        if not items:
            break
        for item in items:
            video_id = item["snippet"]["resourceId"]["videoId"]
            title = item["snippet"]["title"]
            published_at = item["snippet"]["publishedAt"]
            videos.append({
                "Video ID": video_id,
                "Title": title,
                "Published At": published_at,
            })
        print(f"Fetched {len(videos)} video IDs...")
        page_token = r.get("nextPageToken")
        if not page_token:
            break
    return videos

def fetch_video_stats(videos):
    print("Fetching video statistics in batches of 50...")
    video_dict = {v["Video ID"]: v for v in videos}
    video_ids = list(video_dict.keys())
    
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i:i+50]
        url = f"https://www.googleapis.com/youtube/v3/videos?part=statistics,contentDetails&id={','.join(batch)}&key={API_KEY}"
        r = requests.get(url).json()
        items = r.get("items", [])
        for item in items:
            vid = item["id"]
            stats = item.get("statistics", {})
            duration_iso = item.get("contentDetails", {}).get("duration", "")
            
            try:
                duration_sec = int(isodate.parse_duration(duration_iso).total_seconds())
            except:
                duration_sec = 0

            video_dict[vid]["Views"] = int(stats.get("viewCount", "0"))
            video_dict[vid]["Likes"] = int(stats.get("likeCount", "0"))
            video_dict[vid]["Comments"] = int(stats.get("commentCount", "0"))
            video_dict[vid]["Duration (Seconds)"] = duration_sec
            video_dict[vid]["URL"] = f"https://www.youtube.com/watch?v={vid}"
            
        print(f"Fetched stats for {min(i+50, len(video_ids))}/{len(video_ids)} videos...")
        
    return list(video_dict.values())

def main():
    playlist_id = get_channel_uploads_playlist(CHANNEL_ID)
    if not playlist_id:
        print("Could not find uploads playlist for the channel.")
        sys.exit(1)
        
    videos = fetch_all_videos(playlist_id)
    print(f"Total videos identified: {len(videos)}")
    
    videos_with_stats = fetch_video_stats(videos)
    
    df = pd.DataFrame(videos_with_stats)
    
    # Sort by views descending before saving
    df = df.sort_values(by="Views", ascending=False)
    
    # Export to both CSV and XLSX
    df.to_csv(OUTPUT_FILE, index=False)
    xlsx_file = OUTPUT_FILE.replace(".csv", ".xlsx")
    df.to_excel(xlsx_file, index=False)
    print(f"\nSaved all data to {OUTPUT_FILE} and {xlsx_file}!")

if __name__ == "__main__":
    main()
