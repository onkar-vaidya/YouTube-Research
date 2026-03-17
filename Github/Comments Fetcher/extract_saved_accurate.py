#!/usr/bin/env python3
"""
Instagram Saved Videos - Accurate Extractor
Clicks on like counts to get exact views and likes from popups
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
from selenium.common.exceptions import TimeoutException, NoSuchElementException

def extract_from_popup(driver):
    """Click like count and extract data from popup"""
    try:
        # Wait a bit for page to load
        time.sleep(3)
        
        # Try to find and click the like count span
        like_count_selectors = [
            "//span[contains(text(), 'likes')]",
            "//span[contains(text(), 'like')]",
            "//a[contains(@href, '/liked_by/')]",
            "//section//span[contains(text(), 'like')]"
        ]
        
        clicked = False
        for selector in like_count_selectors:
            try:
                element = driver.find_element(By.XPATH, selector)
                driver.execute_script("arguments[0].scrollIntoView(true);", element)
                time.sleep(0.5)
                element.click()
                clicked = True
                print("    ✓ Clicked like count")
                time.sleep(2)  # Wait for popup
                break
            except:
                continue
        
        if not clicked:
            print("    ⚠ Could not click like count, trying direct extraction")
        
        # Extract data using JavaScript
        data = driver.execute_script("""
            const result = {
                url: window.location.href,
                views: 'N/A',
                likes: 'N/A'
            };
            
            // Look for views count (usually in format "123,456 views" or "1.2M views")
            const allText = document.body.innerText;
            
            // Try to find views
            const viewMatch = allText.match(/([\d,\.KM]+)\\s+views?/i);
            if (viewMatch) {
                result.views = viewMatch[1];
            }
            
            // Try to find likes from popup or page
            const likeMatch = allText.match(/([\d,\.KM]+)\\s+likes?/i);
            if (likeMatch) {
                result.likes = likeMatch[1];
            }
            
            // Alternative: try to get from specific elements
            const likeSpans = document.querySelectorAll('span');
            for (let span of likeSpans) {
                const text = span.textContent.trim();
                
                // Check for view count
                if (text.includes('views') && result.views === 'N/A') {
                    const match = text.match(/([\d,\.KM]+)/);
                    if (match) result.views = match[1];
                }
                
                // Check for like count
                if (text.includes('likes') && result.likes === 'N/A') {
                    const match = text.match(/([\d,\.KM]+)/);
                    if (match) result.likes = match[1];
                }
            }
            
            return result;
        """)
        
        # Close popup if it's open
        try:
            driver.execute_script("""
                const closeButton = document.querySelector('svg[aria-label="Close"]');
                if (closeButton) {
                    closeButton.closest('button').click();
                }
            """)
            time.sleep(0.5)
        except:
            pass
        
        return data
        
    except Exception as e:
        print(f"    ✗ Error: {e}")
        return {
            'url': driver.current_url,
            'views': 'ERROR',
            'likes': 'ERROR'
        }

def extract_all_tabs(driver, tab_handles, video_urls):
    """Extract data from all open tabs"""
    results = []
    
    for i, (handle, url) in enumerate(zip(tab_handles, video_urls)):
        print(f"\n[{i+1}/{len(video_urls)}] Processing: {url}")
        
        try:
            # Switch to this tab
            driver.switch_to.window(handle)
            
            # Extract data by clicking popup
            data = extract_from_popup(driver)
            
            print(f"    Views: {data['views']}, Likes: {data['likes']}")
            results.append(data)
            
        except Exception as e:
            print(f"    ✗ Error: {e}")
            results.append({
                'url': url,
                'views': 'ERROR',
                'likes': 'ERROR'
            })
    
    return results

def main():
    print("=" * 80)
    print("Instagram Saved Videos - Accurate Extraction (Click Popup Method)")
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
        print("\nOnce logged in, navigate to: Profile → Saved → All Posts")
        print("Then come back here and press ENTER to continue...")
        input()
        
        # Step 2: Scroll to load ALL saved videos
        print("\n[3] Scrolling to load ALL saved videos...")
        
        last_height = 0
        scroll_count = 0
        max_scrolls = 50
        
        while scroll_count < max_scrolls:
            current_height = driver.execute_script("return document.body.scrollHeight")
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            scroll_count += 1
            
            print(f"  Scroll {scroll_count}: Height = {current_height}")
            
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
                if ((href.includes('/p/') || href.includes('/reel/')) && !urls.includes(href)) {
                    urls.push(href);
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
        
        # Step 4: Open videos in tabs (batches of 20)
        print(f"\n[5] Opening videos in tabs (batches of 20)...")
        
        batch_size = 20
        all_results = []
        
        for batch_start in range(0, len(video_urls), batch_size):
            batch_urls = video_urls[batch_start:batch_start + batch_size]
            batch_num = (batch_start // batch_size) + 1
            total_batches = (len(video_urls) + batch_size - 1) // batch_size
            
            print(f"\n{'='*80}")
            print(f"BATCH {batch_num}/{total_batches} ({len(batch_urls)} videos)")
            print(f"{'='*80}")
            
            # Open tabs for this batch
            tab_handles = []
            for i, url in enumerate(batch_urls):
                if i == 0:
                    driver.get(url)
                    tab_handles.append(driver.current_window_handle)
                else:
                    driver.execute_script(f"window.open('{url}', '_blank');")
                    time.sleep(0.3)
                    tab_handles.append(driver.window_handles[-1])
                
                print(f"  Opened tab {i+1}/{len(batch_urls)}", end='\r')
            
            print(f"\n✓ All {len(batch_urls)} tabs opened! Extracting data...")
            
            # Extract data from all tabs
            batch_results = extract_all_tabs(driver, tab_handles, batch_urls)
            all_results.extend(batch_results)
            
            # Close all tabs except the first one
            for handle in tab_handles[1:]:
                driver.switch_to.window(handle)
                driver.close()
            
            driver.switch_to.window(driver.window_handles[0])
            
            print(f"\n✓ Batch {batch_num} complete!")
        
        # Step 5: Save results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        csv_file = f'instagram_saved_videos_{timestamp}.csv'
        json_file = f'instagram_saved_videos_{timestamp}.json'
        
        print(f"\n[6] Saving results...")
        
        # Save CSV
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['url', 'views', 'likes'])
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
