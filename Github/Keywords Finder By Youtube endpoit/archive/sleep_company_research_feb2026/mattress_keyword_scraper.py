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
from datetime import datetime

# ============================================================
# SEED KEYWORDS — 50 mattress-related user-provided seeds
# ============================================================

SEED_KEYWORDS = [
    "memory foam mattress heat issues",
    "top 5 mattress brands in india",
    "the sleep company mattress vs wakefit",
    "when to replace mattress",
    "fix a sagging mattress",
    "100 days free trial mattress",
    "best cooling mattress topper",
    "best and affordable mattress in india",
    "what mattress should i buy",
    "best cooling mattress in india",
    "mattress for back pain",
    "mattress hard or soft better",
    "what is memory foam mattress",
    "sleepwell mattress vs sleep company",
    "what is the best mattress for side sleepers",
    "smart grid technology mattress",
    "mattress with temperature control",
    "mattress for back pain relief",
    "which mattress is good for back pain",
    "mattress for hot sleepers",
    "best mattress for hot side sleepers",
    "back pain relief bed mattress malayalam",
    "which mattress should i buy",
    "best mattress in malayalam",
    "mattress under 15000",
    "top best mattress in india",
    "smartgrid mattress",
    "what is orthopedic mattress",
    "smart grid mattress review",
    "memory foam mattress hurts my back",
    "best sleep company mattress",
    "which type mattress is best for sleeping in india",
    "sleep company smartgrid",
    "best budget mattress for heavy person",
    "memory foam vs smart grid mattress",
    "benefits of a firm mattress",
    "the sleep company mattress review",
    "cooling mattress",
    "sleep company smartgrid mattress review",
    "best sleeping mattress in india",
    "mattress buying guide india",
    "how to select mattress for bed",
    "best budget mattress for side sleepers",
    "mattress buying guide",
    "which mattress is best",
    "the sleep company mattress",
    "mattress malayalam",
    "foam mattress vs spring mattress",
    "best cooling mattress",
    "best mattress 2025 in india",
]

# ============================================================
# CONTEXTUAL MODIFIERS — appended to depth-0 seeds only
# ============================================================

APPEND_MODIFIERS = [
    "review", "india", "2025", "2026",
    "under 10000", "under 15000", "under 20000", "under 30000",
    "for back pain", "for side sleepers", "for heavy person",
    "vs wakefit", "vs sleepwell", "vs duroflex", "vs sleepyhead",
    "malayalam", "hindi", "tamil", "telugu",
    "online", "amazon", "flipkart",
    "unboxing", "comparison", "buying guide",
    "for couples", "for students", "summer",
]

PREPEND_MODIFIERS = [
    "best", "top", "cheapest",
    "how to", "what is", "which", "why",
]

# ============================================================
# CONFIGURATION
# ============================================================

MAX_KEYWORDS = 50000
MAX_DEPTH = 3
THREADS = 6
MAX_REQUESTS_PER_SEC = 8

OUTPUT_CSV = "mattress_keywords.csv"
OUTPUT_XLSX = "mattress_keywords.xlsx"
OUTPUT_TREE = "mattress_keyword_tree.csv"
OUTPUT_SEEDS = "mattress_keywords_by_seed.csv"

PROXIES = []

FILTER_KEYWORDS = [
    "free", "porn", "sex", "xxx", "hentai",
    "download", "mp3", "torrent"
]

ENDPOINTS = [
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=en-IN&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=hi&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=ml&q={}",
]

# ============================================================
# RELEVANCE FILTER — STRICT CORE TERMS
# A keyword MUST contain at least one of these specific terms.
# Generic terms like 'best', 'review', 'top' alone are NOT enough.
# ============================================================

