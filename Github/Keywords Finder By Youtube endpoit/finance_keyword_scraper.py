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
# SEED KEYWORDS — CA/Financial/Accounting seeds
# ============================================================

SEED_KEYWORDS = [
    # --- ca salary ---
    "ca salary in dubai",
    "ca salary in india",
    "ca salary in india per month",
    "ca salary in usa",
    "ca salary per month",
    "ca salary in pakistan",
    "ca salary after 10 years",
    "ca salary in tamil",
    "ca salary after 5 years",
    "ca salary in uk",
    "ca salary malayalam",
    "ca salary 2025",
    "ca salary in dubai per month",
    "ca salary reality",

    # --- cpa jobs ---
    "cpa jobs in india",
    "cpa jobs in dubai",
    "cpa jobs in usa",
    "cpa jobs in india tamil",
    "cpa jobs in india salary",
    "cpa jobs in australia",
    "cpa jobs in india telugu",
    "cpa jobs in india malayalam",
    "cpa jobs in abroad",
    "cpa jobs in india kannada",
    "cpa jobs in tamil",
    "cpa jobs in us",
    "cpa jobs telugu",

    # --- mba vs cma ---
    "mba vs cma india",
    "mba vs cma us",
    "mba vs cma",
    "mba or cma which is better",
    "mba or cma",
    "mba finance vs cma",

    # --- cma vs ---
    "cma vs cfa salary comparison in hindi",
    "cma vs sbi po",
    "cma vs upsc",
    "cma vs ca",
    "cma vs acca",
    "cma vs cfa",
    "cma vs cs",
    "cma vs cpa",
    "cma vs us cma",
    "cma vs cfa which is better",
    "cma vs government job",
    "cma vs mba",
    "cma vs ca which is easy",

    # --- ca vs cma ---
    "ca vs cma which is better",
    "ca vs cma vs cs",
    "ca vs cma which is easy",
    "ca vs cma syllabus",
    "ca vs cma tamil",
    "ca vs cma salary",
    "ca vs cma india",
    "ca vs cma vs cs vs cfa",
    "ca vs cma vs cfa",
    "ca vs cma malayalam",
    "ca vs cma vs acca",
    "ca vs cma which is tough",
    "ca vs cma usa",
    "ca vs cma course",

    # --- bcom ---
    "bcom jobs",
    "bcom job opportunities",
    "bcom jobs telugu",
    "bcom ke baad kya kare",
    "bcom course kya hai",
    "bcom computers jobs telugu",
    "bcom jobs tamil",
    "bcom jobs salary",
    "bcom llb course details",
    "bcom me kon kon se subject hote hain",
    "bcom honours",
    "bcom 5th sem income tax chapter 1",

    # --- cpa ---
    "cpa careers",
    "cpa kya hai",
    "cpa scholarship",
    "cpa kya hota hai",
    "cpa australia for indian",
    "cpa job opportunities in india",

    # --- cfa exam ---
    "cfa exam centre in india",
    "cfa exam centre",
    "cfa exam registration",
    "cfa exam dates 2025",
    "cfa exam scholarship",
    "cfa exam results",
    "cfa exam vlog",
    "cfa exam details in tamil",
    "cfa exam hall ticket",
    "cfa exam result reaction",
    "cfa exam center",
    "cfa exam details",
    "cfa exam level 1 pattern",
    "cfa exam difficulty",

    # --- cfa salary ---
    "cfa salary in singapore",
    "cfa salary in london",
    "cfa salary uk",
    "cfa salary in india",
    "cfa salary in dubai",
    "cfa salary in usa",
    "cfa salary in india per month",
    "cfa salary in australia",
    "cfa salary in abroad",
    "cfa salary in canada",
    "cfa salary after level 3",
    "cfa salary after level 1",
    "cfa salary in us",
    "cfa salary tamil",

    # --- acca ---
    "acca salary in dubai",
    "acca course 2025 full details",
    "acca scope in india",
    "acca jobs in india",
    "acca jobs in dubai",
    "acca jobs in uk",
    "acca kya hota hai",
    "acca classes",
    "acca fm revision",
    "acca by pw",
    "acca fees structure in india",
    "acca fm",
    "acca sbr",

    # --- frm ---
    "frm course",
    "frm course 2025 details",
    "frm jobs in india",
    "frm jobs",
    "frm course 2024 details",
    "frm level 1 lectures",
    "frm exam",
    "frm level 1",
    "frm part 1",
    "frm part 1 video lectures",
    "frm syllabus",
    "frm 2026",
    "frm quantitative analysis",

    # --- ca course ---
    "ca course full details 2025 tamil",
    "ca course 2025 full details",
    "ca course salary per month",
    "ca course salary",
    "ca course registration process",
    "ca course full details 2026",
    "ca course details in tamil",
    "ca course details",
    "ca course full details 2025 in telugu",
    "ca course kya hai",

    # --- ca exam ---
    "ca exam information",
    "ca exam form may 26",
    "ca exam details",
    "ca exam pattern",
    "ca exam form jan 2026",
    "ca exam result reaction",
    "ca exam result",
    "ca exam centre",
    "ca exam details in tamil",

    # --- ca foundation ---
    "ca foundation may 2026",
    "ca foundation may 2026 exam form",
    "ca foundation result jan 2026",
    "ca foundation jan 2026",
    "ca foundation registration process 2026",
    "ca foundation registration process 2025",
    "ca foundation result",
    "ca foundation mathematics of finance",

    # --- ca inter ---
    "ca inter law revision",
    "ca inter law",
    "ca inter result jan 2026",
    "ca inter gst revision",
    "ca inter jan 26",
    "ca inter sm revision",
    "ca inter fm marathon",
    "ca inter fm",
    "ca inter advanced accounts playlist",
    "ca inter gst marathon",

    # --- ca final ---
    "ca final audit",
    "ca final fr revision",
    "ca final afm",
    "ca final afm revision",
    "ca final idt revision",
    "ca final dt revision may 2026",
    "ca final may 26",
    "ca final result jan 26",
    "ca final exam form may 26",
    "ca final registration process new course",

    # --- cma course ---
    "cma course details",
    "cma course details 2025",
    "cma course details in tamil",
    "cma course details in malayalam",
    "cma course 2025 full details",
    "cma course details in telugu",
    "cma course full details",
    "cma course details in kannada",
    "cma course fees",
    "cma course kya hota hai",
    "cma course duration",
    "cma course kya hai",
    "cma course details 2026",

    # --- cma exam ---
    "cma exam centre",
    "cma exam dress code",
    "cma exam preparation 2026",
    "cma exam preparation 2025",
    "cma exam pattern",
    "cma exam details",
    "cma exam december 2025",
    "cma exam preparation",
    "cma exam registration 2025",

    # --- cma salary ---
    "cma salary malayalam",
    "cma salary tamil",
    "cma salary 2025",
    "cma salary telugu",
    "cma salary package",
    "cma salary in saudi arabia",
    "cma salary fresher",
    "cma salary in uk",
    "cma salary in india",

    # --- cpa salary ---
    "cpa salary malayalam",
    "cpa salary in india",
    "cpa salary in usa",
    "cpa salary in dubai",
    "cpa salary in canada",
    "cpa salary in australia",
    "cpa salary per month",
    "cpa salary in big 4",
    "cpa salary in new york",
    "cpa salary in california",

    # --- cfa course ---
    "cfa course scholarship",
    "cfa course 2025 full details",
    "cfa course 2025 full details in hindi",
    "cfa course details",
    "cfa course full details",
    "cfa course 2025 full details tamil",
    "cfa course 2026 full details",
    "cfa course malayalam",
    "cfa course kya hota hai",
    "cfa course fees structure",
    "cfa course 2025 full details in telugu",
    "cfa course details in tamil",

    # --- cfa level 1 ---
    "cfa level 1 crash course",
    "cfa level 1 ethics",
    "cfa level 1 results",
    "cfa level 1 2026",
    "cfa level 1 job opportunities",
    "cfa level 1 registration process 2026",
    "cfa level 1 scholarship 2026",
    "cfa level 1 full course playlist",
    "cfa level 1 fixed income",
    "cfa level 1 quantitative methods",

    # --- cfa vs ca ---
    "cfa vs ca which is better",
    "cfa vs ca difficulty",
    "cfa vs ca vs acca",
    "cfa vs ca salary",
    "cfa vs ca which is tough",
    "cfa vs ca vs mba",
    "cfa or ca which is better",

    # --- mba salary ---
    "mba salary in india",
    "mba salary in dubai",
    "mba salary per month",
    "mba salary after 10 years",
    "mba salary in usa",
    "mba salary after 5 years in india",
    "mba salary malayalam",
    "mba salary package",
    "mba salary from iim",
    "mba salary in india per month",

    # --- mba vs ca ---
    "mba vs ca which is better",
    "mba vs ca salary",
    "mba vs ca which is best",
    "mba or ca which is better",
    "mba versus ca",
    "mba vs cfa vs ca",

    # --- mba finance ---
    "mba finance jobs",
    "mba finance job opportunities for freshers",
    "mba finance kya hota hai",
    "mba finance interview questions and answers",
    "mba finance government jobs",
    "mba finance salary india",
    "mba finance jobs in telugu",
    "mba finance internship",
    "mba finance fresher jobs",
    "mba finance me kya kam hota hai",
    "mba finance jobs in dubai",

    # --- enrolled agent ---
    "enrolled agent salary in india",
    "enrolled agent malayalam",
    "enrolled agent career",
    "enrolled agent exam",
    "enrolled agent jobs in india",
    "enrolled agent syllabus",
    "enrolled agent tamil",
    "enrolled agent in india",
    "enrolled agent salary",
    "enrolled agents full details",
    "enrolled agent kya hota hai",
    "enrolled agent fees",
    "enrolled agent details",

    # --- ea exam ---
    "ea exam part 1",
    "ea exam syllabus",
    "ea exam preparation",
    "ea exam pattern",
    "ea exam kya hota hai",
    "ea exam in tamil",
    "ea exam 2026",
    "ea exam part 2",
    "ea exam part 3",
    "ea exam registration",

    # --- ea salary ---
    "ea salary in india",
    "enrolled agent salary in india",
    "enrolled agent salary in dubai",
    "enrolled agent salary in usa",
    "ea fresher salary",

    # --- best course after 12th commerce ---
    "best course after 12th commerce",
    "best course after 12th commerce students",
    "best course after 12th commerce with high salary",
    "best course after 12th commerce without maths",
    "best course after 12th commerce in abroad",
    "best course after 12th commerce for average students",
    "best course after 12th commerce for girls",
    "best course after 12th commerce with maths",
    "best course after 12th commerce malayalam",
    "best course after 12th commerce for business",
    "best course after 12th commerce in australia",
    "best course after 12th commerce in 2025",

    # --- commerce career ---
    "commerce career options",
    "commerce career options government jobs",
    "commerce career options with high salary",
    "commerce career options class 11",
    "commerce career options malayalam",
    "commerce career options tamil",
    "commerce career options for girls",
    "commerce career options in abroad",
    "commerce career options with salary",
    "commerce career options after graduation",
    "commerce career options in kannada",

    # --- acca vs ca ---
    "acca vs ca which is better",
    "acca vs ca vs cfa",
    "acca vs ca tamil",
    "acca vs ca malayalam",
    "acca vs ca course 2025 full details",
    "acca vs ca salary",
    "acca vs ca in india",
    "acca vs ca syllabus",
    "acca vs ca vs cma",
    "acca vs ca which is best",
    "acca vs ca vs cpa",
    "acca vs ca difficulty",

    # --- acca vs cfa ---
    "acca vs cfa which is better",
    "acca vs cfa vs ca",
    "acca vs cfa vs cpa",
    "acca vs cfa vs cma",
    "acca vs cfa salary",
    "acca vs cfa vs frm",

    # --- acca vs cma ---
    "acca vs cma us",
    "acca vs cma india",
    "acca vs cma vs cfa",
    "acca vs cma vs cpa",
    "acca vs cma which is better",
    "acca vs cma usa",
    "acca vs cma malayalam",
    "acca vs cma vs ca",
    "acca vs us cma which is better",
    "acca vs indian cma",
    "acca vs cpa vs us cma",

    # --- cma vs ca salary ---
    "cma vs ca salary",
    "ca vs cma vs cs salary",
]

