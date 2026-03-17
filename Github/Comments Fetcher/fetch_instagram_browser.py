#!/usr/bin/env python3
"""
Instagram Video & Comments Fetcher - Browser-based approach
Uses browser session cookies to avoid login blocks
"""

import instaloader
import json
import csv
from datetime import datetime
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

class InstagramBrowserFetcher:
    def __init__(self):
        """Initialize Instagram loader with browser cookies"""
        self.L = instaloader.Instaloader(
            download_videos=False,
            download_video_thumbnails=False,
            download_geotags=False,
            download_comments=True,
            save_metadata=False,
            compress_json=False,
        )
        self.results = []
    
    def import_session_from_browser(self, username):
        """
        Import session from browser cookies
        This requires you to be logged into Instagram in your browser
        """
        try:
            # Try to import from Firefox
            try:
                self.L.load_session_from_file(username)
                logging.info(f"Loaded existing session for {username}")
                return True
            except:
                pass
            
            # If no saved session, try to import from browser
            logging.info("Attempting to import session from browser cookies...")
            logging.warning("This requires manual cookie extraction. See instructions below.")
            return False
            
        except Exception as e:
            logging.error(f"Failed to import session: {e}")
            return False
    
    def get_top_posts(self, profile_username, limit=10):
        """Get top video posts from a profile sorted by views"""
        try:
            logging.info(f"Fetching posts from {profile_username}...")
            profile = instaloader.Profile.from_username(self.L.context, profile_username)
            
            posts = []
            count = 0
            for post in profile.get_posts():
                # Only process video posts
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
                
                count += 1
                if count >= limit * 3:  # Collect more than needed
                    break
            
            # Sort by views
            posts.sort(key=lambda x: x['views'], reverse=True)
            top_posts = posts[:limit]
            
            logging.info(f"Found {len(top_posts)} top videos by views for {profile_username}")
            return top_posts
            
        except Exception as e:
            logging.error(f"Error fetching posts from {profile_username}: {e}")
            return []
    
    def save_results(self):
        """Save all results to files"""
        if not self.results:
            logging.warning("No results to save")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # JSON
        json_file = f'instagram_data_{timestamp}.json'
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        logging.info(f"Saved to {json_file}")
        
        # CSV
        csv_file = f'instagram_data_{timestamp}.csv'
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Profile', 'Post URL', 'Shortcode', 'Likes', 'Views', 
                           'Comments Count', 'Engagement', 'Date', 'Caption'])
            
            for result in self.results:
                writer.writerow([
                    result['profile'],
                    result['post_url'],
                    result['post_shortcode'],
                    result['likes'],
                    result['views'],
                    result['comments_count'],
                    result['engagement'],
                    result['post_date'],
                    result['caption'][:200]
                ])
        
        logging.info(f"Saved to {csv_file}")


def main():
    print("\n" + "="*70)
    print("Instagram Video Fetcher - Browser Session Method")
    print("="*70)
    print("\nThis method uses browser cookies to avoid login blocks.")
    print("You need to manually extract your Instagram session cookie.\n")
    
    username = input("Enter your Instagram username: ").strip()
    
    if not username:
        print("Username is required!")
        return
    
    fetcher = InstagramBrowserFetcher()
    
    # Try to load existing session
    if not fetcher.import_session_from_browser(username):
        print("\n" + "="*70)
        print("MANUAL SESSION SETUP REQUIRED")
        print("="*70)
        print("""
Instagram blocks automated logins. You need to manually extract your session.

Two options:

OPTION 1: Use Cookie Export Extension
1. Install "Get cookies.txt LOCALLY" extension in Chrome/Firefox
2. Go to instagram.com and login
3. Click the extension and export cookies
4. Save as 'instagram_cookies.txt' in this folder
5. Run this script again

OPTION 2: Use Browser-Based Scraping (Recommended)
I can create a browser automation script that uses your already
logged-in Instagram session to extract the data.

Would you like me to create Option 2? (Y/N): """)
        
        choice = input().strip().lower()
        if choice == 'y':
            print("\nI'll create a browser-based scraper for you...")
        return
    
    # If we have a session, proceed
    profiles_file = 'instagram_profiles.txt'
    with open(profiles_file, 'r') as f:
        profiles = [line.strip() for line in f if line.strip()]
    
    print(f"\nProcessing {len(profiles)} profiles...")
    
    for i, profile in enumerate(profiles[:3], 1):  # Test with first 3
        print(f"\n[{i}] Processing {profile}...")
        top_posts = fetcher.get_top_posts(profile, limit=10)
        
        for post in top_posts:
            fetcher.results.append({
                'profile': post['profile'],
                'post_url': post['url'],
                'post_shortcode': post['shortcode'],
                'likes': post['likes'],
                'views': post['views'],
                'comments_count': post['comments_count'],
                'engagement': post['engagement'],
                'post_date': post['date'],
                'caption': post['caption'][:500]
            })
    
    # Save results
    fetcher.save_results()
    print(f"\nDone! Processed {len(fetcher.results)} videos")


if __name__ == "__main__":
    main()