CORE_TERMS = [
    # Mattress types / materials
    "mattress", "gadda", "gadde", "memory foam", "foam mattress",
    "spring mattress", "coir mattress", "latex mattress", "hybrid mattress",
    "pocket spring", "bonnell spring", "ortho mattress", "orthopedic mattress",
    "sleeping mattress", "mattress topper", "mattress cover",
    "mattress protector", "mattress price", "mattress under",
    "mattress review", "mattress unbox", "mattress buying",
    "mattress for back", "mattress for sleep", "mattress firm",
    "cooling mattress", "roll up mattress", "floor mattress",
    "mattress vs", "vs mattress",

    # Brands
    "sleep company", "sleepcompany", "smartgrid", "smart grid",
    "snowtec", "elev8", "sensai",
    "wakefit", "sleepyhead", "sleepycat", "duroflex",
    "flo mattress", "flo ergo", "emma mattress", "springtek",
    "centuary", "kurlon", "peps mattress", "sleepwell", "sleepsia",
    "king koil", "sunday mattress", "refresh mattress",

    # Sleep products
    "cervical pillow", "neck pillow", "back pain pillow",
    "orthopedic pillow", "memory foam pillow",
    "bed mattress", "bed for back pain",

    # Health + mattress
    "back pain mattress", "neck pain mattress", "back pain bed",
    "mattress back pain", "mattress neck", "mattress spine",
    "sleeping on mattress", "hot sleeper mattress", "side sleeper mattress",
]


# ============================================================
# WORD TRIMMING — Generate sub-seeds by removing last word
# ============================================================

def generate_trimmed_seeds(seeds):
    """
    For each seed with > 3 words, progressively remove the last word
    down to 3 words minimum. This ensures trimmed queries are still
    meaningful search phrases (e.g. avoids "benefits of", "the sleep").

    Example: "memory foam mattress heat issues" generates:
      - "memory foam mattress heat issues" (original)
      - "memory foam mattress heat"
      - "memory foam mattress"       ← stops here (3 words min)
    """
    all_seeds = set()
    for seed in seeds:
        words = seed.split()
        all_seeds.add(seed)
        # Trim from the end, stop at 3 words minimum
        if len(words) > 3:
            for i in range(len(words) - 1, 2, -1):  # stop at 3 words
                trimmed = " ".join(words[:i])
                all_seeds.add(trimmed)
    return list(all_seeds)


# ============================================================
# STORAGE
# ============================================================

keyword_tree = defaultdict(list)
collected = set()
task_queue = queue.Queue()
depth_map = {}
keyword_source = {}
processed_count = 0
already_queried = set()

# Track which are the original 50 seeds (only these get modifier expansion)
ORIGINAL_SEED_SET = set(SEED_KEYWORDS)

lock = threading.Lock()
request_times = []
rate_lock = threading.Lock()
global_cooldown_until = 0
cooldown_lock = threading.Lock()
request_counter = 0
counter_lock = threading.Lock()


# ============================================================
# HTTP SESSION & RATE LIMITING
# ============================================================

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:123.0) Gecko/20100101 Firefox/123.0",
]

ACCEPT_HEADERS = [
    "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "*/*",
    "application/json, text/javascript, */*; q=0.01",
]

ACCEPT_LANGS = [
    "en-IN,en;q=0.9,hi;q=0.8",
    "en-US,en;q=0.9",
    "en-GB,en;q=0.9,en-US;q=0.8",
    "hi-IN,hi;q=0.9,en-IN;q=0.8,en;q=0.7",
    "ml-IN,ml;q=0.9,en;q=0.8",
]

thread_local = threading.local()


def get_session():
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
    global global_cooldown_until
    with cooldown_lock:
        if time.time() < global_cooldown_until:
            wait = global_cooldown_until - time.time()
            print(f"   🧊 Global cooldown active — waiting {wait:.0f}s")
            time.sleep(wait)


def trigger_global_cooldown():
    global global_cooldown_until
    with cooldown_lock:
        cooldown_secs = random.uniform(120, 300)
        global_cooldown_until = time.time() + cooldown_secs
        print(f"\n   🛑 429 DETECTED — GLOBAL COOLDOWN: pausing ALL threads for {cooldown_secs:.0f}s")
        print(f"   🛑 Will resume at {time.strftime('%H:%M:%S', time.localtime(global_cooldown_until))}")


# ============================================================
# FETCH SUGGESTIONS
# ============================================================

def get_suggestions(query):
    results = set()
    proxy = None
    if PROXIES:
        proxy_url = random.choice(PROXIES)
        proxy = {"http": proxy_url, "https": proxy_url}

    session = get_session()

    for endpoint in ENDPOINTS:
        check_global_cooldown()
        wait_for_rate_limit()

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
                        wait_time = random.uniform(15, 45)
                        time.sleep(wait_time)
                    if PROXIES:
                        proxy_url = random.choice(PROXIES)
                        proxy = {"http": proxy_url, "https": proxy_url}
                    session = get_session()
                else:
                    break
            except Exception as e:
                time.sleep(2 + attempt * 2)

    return list(results)