# ============================================================
# CONTEXTUAL MODIFIERS — appended to depth-0 seeds only
# ============================================================

APPEND_MODIFIERS = []  # Disabled — modifiers generated noise

PREPEND_MODIFIERS = []  # Disabled — modifiers generated noise

# ============================================================
# CONFIGURATION
# ============================================================

MAX_KEYWORDS = 50000
MAX_DEPTH = 5
THREADS = 6
MAX_REQUESTS_PER_SEC = 8

OUTPUT_CSV = "finance_keywords.csv"
OUTPUT_XLSX = "finance_keywords.xlsx"
OUTPUT_TREE = "finance_keyword_tree.csv"
OUTPUT_SEEDS = "finance_keywords_by_seed.csv"

PROXIES = []

FILTER_KEYWORDS = [
    "free", "porn", "sex", "xxx", "hentai",
    "download", "mp3", "torrent",
    "movie", "song", "trailer"
]

ENDPOINTS = [
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=en-IN&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=hi&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=ml&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=ta&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=te&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=kn&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=bn&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=mr&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=gu&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=pa&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=or&q={}",
]

# ============================================================
# RELEVANCE FILTER — STRICT CORE TERMS
# A keyword MUST contain at least one of these specific terms.
# Generic terms like 'best', 'review', 'top' alone are NOT enough.
# ============================================================

