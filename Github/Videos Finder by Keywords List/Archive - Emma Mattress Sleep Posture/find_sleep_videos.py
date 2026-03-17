import yt_dlp
import pandas as pd
import time

# Top 10 High-Intent Keywords from the list
keywords = [
    "how to improve posture while sleeping",
    "sleeping position for neck pain",
    "lower back pain sleeping position",
    "best sleeping position for pregnancy",
    "good mattress for back pain india",
    "posture correction exercises",
    "sleeping position for back pain in hindi",
    "best pillow for neck pain in india",
    "posture correction belt review",
    "how to fix forward head posture sleeping"
]

all_videos = []

ydl_opts = {
    'quiet': True,
    'extract_flat': True,
    'force_generic_extractor': False
}

print(f"🚀 Starting Video Discovery for {len(keywords)} keywords...")

with yt_dlp.YoutubeDL(ydl_opts) as ydl:
    for keyword in keywords:
        print(f"🔍 Searching: {keyword}")
        try:
            # Search for top 5 videos
            search_query = f"ytsearch5:{keyword}"
            result = ydl.extract_info(search_query, download=False)
            
            if 'entries' in result:
                for entry in result['entries']:
                    if not entry: continue
                    
                    video_data = {
                        'search_keyword': keyword,
                        'title': entry.get('title'),
                        'video_id': entry.get('id'),
                        'video_link': f"https://www.youtube.com/watch?v={entry.get('id')}",
                        'views': entry.get('view_count', 0),
                        'duration': entry.get('duration', 0),
                        'channel': entry.get('uploader')
                    }
                    all_videos.append(video_data)
            
            time.sleep(1) # Be nice to API
            
        except Exception as e:
            print(f"❌ Error searching {keyword}: {e}")

# Save to CSV
df = pd.DataFrame(all_videos)
# Deduplicate by Video ID
df = df.drop_duplicates(subset=['video_id'])
df.to_csv('sleep_market_data.csv', index=False, encoding='utf-8')

print(f"\n✅ Found {len(df)} unique videos")
print("Saved to sleep_market_data.csv")
