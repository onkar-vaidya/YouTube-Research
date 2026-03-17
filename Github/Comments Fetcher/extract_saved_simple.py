#!/usr/bin/env python3
"""
Instagram Saved Videos - Simple Extractor
Extracts: URL, Likes, Comments (20 tabs at once)
"""

import time
import csv
import json
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def parse_count(text):
    """Parse Instagram count like '1.2M', '45K', '892' to actual numbers"""
    if not text or text == 'N/A':
        return 'N/A'
    
    text = text.strip().replace(',', '')
    
    try:
        if 'M' in text:
            return int(float(text.replace('M', '')) * 1_000_000)
        elif 'K' in text:
            return int(float(text.replace('K', '')) * 1_000)
        else:
            return int(text)
    except:
        return text

def extract_video_data(driver, tab_handles, video_urls):
    """Extract likes and comments from all open tabs"""
    results = []
    
    for i, (handle, url) in enumerate(zip(tab_handles, video_urls)):
        print(f"\n[{i+1}/{len(video_urls)}] {url}")
        
        try:
            # Switch to this tab
            driver.switch_to.window(handle)
            time.sleep(2)  # Wait for content to load
            
            # Extract data using JavaScript
            data = driver.execute_script("""
                const result = {
                    url: window.location.href,
                    likes: 'N/A',
                    comments: 'N/A'
                };
                
                // Get all buttons (like and comment buttons)
                const buttons = document.querySelectorAll('button, a');
                
                for (let btn of buttons) {
                    const ariaLabel = btn.getAttribute('aria-label') || '';
                    const text = btn.textContent.trim();
                    
                    // Try to find likes
                    if (ariaLabel.toLowerCase().includes('like') || text.includes('like')) {
                        // Look for number in button or nearby span
                        const spans = btn.querySelectorAll('span');
                        for (let span of spans) {
                            const num = span.textContent.trim();
                            if (num.match(/^[\\d,\\.KM]+$/)) {
                                result.likes = num;
                                break;
                            }
                        }
                    }
                    
                    // Try to find comments
                    if (ariaLabel.toLowerCase().includes('comment') || text.includes('comment')) {
                        const spans = btn.querySelectorAll('span');
                        for (let span of spans) {
                            const num = span.textContent.trim();
                            if (num.match(/^[\\d,\\.KM]+$/)) {
                                result.comments = num;
                                break;
                            }
                        }
                    }
                }
                
                // Alternative: search for text patterns
                const allText = document.body.innerText;
                
                if (result.likes === 'N/A') {
                    const likeMatch = allText.match(/([\\d,\\.KM]+)\\s*likes?/i);
                    if (likeMatch) result.likes = likeMatch[1];
                }
                
                if (result.comments === 'N/A') {
                    const commentMatch = allText.match(/([\\d,\\.KM]+)\\s*comments?/i);
                    if (commentMatch) result.comments = commentMatch[1];
                }
                
                return result;
            """)
            
            # Parse counts
            likes = parse_count(data['likes'])
            comments = parse_count(data['comments'])
            
            result = {
                'url': url,
                'likes': likes,
                'comments': comments
            }
            
            print(f"  Likes: {likes}, Comments: {comments}")
            results.append(result)
            
        except Exception as e:
            print(f"  ERROR: {e}")
            results.append({
                'url': url,
                'likes': 'ERROR',
                'comments': 'ERROR'
            })
    
    return results

def main():
    print("=" * 80)
    print("Instagram Saved Videos - Simple Extractor (URL + Likes + Comments)")
    print("=" * 80)
    
    # Setup Chrome
    chrome_options = Options()
    chrome_options.add_argument('--start-maximized')
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')
    chrome_options.add_experimental_option('excludeSwitches', ['enable-automation'])
    
    print("\n[1] Starting Chrome browser...")
    driver = webdriver.Chrome(options=chrome_options)
    
    try:
        # Login
        print("\n[2] Opening Instagram...")
        driver.get('https://www.instagram.com')
        
        print("\n" + "="*80)
        print("🔐 LOG IN TO INSTAGRAM")
        print("="*80)
        print("\nThen go to: Profile → Saved → All Posts")
        print("Press ENTER when ready...")
        input()
        
        # Scroll to load all videos
        print("\n[3] Scrolling to load all saved videos...")
        
        last_height = 0
        scroll_count = 0
        
        while scroll_count < 50:
            current_height = driver.execute_script("return document.body.scrollHeight")
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            scroll_count += 1
            
            print(f"  Scroll {scroll_count}: {current_height} px", end='\r')
            
            if current_height == last_height:
                print(f"\n  ✓ Done! Scrolled {scroll_count} times")
                break
            
            last_height = current_height
        
        # Extract URLs
        print("\n[4] Extracting video URLs...")
        
        video_urls = driver.execute_script("""
            const urls = new Set();
            document.querySelectorAll('a[href*="/p/"], a[href*="/reel/"]').forEach(link => {
                const href = link.href;
                if (href.includes('/p/') || href.includes('/reel/')) {
                    urls.add(href);
                }
            });
            return Array.from(urls);
        """)
        
        print(f"\n✓ Found {len(video_urls)} videos")
        
        if len(video_urls) == 0:
            print("\n❌ No videos found!")
            return
        
        # Process in batches of 20
        print(f"\n[5] Processing in batches of 20...")
        
        batch_size = 20
        all_results = []
        
        for batch_start in range(0, len(video_urls), batch_size):
            batch_urls = video_urls[batch_start:batch_start + batch_size]
            batch_num = (batch_start // batch_size) + 1
            total_batches = (len(video_urls) + batch_size - 1) // batch_size
            
            print(f"\n{'='*80}")
            print(f"BATCH {batch_num}/{total_batches} - {len(batch_urls)} videos")
            print(f"{'='*80}")
            
            # Open tabs
            tab_handles = []
            print("\nOpening tabs...")
            for i, url in enumerate(batch_urls):
                if i == 0:
                    driver.get(url)
                    tab_handles.append(driver.current_window_handle)
                else:
                    driver.execute_script(f"window.open('{url}', '_blank');")
                    time.sleep(0.2)
                    tab_handles.append(driver.window_handles[-1])
                
                print(f"  {i+1}/{len(batch_urls)} tabs opened", end='\r')
            
            print(f"\n✓ All tabs opened! Extracting data...")
            
            # Extract data
            batch_results = extract_video_data(driver, tab_handles, batch_urls)
            all_results.extend(batch_results)
            
            # Close extra tabs
            for handle in tab_handles[1:]:
                driver.switch_to.window(handle)
                driver.close()
            
            driver.switch_to.window(driver.window_handles[0])
            print(f"\n✓ Batch {batch_num} complete!")
        
        # Save results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        csv_file = f'instagram_saved_{timestamp}.csv'
        json_file = f'instagram_saved_{timestamp}.json'
        
        print(f"\n[6] Saving results...")
        
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['url', 'likes', 'comments'])
            writer.writeheader()
            writer.writerows(all_results)
        
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=2)
        
        print(f"\n✅ SUCCESS!")
        print(f"\n📊 Results:")
        print(f"   CSV:  {csv_file}")
        print(f"   JSON: {json_file}")
        print(f"   Total: {len(all_results)} videos")
        
        # Summary
        valid = [r for r in all_results if r['likes'] != 'ERROR']
        print(f"\n   ✓ Extracted: {len(valid)}")
        print(f"   ✗ Errors: {len(all_results) - len(valid)}")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        print("\n" + "="*80)
        print("Press ENTER to close...")
        input()
        driver.quit()

if __name__ == '__main__':
    main()
