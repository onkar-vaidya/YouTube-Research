#!/usr/bin/env python3
"""
Instagram Saved Videos - URLs ONLY
Just extracts the video links, nothing else
"""

import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def main():
    print("="*80)
    print("Instagram Saved Videos - URLs ONLY")
    print("="*80)
    
    # Setup Chrome
    chrome_options = Options()
    chrome_options.add_argument('--start-maximized')
    
    print("\n[1] Starting Chrome...")
    driver = webdriver.Chrome(options=chrome_options)
    
    try:
        # Login
        print("\n[2] Opening Instagram...")
        driver.get('https://www.instagram.com')
        
        print("\n" + "="*80)
        print("🔐 LOG IN TO INSTAGRAM")
        print("="*80)
        print("Then go to: Profile → Saved → All Posts")
        print("Press ENTER when ready...")
        input()
        
        # Scroll to load everything - AGGRESSIVE SCROLLING
        print("\n[3] Scrolling to load ALL videos (this may take a while)...")
        
        last_height = 0
        same_height_count = 0  # Must see same height 3 times in a row
        scroll_count = 0
        max_scrolls = 100  # Increased limit
        
        while scroll_count < max_scrolls:
            # Scroll to bottom
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(4)  # Longer wait for Instagram's lazy loading
            
            current_height = driver.execute_script("return document.body.scrollHeight")
            scroll_count += 1
            
            print(f"  Scroll {scroll_count}: {current_height} px", end='\r')
            
            # Check if height stopped changing
            if current_height == last_height:
                same_height_count += 1
                if same_height_count >= 3:  # Need 3 consecutive identical heights
                    print(f"\n  ✓ Reached bottom after {scroll_count} scrolls!")
                    break
            else:
                same_height_count = 0  # Reset counter if height changed
            
            last_height = current_height
        
        # Get URLs
        print("\n[4] Extracting URLs...")
        
        urls = driver.execute_script("""
            const urls = new Set();
            document.querySelectorAll('a[href*="/p/"], a[href*="/reel/"]').forEach(link => {
                const href = link.href.split('?')[0];  // Remove query params
                if (href.includes('/p/') || href.includes('/reel/')) {
                    urls.add(href);
                }
            });
            return Array.from(urls);
        """)
        
        print(f"\n✓ Found {len(urls)} videos")
        
        # Save to file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'instagram_urls_{timestamp}.txt'
        
        with open(filename, 'w') as f:
            for url in urls:
                f.write(url + '\n')
        
        print(f"\n✅ DONE!")
        print(f"\n📄 Saved to: {filename}")
        print(f"   Total: {len(urls)} URLs")
        
        # Also print them
        print(f"\n📋 URLs:")
        for i, url in enumerate(urls, 1):
            print(f"  {i}. {url}")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
    
    finally:
        print("\n" + "="*80)
        print("Press ENTER to close...")
        input()
        driver.quit()

if __name__ == '__main__':
    main()
