"""
================================================================================
YouTube Keyword Scraper (Autocomplete) - Optimized
================================================================================
This script extracts high-value keywords from YouTube's autocomplete API.
It utilizes word-trimming for broad seed expansion and contextual modifiers
for deep, targeted keyword generation.

Standard Operating Procedure (SOP):
1. Update `SEED_KEYWORDS` with your core focus topics.
2. Update `CORE_TERMS` to include mandatory keywords (for filtering out noise).
3. Adjust `MAX_KEYWORDS` and `THREADS` if necessary (default: 6 threads).
4. Run the script. It will output CSV and Excel files.
================================================================================
"""

import requests
import time
import threading
import queue
import json
import os
import random
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

# ==============================================================================
# 1. USER CONFIGURATION (SOP - Update these lists)
# ==============================================================================

# Put your core seed keywords here (e.g., 50-100 broad topics).
# Example: "best running shoes", "running shoes for flat feet"
SEED_KEYWORDS = [
    # "put your seed keyword here",
    # "another seed keyword here",
]

# Modifiers appended to the end of original seed queries
# Example: "review", "india", "2025", "under 5000"
APPEND_MODIFIERS = [
    # "review",
    # "india",
]

# Modifiers prepended to the start of original seed queries
# Example: "best", "top", "how to"
PREPEND_MODIFIERS = [
    # "best",
    # "top",
]

# Core terms: Scraped keywords MUST contain at least one of these to be deemed relevant
# Put a list of mandatory words (brands, core products, intent words) to filter out noise.
CORE_TERMS = [
    # "shoes",
    # "sneakers",
    # "nike",
]

# Negative keywords that trigger immediate exclusion
# Words you definitely DO NOT want (e.g. "free", "crack", "torrent")
FILTER_KEYWORDS = [
    "free", "porn", "sex", "xxx", "hentai",
    "download", "mp3", "torrent",
    # add other negative keywords here
]


# ==============================================================================
# 2. RUNTIME AND SYSTEM SETTINGS
# ==============================================================================

MAX_KEYWORDS = 50000
MAX_DEPTH = 3
THREADS = 6
MAX_REQUESTS_PER_SEC = 8

OUTPUT_CSV = "output_keywords.csv"
OUTPUT_XLSX = "output_keywords.xlsx"
OUTPUT_TREE = "keyword_tree.csv"
OUTPUT_SEEDS = "keywords_by_seed.csv"

# Optional proxies ("http://ip:port") to avoid rate limiting
PROXIES = []

# Multiple regional endpoints for comprehensive coverage
ENDPOINTS = [
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=en-IN&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=hi&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=ml&q={}",
]

# Browser fingerprinting headers
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
]

