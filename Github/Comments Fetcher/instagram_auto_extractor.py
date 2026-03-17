#!/usr/bin/env python3
"""
Instagram Auto Extractor - FAST VERSION
Extracts top 10 videos from all profiles using JavaScript
Runs fully automatically without user approvals
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
import time
import json
import csv
from datetime import datetime
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.FileHandler('instagram_auto.log'),
        logging.StreamHandler()
    ]
)

class FastInstagramExtractor:
    def __init__(self):
        """Initialize Chrome browser"""
        options = webdriver.ChromeOptions()
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        self.driver = webdriver.Chrome(options=options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        self.all_results = []
    
    def check_login(self):
        """Check if logged in"""
        logging.info("Opening Instagram...")
        self.driver.get("https://www.instagram.com/")
        time.sleep(4)
        
        try:
            self.driver.find_element(By.XPATH, "//a[contains(@href, '/direct/')]")
            logging.info("✓ Already logged in!")
            return True
        except:
            logging.warning("⚠ Not logged in. Please login now...")
            input("Press ENTER after logging in...")
            return True
    
    def extract_reels_data(self, username):
        """Extract top 10 reels from a profile using JavaScript"""
        logging.info(f"\n{'='*60}")
        logging.info(f"Processing: @{username}")
        logging.info(f"{'='*60}")
        
        # Navigate to reels tab
        url = f"https://www.instagram.com/{username}/reels/"
        self.driver.get(url)
        time.sleep(3)
        
        # Scroll to load ALL reels until no more content loads
        last_height = 0
        scroll_count = 0
        max_scrolls = 20  # Safety limit
        
        while scroll_count < max_scrolls:
            # Scroll to bottom
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            scroll_count += 1
            
            # Check current height
            current_height = self.driver.execute_script("return document.body.scrollHeight")
            
            logging.info(f"  Scrolling... ({scroll_count}) - Height: {current_height}")
            
            # If height hasn't changed, we've reached the bottom
            if current_height == last_height:
                logging.info(f"  ✓ Reached bottom after {scroll_count} scrolls")
                break
            
            last_height = current_height
        
        # Extract all reel URLs and view counts using JavaScript
        js_extract = """
        (() => { const items = document.querySelectorAll('a[href*="/reel/"]');
          const results = {};
          items.forEach(item => {
            const href = item.getAttribute('href');
            let viewCount = 'Unknown';
            const spans = item.querySelectorAll('span');
            spans.forEach(span => {
              const text = span.innerText.trim();
              if (text.match(/^[0-9.]+[MKmk]?$/)) {
                viewCount = text;
              }
            });
            if (!results[href]) {
              results[href] = viewCount;
            }
          });
          return results;
        })();
        """
        
        reel_data = self.driver.execute_script(js_extract)
        
        if not reel_data:
            logging.warning(f"  ⚠ No reels found for @{username}")
            return []
        
        # Convert view counts to numbers for sorting
        def parse_views(view_str):
            if view_str == 'Unknown':
                return 0
            view_str = view_str.upper().replace(',', '')
            if 'M' in view_str:
                return int(float(view_str.replace('M', '')) * 1000000)
            elif 'K' in view_str:
                return int(float(view_str.replace('K', '')) * 1000)
            else:
                try:
                    return int(view_str)
                except:
                    return 0
        
        # Convert to list and sort by views
        reels_list = []
        for url, views_str in reel_data.items():
            views_num = parse_views(views_str)
            reels_list.append({
                'profile': username,
                'url': f"https://www.instagram.com{url}" if not url.startswith('http') else url,
                'shortcode': url.split('/')[-2] if '/' in url else url,
                'views': views_num,
                'views_display': views_str
            })
        
        # Sort by views and get top 10
        reels_list.sort(key=lambda x: x['views'], reverse=True)
        top_10 = reels_list[:10]
        
        logging.info(f"  ✓ Found {len(reel_data)} reels, returning top {len(top_10)}")
        
        # Show top 3
        for i, reel in enumerate(top_10[:3], 1):
            logging.info(f"    #{i}: {reel['views_display']} views")
        
        return top_10
    
    def extract_likes_from_reel(self, reel_url):
        """Visit a reel to get like count"""
        try:
            self.driver.get(reel_url)
            time.sleep(2)
            
            # Try to find likes
            js_likes = """
            (() => {
              const spans = document.querySelectorAll('span');
              for (let span of spans) {
                const text = span.innerText;
                if (text.includes(' likes') || text.includes(' like')) {
                  return text.replace(' likes', '').replace(' like', '').replace(',', '');
                }
              }
              return 'Unknown';
            })();
            """
            likes = self.driver.execute_script(js_likes)
            return likes
        except:
            return 'Unknown'
    
    def process_all_profiles(self, profiles_file='instagram_profiles.txt', get_likes=False):
        """Process all profiles"""
        with open(profiles_file, 'r') as f:
            profiles = [line.strip() for line in f if line.strip()]
        
        total = len(profiles)
        logging.info(f"\n{'#'*60}")
        logging.info(f"STARTING EXTRACTION: {total} profiles")
        logging.info(f"{'#'*60}\n")
        
        for i, profile in enumerate(profiles, 1):
            logging.info(f"\n[{i}/{total}] {profile}")
            
            try:
                reels = self.extract_reels_data(profile)
                
                # Optionally get likes (slower)
                if get_likes and reels:
                    logging.info("  Fetching like counts...")
                    for reel in reels[:3]:  # Only top 3 to save time
                        likes = self.extract_likes_from_reel(reel['url'])
                        reel['likes'] = likes
                        time.sleep(1)
                
                self.all_results.extend(reels)
                
            except Exception as e:
                logging.error(f"  ✗ Error processing @{profile}: {e}")
                continue
            
            # Rate limiting
            time.sleep(2)
        
        logging.info(f"\n{'#'*60}")
        logging.info(f"EXTRACTION COMPLETE!")
        logging.info(f"Total videos collected: {len(self.all_results)}")
        logging.info(f"{'#'*60}\n")
    
    def save_results(self):
        """Save to CSV and JSON"""
        if not self.all_results:
            logging.warning("No results to save!")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # CSV
        csv_file = f"instagram_all_videos_{timestamp}.csv"
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Profile', 'URL', 'Shortcode', 'Views', 'Views Display', 'Likes'])
            
            for r in self.all_results:
                writer.writerow([
                    r['profile'],
                    r['url'],
                    r['shortcode'],
                    r['views'],
                    r['views_display'],
                    r.get('likes', '')
                ])
        
        # JSON
        json_file = f"instagram_all_videos_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.all_results, f, indent=2, ensure_ascii=False)
        
        logging.info(f"✓ Saved to:")
        logging.info(f"  - {csv_file}")
        logging.info(f"  - {json_file}")
        
        return csv_file, json_file
    
    def close(self):
        """Close browser"""
        self.driver.quit()


def main():
    print("\n" + "="*70)
    print("Instagram Auto Extractor - FAST & AUTOMATED")
    print("="*70)
    print("\nThis will automatically extract top 10 videos from all 43 profiles.")
    print("No approvals needed - runs fully automatically!")
    print("\nFeatures:")
    print("  ✓ Uses JavaScript for fast extraction")
    print("  ✓ Processes all 43 profiles automatically")  
    print("  ✓ Extracts view counts from reel thumbnails")
    print("  ✓ Saves to CSV and JSON")
    print("\nEstimated time: ~5-10 minutes")
    print("="*70)
    
    get_likes = input("\nDo you want to fetch like counts? (slower, Y/N): ").strip().upper() == 'Y'
    
    input("\nPress ENTER to start...")
    
    extractor = FastInstagramExtractor()
    
    try:
        # Login check
        extractor.check_login()
        
        # Process all profiles
        extractor.process_all_profiles(get_likes=get_likes)
        
        # Save results
        extractor.save_results()
        
        print("\n" + "="*70)
        print("✓ DONE! Check the CSV and JSON files.")
        print("="*70)
        
    except KeyboardInterrupt:
        logging.info("\n\nStopped by user")
        extractor.save_results()
    except Exception as e:
        logging.error(f"\nError: {e}")
        extractor.save_results()
    finally:
        input("\nPress ENTER to close browser...")
        extractor.close()


if __name__ == "__main__":
    main()
