#!/usr/bin/env python3
"""
Fetch data for specific YouTube videos
"""

import os
import re
from datetime import datetime, timezone
from googleapiclient.discovery import build
import pandas as pd

# Video URLs
video_urls = """
https://youtu.be/VDPjL_MBCbo?si=apMfTEd2hgWg1_LO
https://youtu.be/6se5zym-jsA?si=tu-3pdac-qbN5S2a
https://youtu.be/fnN-yi54Eew?si=B_FBVMLKkbmEVM72
https://youtu.be/dUHE3wL0EGw?si=h_5b4hzNKhYPSHrg
https://youtu.be/eTEsGtQsrWM?si=LqWSHXK8ckRPLMeD
https://youtu.be/dLi_bjzEMAE?si=RHhKuCr9q9A2vaB4
https://youtu.be/w9VaYd1yJVs?si=CBlE6d_cx7Pu02KK
https://youtu.be/CA0PXeqgK3Q?si=ViMj6VUw0ol3HgP_
https://youtu.be/L-vngB-v4Ns?si=cR_3h9A8DD-va7pv
https://youtu.be/xXLEERPNuW0?si=ri8iYdtLcIIf3wPh
https://youtu.be/7kMoNy87L3s?si=BSqbdj0yQPABQImh
https://youtu.be/ByflfKlC_rI?si=Mp17izOnlvpcOcuV
""".strip()

# Extract video IDs
def extract_video_id(url):
    match = re.search(r'youtu\.be/([a-zA-Z0-9_-]+)', url)
    if match:
        return match.group(1)
    match = re.search(r'v=([a-zA-Z0-9_-]+)', url)
    if match:
        return match.group(1)
    return None

video_ids = [extract_video_id(url) for url in video_urls.split('\n') if url.strip()]
video_ids = [vid for vid in video_ids if vid]

print(f"📋 Found {len(video_ids)} video IDs")
print(f"Video IDs: {video_ids}")

# Read API key
with open('Config.txt', 'r') as f:
    api_key = f.read().strip()

# Initialize YouTube API
youtube = build('youtube', 'v3', developerKey=api_key)

# Fetch video details
print(f"\n🔍 Fetching details for {len(video_ids)} videos...")

def parse_duration(duration):
    match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration)
    if not match:
        return 0
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds

def calculate_days_since_upload(upload_date):
    upload_dt = datetime.fromisoformat(upload_date.replace('Z', '+00:00'))
    now = datetime.now(timezone.utc)
    delta = now - upload_dt
    return max(delta.days, 1)

request = youtube.videos().list(
    part='snippet,statistics,contentDetails',
    id=','.join(video_ids)
)
response = request.execute()

# Process videos
videos_data = []
for video in response['items']:
    stats = video['statistics']
    snippet = video['snippet']
    content = video['contentDetails']
    
    views = int(stats.get('viewCount', 0))
    likes = int(stats.get('likeCount', 0))
    comments = int(stats.get('commentCount', 0))
    
    upload_date = snippet['publishedAt']
    days_old = calculate_days_since_upload(upload_date)
    views_per_day = round(views / days_old, 2)
    
    engagement_score = views + (likes * 10) + (comments * 5)
    
    duration_seconds = parse_duration(content['duration'])
    duration_formatted = f"{duration_seconds // 60}:{duration_seconds % 60:02d}"
    
    videos_data.append({
        'Channel Name': snippet['channelTitle'],
        'Video Title': snippet['title'],
        'Video ID': video['id'],
        'Views': views,
        'Likes': likes,
        'Comments': comments,
        'Duration': duration_formatted,
        'Duration (seconds)': duration_seconds,
        'Upload Date': upload_date.split('T')[0],
        'Days Old': days_old,
        'Views Per Day': views_per_day,
        'Engagement Score': engagement_score,
        'URL': f"https://www.youtube.com/watch?v={video['id']}",
        'Thumbnail': snippet['thumbnails']['high']['url']
    })

# Create DataFrame and save
df = pd.DataFrame(videos_data)
df = df.sort_values('Views', ascending=False)
df.to_csv('youtube_CURATED_12_videos.csv', index=False, encoding='utf-8-sig')

print(f"\n{'='*70}")
print("✅ Video Data Retrieved Successfully!")
print('='*70)

for idx, row in df.iterrows():
    print(f"\n{idx+1}. [{row['Channel Name']}]")
    print(f"   📹 {row['Video Title']}")
    print(f"   📊 {row['Views']:,} views | {row['Views Per Day']:,.0f} views/day")
    print(f"   ⏱️  {row['Duration']} | {row['Days Old']} days old")

print(f"\n{'='*70}")
print(f"✅ Saved to: youtube_CURATED_12_videos.csv")
print(f"📊 Total: {len(df)} videos")
print(f"📈 Total views: {df['Views'].sum():,}")
print(f"📈 Average views: {df['Views'].mean():,.0f}")
print('='*70)
