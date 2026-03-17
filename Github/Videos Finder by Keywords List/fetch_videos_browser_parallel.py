#!/usr/bin/env python3
"""
Parallel Headless Browser-Based YouTube Scraper
Captures Video + Shorts rankings by fully scrolling the page in the background.
Uses 3 parallel Chrome instances.
"""

import os
import sys
import json
import time
import random
import threading
import urllib.parse
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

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
INPUT_FILE  = 'finance_keywords.xlsx'
OUTPUT_FILE = 'finance_browser_raw.json'
COOKIE_FILE = 'www.youtube.com_cookies.txt'
CONCURRENCY = 5
TARGET_ITEMS = 200
MAX_STALLS = 8

write_lock = threading.Lock()
print_lock = threading.Lock()

# Shared state
all_results = []
processed_keywords = set()
total_keywords = 0
done_count = 0

def log(msg):
    with print_lock:
        sys.stdout.write(msg + "\n")
        sys.stdout.flush()

def setup_driver():
    opts = Options()
    # opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1920,1080")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option('useAutomationExtension', False)
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--mute-audio")
    
    # ⚡ Speed optimization: Disable images to make it super fast
    prefs = {"profile.managed_default_content_settings.images": 2}
    opts.add_experimental_option("prefs", prefs)

    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=opts)

def load_cookies(driver, cookie_file):
    if not os.path.exists(cookie_file):
        return False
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
    return True

