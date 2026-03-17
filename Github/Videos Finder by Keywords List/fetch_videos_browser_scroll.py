#!/usr/bin/env python3
"""
Browser-Based YouTube Scraper (Selenium) — Manual Scroll Mode
Captures ALL content: Videos + Shorts exactly as YouTube shows.
You scroll the results page; script extracts once 400+ items are loaded.
Uses cookies.txt for authentication. Verified DOM selectors.
"""

import os
import sys
import json
import time
import random
import threading
import urllib.parse
from datetime import datetime

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from webdriver_manager.chrome import ChromeDriverManager
except ImportError:
    print("❌ pip install selenium webdriver-manager")
    sys.exit(1)

# --- CONFIG ---
INPUT_FILE  = 'finance_keywords.xlsx'   # ← keywords source (CSV, XLSX or JSON)
OUTPUT_FILE = 'finance_browser_raw.json'
COOKIE_FILE = 'www.youtube.com_cookies.txt'

def setup_driver():
    opts = Options()
    opts.add_argument("--start-maximized")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option('useAutomationExtension', False)
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=opts)

def load_cookies(driver, cookie_file):
    if not os.path.exists(cookie_file):
        print("⚠️ No cookie file found.")
        return
    print(f"🍪 Loading cookies...")
    with open(cookie_file, 'r') as f:
        for line in f:
            if line.startswith('#') or not line.strip():
                continue
            parts = line.strip().split('\t')
            if len(parts) >= 7:
                try:
                    driver.add_cookie({
                        'name': parts[5], 'value': parts[6],
                        'domain': parts[0], 'path': parts[2]
                    })
                except: pass
    print("✅ Cookies loaded.")

def extract_all_content(driver, keyword):
    """Extract ALL visible content using verified DOM selectors."""
    results = []
    
    # Wait for initial content to render
    try:
        WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "ytd-video-renderer, ytd-reel-shelf-renderer"))
        )
    except:
        pass
    
    # --- Use JavaScript to extract everything at once (MUCH faster & reliable) ---
    js_extract = """
    return (() => {
        const results = [];
        
        // 1. Regular Videos
        document.querySelectorAll('ytd-video-renderer').forEach((el, i) => {
            try {
                const titleEl = el.querySelector('#video-title');
                if (!titleEl) return;
                const title = titleEl.innerText || titleEl.getAttribute('title') || '';
                const url = titleEl.href || '';
                if (!url || !url.includes('watch?v=')) return;
                const videoId = url.split('watch?v=')[1].split('&')[0];
                
                // Channel
                const channelEl = el.querySelector('ytd-channel-name');
                const channel = channelEl ? channelEl.innerText.trim() : '';
                
                // Views & Upload
                const spans = el.querySelectorAll('#metadata-line span');
                let views = '', uploaded = '';
                spans.forEach(s => {
                    const t = s.innerText;
                    if (t.toLowerCase().includes('view')) views = t;
                    else if (t.toLowerCase().includes('ago') || t.toLowerCase().includes('stream')) uploaded = t;
                });
                
                // Duration
                const durEl = el.querySelector('ytd-thumbnail-overlay-time-status-renderer span');
                const duration = durEl ? durEl.innerText.trim() : '';
                
                // Description snippet
                const descEl = el.querySelector('.metadata-snippet-container');
                const desc = descEl ? descEl.innerText : '';
                
                results.push({
                    type: 'video', rank: results.length + 1,
                    video_id: videoId, title, url, channel,
                    views_text: views, uploaded_text: uploaded,
                    duration, description_snippet: desc
                });
            } catch(e) {}
        });
        
        // 2. Shorts (new view model selectors)
        document.querySelectorAll('a.shortsLockupViewModelHostEndpoint.shortsLockupViewModelHostOutsideMetadataEndpoint').forEach(el => {
            try {
                const title = el.innerText.trim();
                const url = el.href || '';
                let videoId = '';
                if (url.includes('/shorts/')) {
                    videoId = url.split('/shorts/')[1].split('?')[0];
                }
                if (!videoId || !title) return;
                
                results.push({
                    type: 'short', rank: results.length + 1,
                    video_id: videoId, title, url, channel: '',
                    views_text: '', uploaded_text: '',
                    duration: 'Short', description_snippet: ''
                });
            } catch(e) {}
        });
        
        // 2b. Shorts fallback (thumbnail links for views)
        document.querySelectorAll('a.shortsLockupViewModelHostEndpoint.reel-item-endpoint').forEach(el => {
            try {
                const url = el.href || '';
                let videoId = '';
                if (url.includes('/shorts/')) {
                    videoId = url.split('/shorts/')[1].split('?')[0];
                }
                // Check if we already have this short
                if (videoId && !results.some(r => r.video_id === videoId)) {
                    const title = el.getAttribute('aria-label') || el.getAttribute('title') || '';
                    results.push({
                        type: 'short', rank: results.length + 1,
                        video_id: videoId, title, url, channel: '',
                        views_text: '', uploaded_text: '',
                        duration: 'Short', description_snippet: ''
                    });
                }
            } catch(e) {}
        });
        
        return results;
    })();
    """
    
    try:
        extracted = driver.execute_script(js_extract)
        if extracted:
            for item in extracted:
                item['keyword'] = keyword
                item['scraped_at'] = datetime.now().isoformat()
            results = extracted
    except Exception as e:
        print(f" [JS Error: {e}]", end="")
    
    return results



