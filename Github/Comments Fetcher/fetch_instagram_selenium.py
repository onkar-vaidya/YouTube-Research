#!/usr/bin/env python3
"""
Instagram Video Scraper - Direct Browser Automation
Extracts video data directly from Instagram using browser automation
Works with your existing logged-in session
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import json
import csv
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

class InstagramBrowserScraper:
    def __init__(self, headless=False):
        """Initialize Chrome browser"""
        options = webdriver.ChromeOptions()
        if headless:
            options.add_argument('--headless')
        
        # Use existing Chrome profile to maintain login
        # options.add_argument('--user-data-dir=/Users/onkar/Library/Application Support/Google/Chrome')
        
        self.driver = webdriver.Chrome(options=options)
        self.wait = WebDriverWait(self.driver, 10)
        self.results = []
    
    def login_check(self):
        """Navigate to Instagram and wait for user to login if needed"""
        logging.info("Opening Instagram...")
        self.driver.get("https://www.instagram.com/")
        time.sleep(3)
        
        # Check if already logged in
        try:
            self.driver.find_element(By.XPATH, "//a[contains(@href, '/direct/inbox/')]")
            logging.info("Already logged in!")
            return True
        except:
            logging.warning("Not logged in. Please login in the browser window...")
            input("Press ENTER after you've logged in...")
            return True
    
    def get_profile_videos(self, username, limit=10):
        """Get video posts from a profile"""
        logging.info(f"\nFetching videos from @{username}...")
        
        self.driver.get(f"https://www.instagram.com/{username}/")
        time.sleep(3)
        
        # Scroll to load posts
        for _ in range(3):
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
        
        # Find all post links
        posts = self.driver.find_elements(By.XPATH, "//a[contains(@href, '/p/') or contains(@href, '/reel/')]")
        
        logging.info(f"Found {len(posts)} posts")
        
        videos = []
        for i, post in enumerate(posts[:limit * 2]):  # Check more than limit
            try:
                post_url = post.get_attribute('href')
                
                # Click to open post
                post.click()
                time.sleep(2)
                
                # Check if it's a video
                is_video = False
                try:
                    self.driver.find_element(By.TAG_NAME, 'video')
                    is_video = True
                except:
                    pass
                
                if is_video:
                    # Extract data
                    try:
                        likes_elem = self.driver.find_element(By.XPATH, "//section//button[contains(@class, 'x1i10hfl')]//span")
                        likes = likes_elem.text
                    except:
                        likes = "0"
                    
                    try:
                        views_elem = self.driver.find_element(By.XPATH, "//span[contains(text(), 'views')]")
                        views = views_elem.text.replace(' views', '').replace(',', '')
                    except:
                        views = "0"
                    
                    try:
                        caption_elem = self.driver.find_element(By.XPATH, "//h1[contains(@class, 'x1lliihq')]")
                        caption = caption_elem.text
                    except:
                        caption = ""
                    
                    videos.append({
                        'profile': username,
                        'url': post_url,
                        'likes': likes,
                        'views': int(views) if views.isdigit() else 0,
                        'caption': caption
                    })
                    
                    logging.info(f"  Video {len(videos)}: {views} views")
                    
                    if len(videos) >= limit:
                        break
                
                # Close modal
                try:
                    close_btn = self.driver.find_element(By.XPATH, "//svg[@aria-label='Close']")
                    close_btn.click()
                    time.sleep(1)
                except:
                    self.driver.back()
                    time.sleep(2)
                
            except Exception as e:
                logging.error(f"Error processing post: {e}")
                continue
        
        # Sort by views
        videos.sort(key=lambda x: x['views'], reverse=True)
        return videos[:limit]
    
    def process_profiles(self, profiles_file, limit=10):
        """Process all profiles"""
        with open(profiles_file, 'r') as f:
            profiles = [line.strip() for line in f if line.strip()]
        
        logging.info(f"Processing {len(profiles)} profiles...\n")
        
        for i, profile in enumerate(profiles, 1):
            logging.info(f"\n{'='*60}")
            logging.info(f"Profile {i}/{len(profiles)}: @{profile}")
            logging.info(f"{'='*60}")
            
            try:
                videos = self.get_profile_videos(profile, limit=limit)
                self.results.extend(videos)
                
                logging.info(f"✓ Got {len(videos)} videos from @{profile}")
                
            except Exception as e:
                logging.error(f"✗ Failed to process @{profile}: {e}")
                continue
            
            time.sleep(3)  # Rate limiting
    
    def save_results(self):
        """Save results to files"""
        if not self.results:
            logging.warning("No results to save!")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save JSON
        json_file = f"instagram_videos_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        
        # Save CSV
        csv_file = f"instagram_videos_{timestamp}.csv"
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['profile', 'url', 'views', 'likes', 'caption'])
            writer.writeheader()
            writer.writerows(self.results)
        
        logging.info(f"\n✓ Saved {len(self.results)} videos to:")
        logging.info(f"  - {json_file}")
        logging.info(f"  - {csv_file}")
    
    def close(self):
        """Close browser"""
        self.driver.quit()


def main():
    print("\n" + "="*70)
    print("Instagram Video Scraper - Browser Automation")
    print("="*70)
    print("\nThis will open Chrome and scrape videos from your followed profiles.")
    print("Make sure you're logged into Instagram in Chrome.\n")
    
    input("Press ENTER to start...")
    
    scraper = InstagramBrowserScraper(headless=False)
    
    try:
        # Check login
        scraper.login_check()
        
        # Process profiles
        scraper.process_profiles('instagram_profiles.txt', limit=10)
        
        # Save results
        scraper.save_results()
        
    except Exception as e:
        logging.error(f"Error: {e}")
    finally:
        input("\nPress ENTER to close browser...")
        scraper.close()


if __name__ == "__main__":
    main()