def extract_all_content(driver, keyword):
    try:
        WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "ytd-video-renderer, ytd-reel-shelf-renderer"))
        )
    except:
        pass
    
    js_extract = """
    return (() => {
        const results = [];
        document.querySelectorAll('ytd-video-renderer').forEach((el, i) => {
            try {
                const titleEl = el.querySelector('#video-title');
                if (!titleEl) return;
                const title = titleEl.innerText || titleEl.getAttribute('title') || '';
                const url = titleEl.href || '';
                if (!url || !url.includes('watch?v=')) return;
                const videoId = url.split('watch?v=')[1].split('&')[0];
                const channelEl = el.querySelector('ytd-channel-name');
                const channel = channelEl ? channelEl.innerText.trim() : '';
                const spans = el.querySelectorAll('#metadata-line span');
                let views = '', uploaded = '';
                spans.forEach(s => {
                    const t = s.innerText;
                    if (t.toLowerCase().includes('view')) views = t;
                    else if (t.toLowerCase().includes('ago') || t.toLowerCase().includes('stream')) uploaded = t;
                });
                const durEl = el.querySelector('ytd-thumbnail-overlay-time-status-renderer span');
                const duration = durEl ? durEl.innerText.trim() : '';
                const descEl = el.querySelector('.metadata-snippet-container');
                const desc = descEl ? descEl.innerText : '';
                
                results.push({ type: 'video', rank: results.length + 1, video_id: videoId, title, url, channel, views_text: views, uploaded_text: uploaded, duration, description_snippet: desc });
            } catch(e) {}
        });
        document.querySelectorAll('a.shortsLockupViewModelHostEndpoint.shortsLockupViewModelHostOutsideMetadataEndpoint').forEach(el => {
            try {
                const title = el.innerText.trim();
                const url = el.href || '';
                let videoId = '';
                if (url.includes('/shorts/')) videoId = url.split('/shorts/')[1].split('?')[0];
                if (!videoId || !title) return;
                results.push({ type: 'short', rank: results.length + 1, video_id: videoId, title, url, channel: '', views_text: '', uploaded_text: '', duration: 'Short', description_snippet: '' });
            } catch(e) {}
        });
        document.querySelectorAll('a.shortsLockupViewModelHostEndpoint.reel-item-endpoint').forEach(el => {
            try {
                const url = el.href || '';
                let videoId = '';
                if (url.includes('/shorts/')) videoId = url.split('/shorts/')[1].split('?')[0];
                if (videoId && !results.some(r => r.video_id === videoId)) {
                    const title = el.getAttribute('aria-label') || el.getAttribute('title') || '';
                    results.push({ type: 'short', rank: results.length + 1, video_id: videoId, title, url, channel: '', views_text: '', uploaded_text: '', duration: 'Short', description_snippet: '' });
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
            return extracted
    except Exception as e:
        log(f" [JS Error: {e}]")
    return []

def worker_routine(thread_id, keywords):
    global done_count
    
    def init_browser():
        log(f"[T{thread_id}] 🌐 Starting browser...")
        d = setup_driver()
        d.set_page_load_timeout(30)
        d.get("https://www.youtube.com")
        time.sleep(2)
        load_cookies(d, COOKIE_FILE)
        d.refresh()
        time.sleep(3)
        return d

    driver = init_browser()

    for kw in keywords:
        retry_count = 0
        success = False
        
        while not success and retry_count < 2:
            try:
                if retry_count == 0:
                    with write_lock:
                        done_count += 1
                        idx = done_count
                    log(f"[T{thread_id}] [{idx}/{total_keywords}] Keyword: '{kw}'")
                else:
                    log(f"[T{thread_id}] 🔄 Retrying keyword: '{kw}'")
                
                driver.get(f"https://www.youtube.com/results?search_query={urllib.parse.quote(kw)}")
                time.sleep(1.0)  # Reduced from 2.5s

                def get_count():
                    try: return driver.execute_script("return document.querySelectorAll('ytd-video-renderer, ytd-grid-video-renderer, ytd-rich-item-renderer, a.shortsLockupViewModelHostEndpoint').length;")
                    except: return 0

                def scroll_down():
                    driver.execute_script("window.scrollBy(0, window.innerHeight * 2);")

                stalls = 0
                prev_count = 0
                while True:
                    count = get_count()
                    if count >= TARGET_ITEMS: break
                    if count > prev_count:
                        stalls = 0
                        prev_count = count
                        scroll_down()
                        deadline = time.time() + 2.0  # Reduced from 3s
                        while time.time() < deadline:
                            time.sleep(0.3)
                            if get_count() > count: break
                    else:
                        stalls += 1
                        if stalls >= MAX_STALLS: break
                        scroll_down()
                        time.sleep(1.0)  # Reduced from 2.5s

                content = extract_all_content(driver, kw)
                if content:
                    vids = sum(1 for c in content if c['type'] == 'video')
                    shorts = sum(1 for c in content if c['type'] == 'short')
                    log(f"    └─> '{kw}': {vids} videos, {shorts} shorts ✅ (total: {len(content)})")
                    with write_lock:
                        all_results.extend(content)
                        if idx % 5 == 0:
                            with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
                                json.dump(all_results, f, ensure_ascii=False)
                else:
                    log(f"    └─> '{kw}': 0 results ⚠️")
                
                success = True
                time.sleep(random.uniform(1.5, 3.0))

            except Exception as e:
                log(f"[T{thread_id}] ❌ Error on '{kw}': {e}")
                retry_count += 1
                try: driver.quit()
                except: pass
                if retry_count < 2:
                    log(f"[T{thread_id}] 🔄 Restarting browser instance...")
                    driver = init_browser()
            
    try: driver.quit()
    except: pass

def main():
    global total_keywords
    print("="*60)
    print("🖥️  YouTube Full Search Scraper (Parallel Headless Mode)")
    print("="*60)
    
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

    print(f"📖 Loaded {len(keyword_list):,} total keywords.")

    if os.path.exists(OUTPUT_FILE):
        try:
            with open(OUTPUT_FILE, 'r') as f:
                data = json.load(f)
                all_results.extend(data)
                for item in all_results:
                    processed_keywords.add(item['keyword'])
            print(f"🔄 Resuming... {len(processed_keywords):,} keywords already done.")
        except: pass

    pending_keywords = [kw for kw in keyword_list if kw not in processed_keywords]
    total_keywords = len(keyword_list)
    global done_count
    done_count = len(processed_keywords)
    
    if not pending_keywords:
        print("✅ All done!")
        return

    print(f"🚀 Starting {CONCURRENCY} parallel headless browsers for {len(pending_keywords)} keywords...")
    
    # Split keywords into chunks
    chunks = [pending_keywords[i::CONCURRENCY] for i in range(CONCURRENCY)]
    
    # Run thread pool
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as executor:
        futures = []
        for i in range(CONCURRENCY):
            futures.append(executor.submit(worker_routine, i+1, chunks[i]))
        for f in futures:
            try:
                f.result() # Wait for completion
            except Exception as e:
                log(f"Thread failed: {e}")

    print("\n💾 Final save...")
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
        
    total_v = sum(1 for r in all_results if r.get('type') == 'video')
    total_s = sum(1 for r in all_results if r.get('type') == 'short')
    print(f"\n✨ Done! {total_v} videos + {total_s} shorts = {len(all_results)} total")

if __name__ == "__main__":
    main()