CORE_TERMS = [
    "cma", "icmai", "cpa", "aicpa", "ca", "icai", "chartered accountant",
    "cfa", "chartered financial analyst", "acca", "frm", "ea", "enrolled agent",
    "bcom", "b.com", "bba", "mba", "finance", "accounting", "commerce",
    "audit", "tax", "banking", "investment banking", "corporate finance",
    "financial modeling"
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

# Words that make a keyword look like an incomplete autocomplete fragment
INCOMPLETE_ENDINGS = {
    "in", "vs", "of", "for", "and", "or", "the", "a", "an",
    "is", "are", "to", "with", "about", "by", "at", "on",
    "how", "what", "why", "which", "when", "where", "after",
    "between", "difference", "compare"
}


def is_allowed(keyword):
    k = keyword.lower().strip()

    # Must have at least 3 words
    words = k.split()
    if len(words) < 3:
        return False

    # Reject incomplete-looking fragments (e.g. "ACCA salary in", "CMA India vs")
    if words[-1] in INCOMPLETE_ENDINGS:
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

    # MUST contain at least one specific core term
    words_set = set(words)
    for term in CORE_TERMS:
        if len(term) <= 3:
            if term in words_set:  # Match exact acronyms to avoid matching "career" with "ca"
                return True
        else:
            if term in k:
                return True
    return False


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
        # NOTE: Seeds (kw) are NOT added to collected here.
        # Only suggestions returned by the API and validated by is_allowed() are saved.
        suggestions = get_suggestions(kw)
        origin = keyword_source.get(kw, kw)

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

        # Modifier expansion is disabled — seeds + recursive discovery only.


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
        # Seeds are QUERIES only — do NOT add to collected.
        # collected only holds validated suggestions from the API.
        new_seeds += 1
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
    print(f"  FINANCE KEYWORD SCRAPER v5")
    print(f"  (WORD TRIMMING + CA/CPA/CFA SEEDS)")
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