def main():
    print("="*60)
    print("🖥️  YouTube Full Search Scraper (Manual Scroll Mode)")
    print("="*60)
    
    # Load keywords
    if not os.path.exists(INPUT_FILE):
        print(f"❌ {INPUT_FILE} not found"); return
        
    keyword_list = []
    if INPUT_FILE.endswith('.json'):
        with open(INPUT_FILE, 'r') as f:
            data = json.load(f)
            keyword_list = [d['Keyword'] for d in data if d.get('Keyword')] if isinstance(data[0], dict) else data
    elif INPUT_FILE.endswith('.xlsx') or INPUT_FILE.endswith('.xls'):
        import pandas as pd
        df = pd.read_excel(INPUT_FILE)
        keyword_list = df['Keyword'].dropna().astype(str).str.strip().tolist()
    else:
        import csv
        with open(INPUT_FILE, 'r') as f:
            reader = csv.DictReader(f)
            if 'Keyword' in reader.fieldnames:
                for row in reader:
                    if row['Keyword'].strip():
                        keyword_list.append(row['Keyword'].strip())
            else:
                f.seek(0)
                for line in f:
                    if line.strip() and ',' in line:
                        keyword_list.append(line.split(',')[0].strip())

    print(f"📖 Loaded {len(keyword_list):,} keywords.")
    
    
    # Resume
    processed_keywords = set()
    all_results = []
    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, 'r') as f:
                all_results = json.load(f)
                processed_keywords = set(item['keyword'] for item in all_results)
                print(f"🔄 Resuming... {len(processed_keywords)} keywords done.")
        except:
            pass
    
    # Launch
    print("\n🔧 Setting up Chrome...")
    driver = setup_driver()
    print("🌐 Navigating to YouTube...")
    driver.get("https://www.youtube.com")
    time.sleep(2)
    load_cookies(driver, COOKIE_FILE)
    driver.refresh()
    time.sleep(3)
    
    print("\n" + "="*60)
    print("🖐️  CHECK: Are you logged in? (avatar top-right)")
    print("   If not, log in manually now.")
    print("="*60)
    input("👉 Press ENTER to start...\n")
    
    try: driver.minimize_window()
    except: pass

    # Scrape
    total = len(keyword_list)
    try:
        for kw_idx, kw in enumerate(keyword_list):
            if kw in processed_keywords:
                continue
            
            print(f"[{kw_idx+1}/{total}] '{kw}'", end=" ")
            try:
                driver.get(f"https://www.youtube.com/results?search_query={urllib.parse.quote(kw)}")
                
                print(f"\n" + "-"*40)
                print(f"🤖 Keyword: '{kw}' | Auto-scrolling...")

                # ── Smart auto-scroll: scroll only when new items appear ──
                def get_count():
                    try:
                        return driver.execute_script(
                            "return document.querySelectorAll('ytd-video-renderer, ytd-grid-video-renderer, ytd-rich-item-renderer, a.shortsLockupViewModelHostEndpoint').length;"
                        )
                    except:
                        return 0

                def scroll_down():
                    driver.execute_script("window.scrollBy(0, window.innerHeight * 2);")

                TARGET = 200
                MAX_STALLS = 8      # stop after 8 scrolls with no new items
                stalls = 0
                prev_count = 0

                # Initial wait for page to render
                time.sleep(2.5)

                while True:
                    count = get_count()
                    sys.stdout.write(f"\r   🤖 Auto-scroll: {count} / {TARGET} items loaded...")
                    sys.stdout.flush()

                    if count >= TARGET:
                        print(f"\n   ✅ {TARGET} items reached! Extracting...")
                        break

                    if count > prev_count:
                        # New items appeared — scroll more, reset stall counter
                        stalls = 0
                        prev_count = count
                        scroll_down()
                        # Wait for new items to load (poll until count changes or 3s max)
                        deadline = time.time() + 3
                        while time.time() < deadline:
                            time.sleep(0.4)
                            if get_count() > count:
                                break
                    else:
                        # Nothing new loaded — try one more scroll
                        stalls += 1
                        if stalls >= MAX_STALLS:
                            print(f"\n   ⏹ No more items loading. Extracting {count} items...")
                            break
                        scroll_down()
                        time.sleep(2.5)
                
                content = extract_all_content(driver, kw)
                
                if content:
                    all_results.extend(content)
                    vids = sum(1 for c in content if c['type'] == 'video')
                    shorts = sum(1 for c in content if c['type'] == 'short')
                    print(f"→ {vids} videos, {shorts} shorts ✅")
                else:
                    print("→ 0 results ⚠️")
                
                if (kw_idx + 1) % 5 == 0:
                    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
                        json.dump(all_results, f, ensure_ascii=False)
                    print("  💾 Saved.")
                
                # Small random delay between keywords
                time.sleep(random.uniform(1, 2))
                
            except Exception as e:
                print(f"→ ❌ {e}")
                
    except KeyboardInterrupt:
        print("\n🛑 Stopped.")
    finally:
        print("\n💾 Final save...")
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=2, ensure_ascii=False)
        driver.quit()
        
        total_v = sum(1 for r in all_results if r.get('type') == 'video')
        total_s = sum(1 for r in all_results if r.get('type') == 'short')
        print(f"\n✨ Done! {total_v} videos + {total_s} shorts = {len(all_results)} total")

if __name__ == "__main__":
    main()