ACCEPT_HEADERS = [
    "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "application/json, text/javascript, */*; q=0.01",
]

ACCEPT_LANGS = [
    "en-IN,en;q=0.9,hi;q=0.8",
    "en-US,en;q=0.9",
]


# ==============================================================================
# 3. GLOBAL STATE & THREADING LOCKS (Do not edit)
# ==============================================================================

keyword_tree = defaultdict(list)
collected = set()
task_queue = queue.Queue()
depth_map = {}
keyword_source = {}
processed_count = 0
already_queried = set()
ORIGINAL_SEED_SET = set(SEED_KEYWORDS)

lock = threading.Lock()
request_times = []
rate_lock = threading.Lock()
global_cooldown_until = 0
cooldown_lock = threading.Lock()
request_counter = 0
counter_lock = threading.Lock()
thread_local = threading.local()


# ==============================================================================
# 4. HTTP SESSION & RATE LIMITING
# ==============================================================================

def get_session():
    """Provides a thread-local proxy session that rotates User-Agent occasionally."""
    global request_counter
    with counter_lock:
        request_counter += 1
        count = request_counter

    if not hasattr(thread_local, 'session') or count % 50 == 0:
        thread_local.session = requests.Session()
        thread_local.session.headers.update({
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": random.choice(ACCEPT_HEADERS),
            "Accept-Language": random.choice(ACCEPT_LANGS),
        })
    return thread_local.session


def wait_for_rate_limit():
    """Globally respects MAX_REQUESTS_PER_SEC across all threads."""
    with rate_lock:
        now = time.time()
        while request_times and request_times[0] < now - 1.0:
            request_times.pop(0)
        if len(request_times) >= MAX_REQUESTS_PER_SEC:
            sleep_time = 1.0 - (now - request_times[0]) + random.uniform(0.05, 0.15)
            if sleep_time > 0:
                time.sleep(sleep_time)
        request_times.append(time.time())


def check_global_cooldown():
    """Pauses thread if 429 Too Many Requests was recently encountered."""
    global global_cooldown_until
    with cooldown_lock:
        if time.time() < global_cooldown_until:
            wait = global_cooldown_until - time.time()
            print(f"   🧊 Global cooldown active — waiting {wait:.0f}s")
            time.sleep(wait)


def trigger_global_cooldown():
    """Starts a global cooldown pause when rate limits are breached."""
    global global_cooldown_until
    with cooldown_lock:
        cooldown_secs = random.uniform(120, 300)
        global_cooldown_until = time.time() + cooldown_secs
        print(f"\n   🛑 429 DETECTED — GLOBAL COOLDOWN: pausing ALL threads for {cooldown_secs:.0f}s")
        print(f"   🛑 Will resume at {time.strftime('%H:%M:%S', time.localtime(global_cooldown_until))}")


# ==============================================================================
# 5. DATA PROCESSING & RELEVANCE
# ==============================================================================

def generate_trimmed_seeds(seeds):
    """
    Progressively trims words from the end of seed phrases to generate sub-seeds.
    Ensures trimmed queries don't drop below 3 words to remain relevant.
    Example: "memory foam mattress heat" -> "memory foam mattress"
    """
    all_seeds = set()
    for seed in seeds:
        words = seed.split()
        all_seeds.add(seed)
        if len(words) > 3:
            for i in range(len(words) - 1, 2, -1):
                trimmed = " ".join(words[:i])
                all_seeds.add(trimmed)
    return list(all_seeds)


def is_allowed(keyword):
    """Validates scraped keyword for relevance and validity."""
    k = keyword.lower().strip()
    words = k.split()
    
    # Must have at least 3 words
    if len(words) < 3:
        return False
        
    # Exclude blocked terms
    if any(f in k for f in FILTER_KEYWORDS):
        return False
        
    # Exclude repeated adjacent blocks
    for i in range(len(words) - 1):
        if words[i] == words[i + 1] and len(words[i]) > 3:
            return False
            
    # MUST contain at least one CORE_TERMS value
    return any(term in k for term in CORE_TERMS)


def process_suggestions(query_kw, suggestions, depth, origin_seed):
    """Registers auto-complete suggestions into the database."""
    new_found = 0
    for s in suggestions:
        if not is_allowed(s):
            continue
        with lock:
            keyword_tree[query_kw].append(s)
            if s not in collected:
                collected.add(s)
                depth_map[s] = depth + 1
                keyword_source[s] = origin_seed
                if depth + 1 <= MAX_DEPTH:
                    task_queue.put(s)
                new_found += 1
    return new_found


# ==============================================================================
# 6. API REQUESTER
# ==============================================================================

def get_suggestions(query):
    """Hits Google's YouTube autocomplete APIs."""
    results = set()
    proxy = None
    if PROXIES:
        proxy_url = random.choice(PROXIES)
        proxy = {"http": proxy_url, "https": proxy_url}

    session = get_session()

    for endpoint in ENDPOINTS:
        check_global_cooldown()
        wait_for_rate_limit()

        # Add human-like jitter
        jitter = random.uniform(0.3, 0.8)
        if random.random() < 0.02:
            jitter += random.uniform(2, 5)
        time.sleep(jitter)

        for attempt in range(3):
            try:
                if random.random() < 0.2:
                    session.headers["User-Agent"] = random.choice(USER_AGENTS)

                resp = session.get(endpoint.format(query), proxies=proxy, timeout=8)

                if resp.status_code == 200:
                    content = resp.text
                    if content.startswith("window.google.ac.h("):
                        content = content[content.find("(") + 1: content.rfind(")")]

                    data = json.loads(content)

                    if len(data) > 1 and data[1]:
                        for item in data[1]:
                            if isinstance(item, list) and len(item) > 0:
                                results.add(item[0])
                            elif isinstance(item, str):
                                results.add(item)
                    break
                    
                elif resp.status_code in (403, 429):
                    if attempt == 0:
                        print(f"   ⚠️  Throttled on '{query[:30]}' (attempt {attempt + 1})")
                    if attempt >= 1:
                        trigger_global_cooldown()
                        check_global_cooldown()
                    else:
                        time.sleep(random.uniform(15, 45))
                        
                    if PROXIES:
                        proxy_url = random.choice(PROXIES)
                        proxy = {"http": proxy_url, "https": proxy_url}
                    session = get_session()
                else:
                    break
            except Exception as e:
                time.sleep(2 + attempt * 2)

    return list(results)


# ==============================================================================
# 7. MAIN WORKER THREAD
# ==============================================================================

def worker():
    global processed_count
    while True:
        try:
            kw = task_queue.get(timeout=8)
        except:
            return

        check_global_cooldown()
        depth = depth_map.get(kw, 0)

        if len(collected) >= MAX_KEYWORDS:
            return
        if depth > MAX_DEPTH:
            continue

        with lock:
            if kw in already_queried:
                continue
            already_queried.add(kw)

        suggestions = get_suggestions(kw)
        origin = keyword_source.get(kw, kw)

        with lock:
            if kw not in collected:
                collected.add(kw)

        new_found = process_suggestions(kw, suggestions, depth, origin)

        with lock:
            processed_count += 1
            remaining = task_queue.qsize()
            if new_found > 0:
                print(f"  ✅ [{processed_count}/~{processed_count + remaining}] "
                      f"\"{kw[:50]}\" → +{new_found} new (total: {len(collected)})")
            elif processed_count % 50 == 0:
                print(f"  📊 [{processed_count}/~{processed_count + remaining}] "
                      f"Total: {len(collected)} | Queue: {remaining}")

        # Expand ORIGINAL 50 seeds dynamically with contextual modifiers (e.g. "review")
        if depth == 0 and kw in ORIGINAL_SEED_SET and len(collected) < MAX_KEYWORDS:
            for modifier in APPEND_MODIFIERS:
                expanded = f"{kw} {modifier}"
                with lock:
                    if expanded in already_queried:
                        continue
                    already_queried.add(expanded)

                if len(collected) >= MAX_KEYWORDS:
                    break

                mod_suggestions = get_suggestions(expanded)
                mod_new = process_suggestions(kw, mod_suggestions, depth, origin)

                with lock:
                    processed_count += 1
                    if mod_new > 0:
                        print(f"  📎 [{processed_count}] "
                              f"\"{expanded[:55]}\" → +{mod_new} new (total: {len(collected)})")

            for modifier in PREPEND_MODIFIERS:
                expanded = f"{modifier} {kw}"
                with lock:
                    if expanded in already_queried:
                        continue
                    already_queried.add(expanded)

                if len(collected) >= MAX_KEYWORDS:
                    break

                mod_suggestions = get_suggestions(expanded)
                mod_new = process_suggestions(kw, mod_suggestions, depth, origin)

                with lock:
                    processed_count += 1
                    if mod_new > 0:
                        print(f"  📎 [{processed_count}] "
                              f"\"{expanded[:55]}\" → +{mod_new} new (total: {len(collected)})")


# ==============================================================================
# 8. EXECUTION
# ==============================================================================

def main():
    existing_count = 0

    # Resume capability: Read from Output CSV
    if os.path.exists(OUTPUT_CSV):
        try:
            existing_df = pd.read_csv(OUTPUT_CSV)
            col = "Keyword" if "Keyword" in existing_df.columns else "keyword"
            for _, row in existing_df.iterrows():
                kw = str(row[col]).strip()
                if kw and kw != "nan":
                    collected.add(kw)
                    depth_map[kw] = row.get("Depth", 0) if "Depth" in existing_df.columns else 0
                    if "Origin_Seed" in existing_df.columns and pd.notna(row.get("Origin_Seed")):
                        keyword_source[kw] = str(row["Origin_Seed"])
            existing_count = len(collected)
            print(f"📂 Loaded {existing_count} existing keywords from {OUTPUT_CSV}")
        except Exception as e:
            print(f"⚠️  Could not load existing keywords: {e}")

    # Generate expanded list via word trimming logic
    all_seeds = generate_trimmed_seeds(SEED_KEYWORDS)

    print(f"\n🔪 Word trimming: {len(SEED_KEYWORDS)} original seeds → {len(all_seeds)} expanded seeds")
    
    queued = 0
    new_seeds = 0
    for kw in all_seeds:
        depth_map[kw] = 0
        if kw not in keyword_source:
            keyword_source[kw] = kw
        if kw not in collected:
            new_seeds += 1
            collected.add(kw)
        task_queue.put(kw)
        queued += 1

    # Shuffle for staggered API behavior
    shuffled = []
    while not task_queue.empty():
        try:
            shuffled.append(task_queue.get_nowait())
        except:
            break
    random.shuffle(shuffled)
    for kw in shuffled:
        task_queue.put(kw)

    # Boot Screen
    print(f"\n{'=' * 60}")
    print(f"  YOUTUBE KEYWORD SCRAPER v4 (SOP Ready)")
    print(f"{'=' * 60}")
    print(f"🔀 Queue shuffled to avoid burst patterns")
    print(f"🌱 Seeds: {queued} total ({new_seeds} new)")
    print(f"📎 Modifiers: {len(PREPEND_MODIFIERS)} prepend + {len(APPEND_MODIFIERS)} append")
    print(f"📊 Depth: {MAX_DEPTH} (recursive child discovery)")
    print(f"🎯 Target: {MAX_KEYWORDS} keywords | Existing: {existing_count}")
    print(f"⚙️  Threads: {THREADS} | Rate: {MAX_REQUESTS_PER_SEC} req/s")
    print(f"{'=' * 60}\n")

    # Start Worker Threads
    try:
        with ThreadPoolExecutor(max_workers=THREADS) as executor:
            futures = [executor.submit(worker) for _ in range(THREADS)]
            for f in futures:
                f.result()
        print("\n✅ Scraping complete.")
    except KeyboardInterrupt:
        print("\n\n⚠️ Interrupted by User! Saving collected data...")
    finally:
        # Final Document Generation
        new_keywords = len(collected) - existing_count
        print(f"\nTotal unique keywords: {len(collected)} (+{new_keywords} new)")

        if collected:
            df = pd.DataFrame({
                "Keyword": list(collected),
                "Depth": [depth_map.get(k, None) for k in collected],
                "Origin_Seed": [keyword_source.get(k, None) for k in collected]
            })
            df.to_csv(OUTPUT_CSV, index=False)
            df.to_excel(OUTPUT_XLSX, index=False)

            tree_rows = []
            for parent, children in keyword_tree.items():
                for child in children:
                    tree_rows.append([parent, child])

            tree_df = pd.DataFrame(tree_rows, columns=["Parent", "Child"])
            tree_df.to_csv(OUTPUT_TREE, index=False)

            source_df = pd.DataFrame(
                [(k, keyword_source.get(k, None)) for k in collected],
                columns=["Keyword", "Origin_Seed"]
            )
            source_df.to_csv(OUTPUT_SEEDS, index=False)

            print(f"\n📁 Files generated:")
            print(f"   - {OUTPUT_CSV}  ({len(df)} keywords)")
            print(f"   - {OUTPUT_XLSX}")
            print(f"   - {OUTPUT_TREE}  ({len(tree_rows)} parent→child links)")
            print(f"   - {OUTPUT_SEEDS}")
        else:
            print("No keywords collected to save.")


if __name__ == "__main__":
    main()
