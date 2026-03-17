#!/usr/bin/env python3
"""
YouTube Video Analyzer - Enhanced Version
Extracts and analyzes top videos from channels with smart filtering
Generates multiple CSVs with different ranking criteria
"""

import os
import re
import csv
from datetime import datetime, timezone
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import pandas as pd
from typing import List, Dict

class YouTubeVideoAnalyzer:
    def __init__(self, api_key: str):
        """Initialize YouTube API client"""
        self.youtube = build('youtube', 'v3', developerKey=api_key)
        self.videos_data = []
        self.stats = {
            'total_videos': 0,
            'total_channels': 0,
            'api_calls': 0
        }
    
    def extract_channel_id(self, url: str) -> str:
        """Extract channel ID or handle from YouTube URL"""
        # Handle @username format
        handle_match = re.search(r'@([a-zA-Z0-9_]+)', url)
        if handle_match:
            return f"@{handle_match.group(1)}"
        
        # Handle channel/UC format
        channel_match = re.search(r'/channel/([a-zA-Z0-9_-]+)', url)
        if channel_match:
            return channel_match.group(1)
        
        return url.strip()
    
    def get_channel_id_from_handle(self, handle: str) -> str:
        """Convert @handle to channel ID using search"""
        try:
            request = self.youtube.search().list(
                part='snippet',
                q=handle,
                type='channel',
                maxResults=1
            )
            response = request.execute()
            self.stats['api_calls'] += 1
            
            if response['items']:
                return response['items'][0]['snippet']['channelId']
            return None
        except HttpError as e:
            print(f"❌ Error fetching channel ID for {handle}: {e}")
            return None
    
    def get_channel_info(self, channel_id: str) -> Dict:
        """Get channel name and basic info"""
        try:
            request = self.youtube.channels().list(
                part='snippet,statistics',
                id=channel_id
            )
            response = request.execute()
            self.stats['api_calls'] += 1
            
            if response['items']:
                channel = response['items'][0]
                return {
                    'name': channel['snippet']['title'],
                    'id': channel_id,
                    'subscribers': channel['statistics'].get('subscriberCount', 'N/A'),
                    'total_videos': channel['statistics'].get('videoCount', 'N/A')
                }
            return None
        except HttpError as e:
            print(f"❌ Error fetching channel info: {e}")
            return None
    
    def get_all_videos(self, channel_id: str, max_videos: int = None) -> List[str]:
        """Fetch all video IDs from a channel"""
        video_ids = []
        next_page_token = None
        
        try:
            while True:
                request = self.youtube.search().list(
                    part='id',
                    channelId=channel_id,
                    maxResults=50,
                    order='viewCount',  # Changed from 'date' to 'viewCount'
                    type='video',
                    pageToken=next_page_token
                )
                response = request.execute()
                self.stats['api_calls'] += 1
                
                for item in response['items']:
                    if item['id']['kind'] == 'youtube#video':
                        video_ids.append(item['id']['videoId'])
                
                next_page_token = response.get('nextPageToken')
                
                # Break if we have enough videos or no more pages
                if not next_page_token or (max_videos and len(video_ids) >= max_videos):
                    break
                    
            print(f"  Found {len(video_ids)} videos")
            return video_ids
            
        except HttpError as e:
            print(f"❌ Error fetching videos: {e}")
            return video_ids
    
    def get_video_details(self, video_ids: List[str]) -> List[Dict]:
        """Fetch detailed statistics for videos"""
        videos_details = []
        
        # YouTube API allows max 50 IDs per request
        for i in range(0, len(video_ids), 50):
            batch = video_ids[i:i+50]
            
            try:
                request = self.youtube.videos().list(
                    part='snippet,statistics,contentDetails',
                    id=','.join(batch)
                )
                response = request.execute()
                self.stats['api_calls'] += 1
                
                for video in response['items']:
                    videos_details.append(video)
                    
            except HttpError as e:
                print(f"❌ Error fetching video details: {e}")
        
        return videos_details
    
    def parse_duration(self, duration: str) -> int:
        """Convert ISO 8601 duration to seconds"""
        match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration)
        if not match:
            return 0
        
        hours = int(match.group(1) or 0)
        minutes = int(match.group(2) or 0)
        seconds = int(match.group(3) or 0)
        
        return hours * 3600 + minutes * 60 + seconds
    
    def calculate_days_since_upload(self, upload_date: str) -> int:
        """Calculate days between upload date and now"""
        upload_dt = datetime.fromisoformat(upload_date.replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        delta = now - upload_dt
        return max(delta.days, 1)  # Minimum 1 day to avoid division by zero
    
    def calculate_engagement_score(self, views: int, likes: int, comments: int) -> int:
        """Calculate weighted engagement score"""
        # Formula: views + (likes × 10) + (comments × 5)
        return views + (likes * 10) + (comments * 5)
    
    def process_channel(self, channel_url: str):
        """Process a single channel and extract video data"""
        print(f"\n{'='*60}")
        print(f"Processing: {channel_url}")
        print('='*60)
        
        # Extract channel identifier
        channel_identifier = self.extract_channel_id(channel_url)
        
        # Get actual channel ID if it's a handle
        if channel_identifier.startswith('@'):
            print(f"🔍 Resolving handle: {channel_identifier}")
            channel_id = self.get_channel_id_from_handle(channel_identifier)
            if not channel_id:
                print(f"❌ Could not resolve channel handle: {channel_identifier}")
                return
        else:
            channel_id = channel_identifier
        
        # Get channel info
        channel_info = self.get_channel_info(channel_id)
        if not channel_info:
            print(f"❌ Could not fetch channel info")
            return
        
        print(f"📺 Channel: {channel_info['name']}")
        print(f"👥 Subscribers: {channel_info['subscribers']}")
        print(f"🎬 Total Videos: {channel_info['total_videos']}")
        
        # Fetch all videos
        print("🔍 Fetching videos...")
        video_ids = self.get_all_videos(channel_id)
        
        if not video_ids:
            print("❌ No videos found")
            return
        
        # Get video details
        print(f"📊 Fetching details for {len(video_ids)} videos...")
        videos = self.get_video_details(video_ids)
        
        # Process and calculate metrics
        print("🧮 Calculating metrics...")
        for video in videos:
            stats = video['statistics']
            snippet = video['snippet']
            content = video['contentDetails']
            
            views = int(stats.get('viewCount', 0))
            likes = int(stats.get('likeCount', 0))
            comments = int(stats.get('commentCount', 0))
            
            upload_date = snippet['publishedAt']
            days_old = self.calculate_days_since_upload(upload_date)
            views_per_day = round(views / days_old, 2)
            
            engagement_score = self.calculate_engagement_score(views, likes, comments)
            
            duration_seconds = self.parse_duration(content['duration'])
            duration_formatted = f"{duration_seconds // 60}:{duration_seconds % 60:02d}"
            
            self.videos_data.append({
                'Channel Name': channel_info['name'],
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
        
        self.stats['total_videos'] += len(videos)
        self.stats['total_channels'] += 1
        
        print(f"✅ Processed {len(videos)} videos")
        
        # Show top video by different metrics
        channel_videos = [v for v in self.videos_data if v['Channel Name'] == channel_info['name']]
        if channel_videos:
            top_by_views = max(channel_videos, key=lambda x: x['Views'])
            top_by_vpd = max(channel_videos, key=lambda x: x['Views Per Day'])
            
            print(f"🏆 Top by Views: '{top_by_views['Video Title'][:50]}...' ({top_by_views['Views']:,} views)")
            print(f"🔥 Top by Performance: '{top_by_vpd['Video Title'][:50]}...' ({top_by_vpd['Views Per Day']:,.0f} views/day)")
    
    def generate_reports(self):
        """Generate multiple CSV reports with different filtering criteria"""
        if not self.videos_data:
            print("❌ No data to export")
            return
        
        print(f"\n{'='*60}")
        print("📊 GENERATING REPORTS")
        print('='*60)
        
        # Create DataFrame
        df = pd.DataFrame(self.videos_data)
        
        # Report 1: All top 50 per channel (by views)
        print("\n1️⃣ Generating: All Top 50 Videos (by Total Views)...")
        df_by_views = df.sort_values(['Channel Name', 'Views'], ascending=[True, False])
        top50_views = df_by_views.groupby('Channel Name').head(50)
        top50_views.to_csv('youtube_top_50_by_views.csv', index=False, encoding='utf-8-sig')
        print(f"   ✅ youtube_top_50_by_views.csv ({len(top50_views)} videos)")
        
        # Report 2: Top 10 per channel by views
        print("\n2️⃣ Generating: Top 10 Videos per Channel (by Total Views)...")
        top10_views = df_by_views.groupby('Channel Name').head(10)
        top10_views.to_csv('youtube_top_10_by_views.csv', index=False, encoding='utf-8-sig')
        print(f"   ✅ youtube_top_10_by_views.csv ({len(top10_views)} videos)")
        
        # Report 3: Top 10 per channel by performance (views per day)
        print("\n3️⃣ Generating: Top 10 Videos per Channel (by Views Per Day - TRENDING)...")
        df_by_vpd = df.sort_values(['Channel Name', 'Views Per Day'], ascending=[True, False])
        top10_vpd = df_by_vpd.groupby('Channel Name').head(10)
        top10_vpd.to_csv('youtube_top_10_by_performance.csv', index=False, encoding='utf-8-sig')
        print(f"   ✅ youtube_top_10_by_performance.csv ({len(top10_vpd)} videos)")
        
        # Report 4: Top 10 per channel by engagement
        print("\n4️⃣ Generating: Top 10 Videos per Channel (by Engagement Score)...")
        df_by_engagement = df.sort_values(['Channel Name', 'Engagement Score'], ascending=[True, False])
        top10_engagement = df_by_engagement.groupby('Channel Name').head(10)
        top10_engagement.to_csv('youtube_top_10_by_engagement.csv', index=False, encoding='utf-8-sig')
        print(f"   ✅ youtube_top_10_by_engagement.csv ({len(top10_engagement)} videos)")
        
        # Generate summary statistics
        self.print_summary_stats(df)
    
    def print_summary_stats(self, df: pd.DataFrame):
        """Print comprehensive summary statistics"""
        print(f"\n{'='*60}")
        print("📈 SUMMARY STATISTICS")
        print('='*60)
        
        print(f"\n🎯 Overall:")
        print(f"  • Total Channels: {df['Channel Name'].nunique()}")
        print(f"  • Total Videos Analyzed: {len(df)}")
        print(f"  • API Calls Made: {self.stats['api_calls']}")
        
        print(f"\n📺 Per Channel Breakdown:")
        for channel in df['Channel Name'].unique():
            channel_df = df[df['Channel Name'] == channel]
            avg_views = channel_df['Views'].mean()
            avg_vpd = channel_df['Views Per Day'].mean()
            total_views = channel_df['Views'].sum()
            
            print(f"\n  🔹 {channel}:")
            print(f"     Videos: {len(channel_df)}")
            print(f"     Total Views: {total_views:,}")
            print(f"     Avg Views: {avg_views:,.0f}")
            print(f"     Avg Views/Day: {avg_vpd:,.0f}")
        
        print(f"\n🏆 Top 3 Overall Videos by Views:")
        top3 = df.nlargest(3, 'Views')
        for idx, (_, video) in enumerate(top3.iterrows(), 1):
            print(f"  {idx}. {video['Channel Name']}: '{video['Video Title'][:50]}...'")
            print(f"     {video['Views']:,} views | {video['Views Per Day']:,.0f} views/day")
        
        print(f"\n🔥 Top 3 Overall Videos by Performance (Views/Day):")
        top3_vpd = df.nlargest(3, 'Views Per Day')
        for idx, (_, video) in enumerate(top3_vpd.iterrows(), 1):
            print(f"  {idx}. {video['Channel Name']}: '{video['Video Title'][:50]}...'")
            print(f"     {video['Views Per Day']:,.0f} views/day | {video['Views']:,} total views | {video['Days Old']} days old")


def main():
    """Main execution function"""
    # Read API key
    config_file = 'Config.txt'
    if not os.path.exists(config_file):
        print(f"❌ '{config_file}' not found!")
        print("Please create a Config.txt file with your YouTube API key")
        return
    
    with open(config_file, 'r') as f:
        api_key = f.read().strip()
    
    if not api_key:
        print("❌ API key is empty in Config.txt")
        return
    
    # Read channel URLs
    channels_file = 'Channels.txt'
    if not os.path.exists(channels_file):
        print(f"❌ '{channels_file}' not found!")
        return
    
    with open(channels_file, 'r') as f:
        channel_urls = [line.strip() for line in f if line.strip() and (line.strip().startswith('http') or line.strip().startswith('@'))]
    
    if not channel_urls:
        print("❌ No valid channel URLs found in Channels.txt")
        return
    
    print(f"🚀 YouTube Video Analyzer - Enhanced Version")
    print(f"📋 Found {len(channel_urls)} channels to process")
    
    # Initialize analyzer
    analyzer = YouTubeVideoAnalyzer(api_key)
    
    # Process each channel
    for url in channel_urls:
        try:
            analyzer.process_channel(url)
        except Exception as e:
            print(f"❌ Error processing {url}: {e}")
            continue
    
    # Generate all reports
    analyzer.generate_reports()
    
    print(f"\n{'='*60}")
    print(f"🎉 ANALYSIS COMPLETE!")
    print('='*60)
    print(f"\n📁 Generated Files:")
    print(f"  1. youtube_top_50_by_views.csv - Top 50 videos per channel by total views")
    print(f"  2. youtube_top_10_by_views.csv - Top 10 videos per channel by total views")
    print(f"  3. youtube_top_10_by_performance.csv - Top 10 by views/day (TRENDING)")
    print(f"  4. youtube_top_10_by_engagement.csv - Top 10 by engagement score")
    print(f"\n💡 Recommendation: Check 'youtube_top_10_by_performance.csv' for hidden gems!")


if __name__ == "__main__":
    main()