# ============================================================
# RELEVANCE & FILTER
# ============================================================

def is_allowed(keyword):
    k = keyword.lower().strip()

    # Must have at least 3 words
    words = k.split()
    if len(words) < 3:
        return False

    # No blocked terms
    if any(f in k for f in FILTER_KEYWORDS):
        return False

    # No repeated adjacent words (e.g. "comforter comforter", "guide guide")
    for i in range(len(words) - 1):
        if words[i] == words[i + 1] and len(words[i]) > 3:
            return False

    # No repeated 2-word bigrams (e.g. "buying guide buying guide")
    bigrams = [f"{words[i]} {words[i+1]}" for i in range(len(words) - 1)]
    if len(bigrams) != len(set(bigrams)):
        return False

    # MUST contain at least one specific mattress/sleep/brand term
    return any(term in k for term in CORE_TERMS)


# ============================================================
# PROCESS SUGGESTIONS
# ============================================================

def process_suggestions(query_kw, suggestions, depth, origin_seed):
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


# ============================================================
# WORKER THREAD
# ============================================================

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

        # Skip if already queried
        with lock:
            if kw in already_queried:
                continue
            already_queried.add(kw)

        # --- MAIN QUERY ---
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

        # --- CONTEXTUAL MODIFIER EXPANSION ---
        # Only apply to ORIGINAL 50 seeds (not trimmed sub-seeds)
        # Trimmed seeds already contribute via their base autocomplete query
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


# ============================================================
# MAIN
# ============================================================

def main():
    existing_count = 0

    # Resume support — load existing keywords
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

    # === GENERATE EXPANDED SEEDS ===
    # 1. Original 50 seeds
    # 2. Word-trimmed versions (remove last word progressively, down to 2 words)
    #    e.g. "memory foam mattress heat issues" →
    #         "memory foam mattress heat", "memory foam mattress", "memory foam"
    all_seeds = generate_trimmed_seeds(SEED_KEYWORDS)

    print(f"\n🔪 Word trimming: {len(SEED_KEYWORDS)} original seeds → {len(all_seeds)} expanded seeds")
    print(f"   Examples of trimmed seeds:")
    # Show a few examples
    example = "memory foam mattress heat issues"
    words = example.split()
    for i in range(len(words), 1, -1):
        print(f"     • \"{' '.join(words[:i])}\"")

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

    # Shuffle queue
    shuffled = []
    while not task_queue.empty():
        try:
            shuffled.append(task_queue.get_nowait())
        except:
            break
    random.shuffle(shuffled)
    for kw in shuffled:
        task_queue.put(kw)

    mod_count = len(APPEND_MODIFIERS) + len(PREPEND_MODIFIERS)

    print(f"\n{'=' * 60}")
    print(f"  MATTRESS KEYWORD SCRAPER v4")
    print(f"  (WORD TRIMMING + CONTEXTUAL MODIFIERS)")
    print(f"{'=' * 60}")
    print(f"🔀 Queue shuffled to avoid burst patterns")
    print(f"🌱 Seeds: {queued} total ({new_seeds} new)")
    print(f"   • {len(SEED_KEYWORDS)} original seeds")
    print(f"   • {len(all_seeds) - len(SEED_KEYWORDS)} trimmed sub-seeds")
    print(f"📎 Modifiers: {len(PREPEND_MODIFIERS)} prepend + {len(APPEND_MODIFIERS)} append")
    print(f"📊 Depth: {MAX_DEPTH} (recursive child discovery)")
    print(f"🎯 Target: {MAX_KEYWORDS} keywords | Existing: {existing_count}")
    print(f"⚙️  Threads: {THREADS} | Rate: {MAX_REQUESTS_PER_SEC} req/s")
    print(f"📁 Output: {OUTPUT_CSV} / {OUTPUT_XLSX}")
    print(f"🌐 Endpoints: {len(ENDPOINTS)} (EN + HI + ML)")
    print(f"{'=' * 60}\n")

    try:
        with ThreadPoolExecutor(max_workers=THREADS) as executor:
            futures = [executor.submit(worker) for _ in range(THREADS)]
            for f in futures:
                f.result()

        print("\n✅ Scraping complete.")

    except KeyboardInterrupt:
        print("\n\n⚠️ Interrupted by User! Saving collected data...")

    finally:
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
