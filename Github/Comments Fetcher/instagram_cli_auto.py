#!/usr/bin/env python3
"""
Instagram Auto Fetcher using Instaloader CLI
Fully automated extraction of top videos from all profiles
"""

import subprocess
import json
import csv
from datetime import datetime
import os
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.FileHandler('instagram_cli.log'),
        logging.StreamHandler()
    ]
)

class InstaloaderCLI:
    def __init__(self):
        self.results = []
    
    def login_once(self, username):
        """Login once and save session"""
        logging.info(f"Logging in as {username}...")
        logging.info("You'll need to enter your password...")
        
        cmd = ["instaloader", "--login", username]
        result = subprocess.run(cmd, capture_output=False, text=True)
        
        if result.returncode == 0:
            logging.info("✓ Login successful! Session saved.")
            return True
        else:
            logging.error("✗ Login failed")
            return False
    
    def get_profile_metadata(self, username):
        """Get profile metadata including posts info"""
        logging.info(f"\nFetching data for @{username}...")
        
        # Use instaloader to get profile JSON
        cmd = [
            "instaloader",
            "--no-pictures",
            "--no-videos", 
            "--no-video-thumbnails",
            "--no-metadata-json",
            "--quiet",
            f"--profile={username}",
            username
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                cwd="/tmp"
            )
            
            # Instaloader saves to username directory
            # We'll parse the output differently
            logging.info(f"  ✓ Fetched @{username}")
            return True
            
        except subprocess.TimeoutExpired:
            logging.error(f"  ✗ Timeout for @{username}")
            return False
        except Exception as e:
            logging.error(f"  ✗ Error for @{username}: {e}")
            return False
    
    def extract_with_python_api(self, username, limit=10):
        """Use instaloader Python API to get top posts"""
        import instaloader
        
        L = instaloader.Instaloader()
        
        # Try to load session
        try:
            L.load_session_from_file(username)
        except:
            logging.warning("No session found, continuing without login...")
        
        try:
            profile = instaloader.Profile.from_username(L.context, username)
            
            videos = []
            for post in profile.get_posts():
                if post.is_video and len(videos) < limit * 2:
                    videos.append({
                        'profile': username,
                        'url': f"https://www.instagram.com/p/{post.shortcode}/",
                        'shortcode': post.shortcode,
                        'views': post.video_view_count if hasattr(post, 'video_view_count') else 0,
                        'likes': post.likes,
                        'comments': post.comments,
                        'caption': (post.caption[:200] if post.caption else ""),
                        'date': post.date_utc.isoformat()
                    })
            
            # Sort by views
            videos.sort(key=lambda x: x['views'], reverse=True)
            top_videos = videos[:limit]
            
            logging.info(f"  ✓ Found {len(top_videos)} videos for @{username}")
            
            # Print top 3
            for i, v in enumerate(top_videos[:3], 1):
                logging.info(f"    #{i}: {v['views']:,} views")
            
            return top_videos
            
        except Exception as e:
            logging.error(f"  ✗ Error: {e}")
            return []
    
    def process_all_profiles(self, profiles_file='instagram_profiles.txt', limit=10):
        """Process all profiles"""
        with open(profiles_file, 'r') as f:
            profiles = [line.strip() for line in f if line.strip()]
        
        total = len(profiles)
        logging.info(f"\n{'#'*60}")
        logging.info(f"PROCESSING {total} PROFILES")
        logging.info(f"{'#'*60}\n")
        
        for i, profile in enumerate(profiles, 1):
            logging.info(f"[{i}/{total}] Processing @{profile}")
            
            try:
                videos = self.extract_with_python_api(profile, limit=limit)
                self.results.extend(videos)
            except Exception as e:
                logging.error(f"  ✗ Failed: {e}")
                continue
        
        logging.info(f"\n{'#'*60}")
        logging.info(f"COMPLETE! Collected {len(self.results)} videos")
        logging.info(f"{'#'*60}\n")
    
    def save_results(self):
        """Save to CSV and JSON"""
        if not self.results:
            logging.warning("No results to save!")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # CSV
        csv_file = f"instagram_videos_{timestamp}.csv"
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Profile', 'URL', 'Shortcode', 'Views', 'Likes', 'Comments', 'Date', 'Caption'])
            
            for r in self.results:
                writer.writerow([
                    r['profile'],
                    r['url'],
                    r['shortcode'],
                    r['views'],
                    r['likes'],
                    r['comments'],
                    r['date'],
                    r['caption']
                ])
        
        # JSON
        json_file = f"instagram_videos_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        
        logging.info(f"✓ Saved to:")
        logging.info(f"  - {csv_file}")
        logging.info(f"  - {json_file}")
        
        return csv_file, json_file


def main():
    print("\n" + "="*70)
    print("Instagram Instaloader - Fully Automated")
    print("="*70)
    print("\nThis uses the instaloader Python API to extract video data.")
    print("It will try to use your saved session if available.\n")
    
    fetcher = InstaloaderCLI()
    
    # Check if session exists
    username = input("Enter your Instagram username (for session): ").strip()
    
    if username:
        session_file = f"{username}"
        # Try to verify session exists
        import instaloader
        L = instaloader.Instaloader()
        try:
            L.load_session_from_file(username)
            print(f"✓ Found saved session for @{username}")
        except:
            print(f"⚠ No saved session found.")
            print("Attempting to login...")
            login = input("Login now? (Y/N): ").strip().upper()
            if login == 'Y':
                import getpass
                password = getpass.getpass("Password: ")
                try:
                    L.login(username, password)
                    L.save_session_to_file()
                    print("✓ Login successful and saved!")
                except Exception as e:
                    print(f"✗ Login failed: {e}")
                    print("Continuing without login (may have limited access)...")
    
    input("\nPress ENTER to start extraction...")
    
    try:
        # Process all profiles
        fetcher.process_all_profiles(limit=10)
        
        # Save results
        fetcher.save_results()
        
        print("\n" + "="*70)
        print("✓ EXTRACTION COMPLETE!")
        print("="*70)
        
    except KeyboardInterrupt:
        print("\n\nStopped by user")
        fetcher.save_results()
    except Exception as e:
        logging.error(f"Error: {e}")
        fetcher.save_results()


if __name__ == "__main__":
    main()
