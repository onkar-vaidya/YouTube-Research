#!/usr/bin/env python3
"""
Instagram Video & Comments Fetcher
Fetches top 10 videos (posts/reels) and their comments from Instagram profiles
"""

import instaloader
import json
import csv
import time
from datetime import datetime
from pathlib import Path
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('instagram_fetcher.log'),
        logging.StreamHandler()
    ]
)

class InstagramFetcher:
    def __init__(self, username, password=None):
        """Initialize Instagram loader"""
        self.L = instaloader.Instaloader(
            download_videos=False,
            download_video_thumbnails=False,
            download_geotags=False,
            download_comments=True,
            save_metadata=False,
            compress_json=False,
            post_metadata_txt_pattern='',
            max_connection_attempts=3
        )
        
        if username and password:
            try:
                self.L.load_session_from_file(username)
                logging.info(f"Loaded session for {username}")
            except FileNotFoundError:
                logging.info(f"No saved session found. Logging in as {username}...")
                self.L.login(username, password)
                self.L.save_session_to_file()
                logging.info("Session saved for future use")
        
        self.username = username
        self.results = []
    
    def get_top_posts(self, profile_username, limit=10):
        """Get top posts from a profile sorted by views"""
        try:
            logging.info(f"Fetching posts from {profile_username}...")
            profile = instaloader.Profile.from_username(self.L.context, profile_username)
            
            posts = []
            for post in profile.get_posts():
                # Focus on videos/reels
                if post.is_video or post.typename == 'GraphVideo':
                    posts.append({
                        'profile': profile_username,
                        'shortcode': post.shortcode,
                        'url': f"https://www.instagram.com/p/{post.shortcode}/",
                        'likes': post.likes,
                        'comments_count': post.comments,
                        'views': post.video_view_count if hasattr(post, 'video_view_count') else 0,
                        'caption': post.caption if post.caption else "",
                        'date': post.date_utc.isoformat(),
                        'engagement': post.likes + post.comments,
                        'post_obj': post
                    })
                
                # Stop after collecting enough videos
                if len(posts) >= limit * 2:  # Get more than needed for sorting
                    break
            
            # Sort by views (highest first) and get top N
            posts.sort(key=lambda x: x['views'], reverse=True)
            top_posts = posts[:limit]
            
            logging.info(f"Found {len(top_posts)} top videos by views for {profile_username}")
            return top_posts
            
        except Exception as e:
            logging.error(f"Error fetching posts from {profile_username}: {e}")
            return []
    
    def get_comments(self, post_data, max_comments=None):
        """Get comments from a post"""
        try:
            post = post_data['post_obj']
            comments = []
            
            logging.info(f"Fetching comments from post {post_data['shortcode']}...")
            
            for comment in post.get_comments():
                comments.append({
                    'comment_id': comment.id,
                    'username': comment.owner.username,
                    'text': comment.text,
                    'likes': comment.likes_count if hasattr(comment, 'likes_count') else 0,
                    'created_at': comment.created_at_utc.isoformat(),
                    'replies_count': len(list(comment.answers)) if hasattr(comment, 'answers') else 0
                })
                
                if max_comments and len(comments) >= max_comments:
                    break
                
                # Rate limiting
                time.sleep(0.5)
            
            logging.info(f"Fetched {len(comments)} comments")
            return comments
            
        except Exception as e:
            logging.error(f"Error fetching comments: {e}")
            return []
    
    def process_profile(self, profile_username, top_n=10, max_comments_per_post=None):
        """Process a single profile: get top posts and their comments"""
        logging.info(f"\n{'='*60}")
        logging.info(f"Processing profile: {profile_username}")
        logging.info(f"{'='*60}")
        
        # Get top posts
        top_posts = self.get_top_posts(profile_username, limit=top_n)
        
        if not top_posts:
            logging.warning(f"No video posts found for {profile_username}")
            return
        
        # Get comments for each post
        for i, post_data in enumerate(top_posts, 1):
            logging.info(f"\nPost {i}/{len(top_posts)}: {post_data['url']}")
            
            comments = self.get_comments(post_data, max_comments=max_comments_per_post)
            
            # Store result
            result = {
                'profile': profile_username,
                'post_url': post_data['url'],
                'post_shortcode': post_data['shortcode'],
                'likes': post_data['likes'],
                'comments_count': post_data['comments_count'],
                'views': post_data['views'],
                'caption': post_data['caption'][:500],  # Truncate long captions
                'post_date': post_data['date'],
                'engagement': post_data['engagement'],
                'comments': comments,
                'fetched_comments': len(comments)
            }
            
            self.results.append(result)
            
            # Rate limiting between posts
            time.sleep(2)
    
    def process_all_profiles(self, profiles_file, top_n=10, max_comments_per_post=None):
        """Process all profiles from a text file"""
        with open(profiles_file, 'r') as f:
            profiles = [line.strip() for line in f if line.strip()]
        
        logging.info(f"Found {len(profiles)} profiles to process")
        
        for i, profile in enumerate(profiles, 1):
            logging.info(f"\n\n{'#'*60}")
            logging.info(f"Profile {i}/{len(profiles)}")
            logging.info(f"{'#'*60}")
            
            try:
                self.process_profile(profile, top_n=top_n, max_comments_per_post=max_comments_per_post)
            except Exception as e:
                logging.error(f"Failed to process {profile}: {e}")
                continue
            
            # Rate limiting between profiles
            time.sleep(5)
    
    def save_to_json(self, filename='instagram_data.json'):
        """Save results to JSON file"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        logging.info(f"\nSaved results to {filename}")
    
    def save_to_csv(self, filename='instagram_data.csv'):
        """Save results to CSV file (flattened format)"""
        if not self.results:
            logging.warning("No results to save")
            return
        
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Header
            writer.writerow([
                'Profile', 'Post URL', 'Post Shortcode', 'Likes', 'Views',
                'Comments Count', 'Engagement', 'Post Date', 'Caption',
                'Comment Username', 'Comment Text', 'Comment Likes', 
                'Comment Date', 'Replies Count'
            ])
            
            # Data
            for result in self.results:
                for comment in result['comments']:
                    writer.writerow([
                        result['profile'],
                        result['post_url'],
                        result['post_shortcode'],
                        result['likes'],
                        result['views'],
                        result['comments_count'],
                        result['engagement'],
                        result['post_date'],
                        result['caption'],
                        comment['username'],
                        comment['text'],
                        comment['likes'],
                        comment['created_at'],
                        comment['replies_count']
                    ])
        
        logging.info(f"Saved results to {filename}")
    
    def save_grouped_json(self, filename='instagram_grouped.json'):
        """Save results in grouped format (similar to YouTube comments structure)"""
        grouped = []
        
        for result in self.results:
            grouped.append({
                'profile': result['profile'],
                'post': {
                    'url': result['post_url'],
                    'shortcode': result['post_shortcode'],
                    'likes': result['likes'],
                    'views': result['views'],
                    'comments_count': result['comments_count'],
                    'engagement': result['engagement'],
                    'date': result['post_date'],
                    'caption': result['caption']
                },
                'comments': result['comments'],
                'total_comments_fetched': result['fetched_comments']
            })
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(grouped, f, indent=2, ensure_ascii=False)
        
        logging.info(f"Saved grouped results to {filename}")


def main():
    """Main function"""
    print("=" * 70)
    print("Instagram Video & Comments Fetcher")
    print("=" * 70)
    
    # Get credentials
    username = input("\nEnter your Instagram username: ").strip()
    password = input("Enter your Instagram password: ").strip()
    
    if not username or not password:
        print("Error: Username and password are required")
        return
    
    # Configuration
    profiles_file = 'instagram_profiles.txt'
    top_n_videos = 10
    max_comments = None  # None = all comments, or set a number like 100
    
    print(f"\nConfiguration:")
    print(f"  - Profiles file: {profiles_file}")
    print(f"  - Top videos per profile: {top_n_videos}")
    print(f"  - Max comments per video: {'All' if max_comments is None else max_comments}")
    print()
    
    # Initialize fetcher
    try:
        fetcher = InstagramFetcher(username, password)
    except Exception as e:
        logging.error(f"Failed to login: {e}")
        print("\nLogin failed. Please check your credentials and try again.")
        return
    
    # Process profiles
    try:
        fetcher.process_all_profiles(
            profiles_file=profiles_file,
            top_n=top_n_videos,
            max_comments_per_post=max_comments
        )
    except KeyboardInterrupt:
        logging.info("\n\nProcess interrupted by user")
    except Exception as e:
        logging.error(f"Error during processing: {e}")
    
    # Save results
    if fetcher.results:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        print("\nSaving results...")
        fetcher.save_to_json(f'instagram_data_{timestamp}.json')
        fetcher.save_to_csv(f'instagram_data_{timestamp}.csv')
        fetcher.save_grouped_json(f'instagram_grouped_{timestamp}.json')
        
        print(f"\nDone! Processed {len(fetcher.results)} posts from {len(set(r['profile'] for r in fetcher.results))} profiles")
    else:
        print("\nNo data was collected")


if __name__ == "__main__":
    main()
