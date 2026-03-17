#!/usr/bin/env python3
"""
Fast Instagram Saved Videos Extractor - Parallel Tab Method
Opens multiple tabs at once to extract views, likes, comments from saved videos
"""

import time
import csv
import json
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options

def parse_count(count_str):
    """Parse Instagram count strings like '1.2M', '45K', '892' to numbers"""
    if not count_str or count_str == 'N/A':
        return 'N/A'
    
    count_str = count_str.strip().replace(',', '')
    
    if 'M' in count_str:
        return float(count_str.replace('M', '')) * 1_000_000
    elif 'K' in count_str:
        return float(count_str.replace('K', '')) * 1_000
    else:
        try:
            return int(count_str)
        except:
            return count_str

def extract_video_data(driver, tab_handles, video_urls):
    """Extract data from all open tabs"""
    results = []
    
    for i, (handle, url) in enumerate(zip(tab_handles, video_urls)):
        print(f"\n[{i+1}/{len(video_urls)}] Processing: {url}")
        
        try:
            # Switch to this tab
            driver.switch_to.window(handle)
            time.sleep(2)  # Wait for content to load
            
            # Execute JavaScript to extract data
            data = driver.execute_script("""
                const result = {
                    url: window.location.href,
                    views: 'N/A',
                    likes: 'N/A',
                    comments: 'N/A'
                };
                
                // Try to find views (for reels)
                const viewElements = document.querySelectorAll('span, div');
                for (let el of viewElements) {
                    const text = el.textContent.trim();
                    if (text.includes(' views') || text.match(/^[\d.,KM]+ views$/i)) {
                        result.views = text.replace(' views', '').replace('views', '').trim();
                        break;
                    }
                }
                
                // Try to find likes
                const likeButtons = document.querySelectorAll('button[aria-label*="like"], section button');
                for (let btn of likeButtons) {
                    const nextSpan = btn.querySelector('span');
                    if (nextSpan && nextSpan.textContent.match(/^[\d.,KM]+$/)) {
                        result.likes = nextSpan.textContent.trim();
                        break;
                    }
                }
                
                // Alternative: find likes in spans
                if (result.likes === 'N/A') {
                    const spans = document.querySelectorAll('span');
                    for (let span of spans) {
                        const text = span.textContent.trim();
                        if (text.match(/^[\d.,KM]+ likes?$/i)) {
                            result.likes = text.replace(/likes?/i, '').trim();
                            break;
                        }
                    }
                }
                
                // Try to find comments
                const commentButtons = document.querySelectorAll('button[aria-label*="comment"], a[href*="/comments"]');
                for (let btn of commentButtons) {
                    const span = btn.querySelector('span');
                    if (span && span.textContent.match(/^[\d.,KM]+$/)) {
                        result.comments = span.textContent.trim();
                        break;
                    }
                }
                
                // Alternative: count comment sections
                const commentSection = document.querySelector('ul[role="list"]');
                if (commentSection && result.comments === 'N/A') {
                    const commentItems = commentSection.querySelectorAll('li');
                    if (commentItems.length > 0) {
                        result.comments = commentItems.length.toString();
                    }
                }
                
                return result;
            """)
            
            print(f"  ✓ Views: {data['views']}, Likes: {data['likes']}, Comments: {data['comments']}")
            results.append(data)
            
        except Exception as e:
            print(f"  ✗ Error: {e}")
            results.append({
                'url': url,
                'views': 'ERROR',
                'likes': 'ERROR',
                'comments': 'ERROR'
            })
    
    return results

def main():
    print("=" * 80)
    print("Instagram Saved Videos - Parallel Extraction")
    print("=" * 80)
    
    # Setup Chrome options
    chrome_options = Options()
    chrome_options.add_argument('--start-maximized')
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')
    chrome_options.add_experimental_option('excludeSwitches', ['enable-automation'])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    # Initialize driver
    print("\n[1] Starting Chrome browser...")
    driver = webdriver.Chrome(options=chrome_options)
    
    try:
        # Step 1: Go to Instagram and wait for manual login
        print("\n[2] Opening Instagram...")
        driver.get('https://www.instagram.com')
        
        print("\n" + "="*80)
        print("🔐 PLEASE LOG IN TO INSTAGRAM IN THE BROWSER WINDOW")
        print("="*80)
        print("\nOnce logged in, navigate to your profile and open the 'Saved' section.")
        print("Then come back here and press ENTER to continue...")
        input()
        
        # Step 2: Scroll to load ALL saved videos
        print("\n[3] Scrolling to load ALL saved videos...")
        
        last_height = 0
        scroll_count = 0
        max_scrolls = 50  # Safety limit
        
        while scroll_count < max_scrolls:
            # Get current height
            current_height = driver.execute_script("return document.body.scrollHeight")
            
            # Scroll to bottom
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)  # Wait for content to load
            scroll_count += 1
            
            print(f"  Scroll {scroll_count}: Height = {current_height}")
            
            # If height hasn't changed, we've reached the bottom
            if current_height == last_height:
                print(f"  ✓ Reached bottom after {scroll_count} scrolls")
                break
            
            last_height = current_height
        
        # Step 3: Extract all video URLs
        print("\n[4] Extracting saved video URLs...")
        
        video_urls = driver.execute_script("""
            const urls = [];
            const links = document.querySelectorAll('a[href*="/p/"], a[href*="/reel/"]');
            
            for (let link of links) {
                const href = link.href;
                if (href.includes('/p/') || href.includes('/reel/')) {
                    // Make sure it's a full URL
                    if (!urls.includes(href)) {
                        urls.push(href);
                    }
                }
            }
            
            return urls;
        """)
        
        print(f"\n✓ Found {len(video_urls)} saved videos")
        
        if len(video_urls) == 0:
            print("\n❌ No videos found! Make sure you're on the Saved page.")
            return
        
        # Show first few URLs
        print("\nFirst few videos:")
        for i, url in enumerate(video_urls[:5]):
            print(f"  {i+1}. {url}")
        if len(video_urls) > 5:
            print(f"  ... and {len(video_urls) - 5} more")
        
        # Step 4: Open all videos in separate tabs (in batches of 20)
        print(f"\n[5] Opening videos in tabs (batches of 20)...")
        
        batch_size = 20
        all_results = []
        
        for batch_start in range(0, len(video_urls), batch_size):
            batch_urls = video_urls[batch_start:batch_start + batch_size]
            batch_num = (batch_start // batch_size) + 1
            total_batches = (len(video_urls) + batch_size - 1) // batch_size
            
            print(f"\n--- Batch {batch_num}/{total_batches} ({len(batch_urls)} videos) ---")
            
            # Open tabs for this batch
            tab_handles = []
            for i, url in enumerate(batch_urls):
                if i == 0:
                    # Use current tab for first URL
                    driver.get(url)
                    tab_handles.append(driver.current_window_handle)
                else:
                    # Open new tab
                    driver.execute_script(f"window.open('{url}', '_blank');")
                    time.sleep(0.3)  # Small delay between opening tabs
                    tab_handles.append(driver.window_handles[-1])
                
                print(f"  Opened tab {i+1}/{len(batch_urls)}")
            
            print(f"\n✓ All {len(batch_urls)} tabs opened! Now extracting data...")
            
            # Extract data from all tabs
            batch_results = extract_video_data(driver, tab_handles, batch_urls)
            all_results.extend(batch_results)
            
            # Close all tabs except the first one
            for handle in tab_handles[1:]:
                driver.switch_to.window(handle)
                driver.close()
            
            # Switch back to first tab
            driver.switch_to.window(driver.window_handles[0])
        
        # Step 5: Save results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        csv_file = f'instagram_saved_videos_{timestamp}.csv'
        json_file = f'instagram_saved_videos_{timestamp}.json'
        
        print(f"\n[6] Saving results...")
        
        # Save CSV
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['url', 'views', 'likes', 'comments'])
            writer.writeheader()
            writer.writerows(all_results)
        
        # Save JSON
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=2)
        
        print(f"\n✅ SUCCESS!")
        print(f"\n📊 Results saved:")
        print(f"   CSV:  {csv_file}")
        print(f"   JSON: {json_file}")
        print(f"\n📈 Extracted {len(all_results)} videos")
        
        # Show summary
        valid_results = [r for r in all_results if r['views'] != 'ERROR']
        print(f"   ✓ Successful: {len(valid_results)}")
        print(f"   ✗ Errors: {len(all_results) - len(valid_results)}")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        print("\n" + "="*80)
        print("Press ENTER to close browser and exit...")
        input()
        driver.quit()

if __name__ == '__main__':
    main()
