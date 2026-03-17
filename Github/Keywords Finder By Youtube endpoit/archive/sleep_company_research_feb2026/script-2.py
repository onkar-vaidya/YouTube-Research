import requests
import time
import threading
import queue
import json
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
import os
import gspread
from datetime import datetime
from google.oauth2.service_account import Credentials

SEED_KEYWORDS = [
    # --- Brand & Product Seeds (30) ---
    "the sleep company", "sleep company mattress", "sleep company review",
    "smartgrid mattress", "smart ortho mattress", "smart luxe mattress",
    "smart ortho pro mattress", "smartgrid technology", "snowtec cooling mattress",
    "sleep company pillow", "sleep company recliner bed", "sleep company office chair",
    "sleep company unboxing", "sleep company mattress review",
    "sleep company smart luxe pro", "sleep company smart ortho pro",
    "sleep company grand elite", "sleep company AI mattress",
    "sleep company cervical pillow", "sleep company ergo pillow",
    "sleep company recliner sofa", "sleep company adjustable desk",
    "sleep company comforter", "sleep company bed sheet",
    "sleep company mattress protector", "sleep company bamboo sheet",
    "sleep company elev8 bed", "sleep company sensai",
    "sleep company massager", "sleep company pregnancy pillow",

    # --- Generic Mattress Seeds (40) ---
    "best mattress India", "best mattress 2025", "best mattress 2026",
    "best mattress for sleeping", "mattress review", "ortho mattress",
    "orthopedic mattress", "memory foam mattress", "mattress for back pain",
    "mattress buying guide", "mattress comparison India",
    "cooling mattress India", "latex mattress India",
    "mattress online India", "best mattress under 10000",
    "best mattress under 15000", "best mattress under 20000",
    "best mattress under 30000", "best mattress under 50000",
    "mattress unboxing", "mattress for couple",
    "firm mattress vs soft mattress", "spring mattress vs foam mattress",
    "queen size mattress India", "king size mattress India",
    "best mattress for back pain India", "hybrid mattress India",
    "mattress topper India", "mattress protector review",
    "double bed mattress", "single bed mattress",
    "best mattress Amazon India", "best mattress Flipkart",
    "mattress buying tips", "mattress size guide India",
    "mattress firmness guide", "mattress types explained",
    "spring mattress India", "coir mattress vs foam",
    "bed mattress price", "best bed mattress",

    # --- Competitor Brand Seeds (30) ---
    "sleep company vs wakefit", "sleep company vs sleepyhead",
    "sleep company vs duroflex", "sleep company vs sunday",
    "sleep company vs flo mattress", "sleep company vs sleepycat",
    "sleep company vs emma", "sleep company vs springtek",
    "sleep company vs centuary", "sleep company vs kurlon",
    "sleep company vs peps", "sleep company vs sleepwell",
    "wakefit mattress review", "wakefit vs sleepyhead",
    "sleepyhead mattress review", "duroflex mattress review",
    "sunday mattress review", "flo mattress review",
    "sleepycat mattress review", "emma mattress India",
    "springtek mattress review", "centuary mattress review",
    "kurlon mattress review", "peps mattress review",
    "sleepwell mattress review", "wakefit mattress",
    "sleepyhead mattress", "duroflex mattress",
    "best mattress brand India", "top mattress brands India",
    "smartgrid vs memory foam", "smartgrid vs latex",

    # --- Competitor Specific Models (50+) ---
    # Wakefit
    "wakefit ortho plus", "wakefit dual comfort", "wakefit latex mattress",
    "wakefit 7 zone latex", "wakefit xpertgrid", "wakefit elev8",
    # Sleepyhead
    "sleepyhead original", "sleepyhead sense", "sleepyhead latch",
    "sleepyhead flip", "sleepyhead bodyiq", "sleepyhead rx",
    # Duroflex
    "duroflex back magic", "duroflex balance", "duroflex propel",
    "duroflex strength", "duroflex tatva", "duroflex livein",
    "duroflex avalon", "duroflex kaya",
    # Sleepwell
    "sleepwell ortho pro", "sleepwell spinetec", "sleepwell dual pro",
    "sleepwell star gold", "sleepwell activa", "sleepwell supportec",
    "sleepwell fitrest", "sleepwell nex", "sleepwell ultra",
    # Others
    "flo ergo mattress", "flo ortho mattress", "flo anti gravity",
    "sunday ortho latex", "sunday latex plus", "sunday memory plus",
    "sleepycat original", "sleepycat ultima", "sleepycat hybrid",
    "emma original mattress", "emma hybrid mattress",
    "peps spring koil", "peps restonic", "peps spine guard",
    "kurlon dream sleep", "kurlon spine kare", "kurlon mermaid",
    "centuary sleepables", "centuary orthopaedic",
    # Generic specific
    "orthopedic memory foam mattress", "natural latex mattress india",
    "pocket spring mattress india", "bonnell spring mattress india",
    "bonded foam mattress review", "hr foam mattress review", 
    "smartgrid vs memory foam", "grid mattress vs foam",
    
    # --- VS Comparisons (30+) ---
    "wakefit vs sleepwell", "wakefit vs kurlon", "wakefit vs peps",
    "sleepyhead vs wakefit", "sleepyhead vs duroflex",
    "duroflex vs sleepwell", "duroflex vs kurlon",
    "flo mattress vs wakefit", "flo vs sleepyhead",
    "emma vs wakefit", "emma vs sleepyhead",
    "sunday vs wakefit", "sunday vs sleepyhead",
    "sleep company vs wakefit ortho plus", 
    "sleep company vs sleepyhead sense",
    "smartgrid vs latex mattress", "smartgrid vs spring mattress",
    
    # --- Pain & Solution (20+) ---
    "mattress for lower back pain india", "mattress for neck pain india",
    "mattress for slip disc patient", "mattress for spondylitis",
    "mattress for heavy person india", "mattress for side sleepers india",
    "mattress for stomach sleepers", "mattress for seniors india",
    "orthopedic mattress for back pain", "best mattress for backbone pain",
    "kamar dard ke liye best gadda", "back pain relief mattress",
    "best mattress for pregnancy india", "mattress for old age parents",
    "mattress for couples india", "mattress for kids india",
    
    # --- Specific Product Types (30+) ---
    "foldable mattress review", "floor mattress review",
    "cotton mattress price", "sofa cum bed review",
    "roll away bed india", "guest bed ideas",
    "orthopedic pillow for neck pain", "cervical pillow review",
    "cooling gel mattress topper", "bamboo mattress protector",
    "waterproof mattress protector review", "zipper mattress cover",
    "custom size mattress india", "round bed mattress",
    "hotel mattress suppliers india", "luxury mattress brands india",
    "air mattress review india", "tatami mat india",
    
    # --- Location / Price (20+) ---
    "mattress price in delhi", "mattress price in mumbai",
    "mattress price in bangalore", "mattress price in hyderabad",
    "mattress price in chennai", "mattress price in kolkata",
    "mattress wholesale market delhi", "cheapest mattress market",
    "mattress factory outlet", "custom mattress maker near me",
    "sleepwell mattress exchange offer", "wakefit mattress offer",
    "mattress sale online", "buy mattress online vs offline",

    # --- Generic Sleep & Bedroom (50+) ---
    "bedroom interior design india", "small bedroom ideas india",
    "master bedroom makeover", "guest room bed design",
    "insomnia treatment at home", "how to sleep fast in 5 minutes",
    "snoring treatment yoga", "best pillow for neck pain",
    "cervical spondylitis exercise", "sciatic nerve pain sleeping position",
    "pregnancy sleeping position", "baby sleeping tips india",
    "vastu for bedroom", "direction to sleep as per vastu",
    "bed placing as per vastu", "bedroom colour combination",
    "modern bedroom furniture design", "wooden bed design india",
    "iron bed design price", "sofa cum bed steel",
    "folding bed price list", "charpai bed design",
    "diwan bed design wooden", "bunk bed for kids india",
    "mosquito net for double bed", "bed sheet cotton double bed",
    "comforter vs blanket", "duvet vs comforter",
    "weighted blanket for anxiety", "ac comforter for double bed",
    "mattress cleaning services near me", "how to clean urine from mattress",
    "bed bugs treatment at home", "best time to sleep and wake up",
    "polyphasic sleep schedule", "sleep cycle calculator",
    "how to cure back pain fast", "yoga for better sleep",
    "meditation for sleep hindi", "sleep music rain",
    
    # --- Hindi / Regional Seeds (20) ---
    "sabse accha mattress", "best gadda", "gadda konsa le",
    "kamar dard ke liye mattress", "sleep company kaisa hai",
    "mattress kaise choose kare", "best mattress in india in hindi",
    "mattress buying guide india", "mattress unboxing hindi",

    # --- User Provided Seeds (200+) ---
    "the sleep company recliner sofa", "the sleep company onyx", "the sleep company adjustable desk",
    "the sleep company chair", "the sleep company pillow", "the sleep company table",
    "the sleep company onyx orthopedic office chair", "the sleep company smartgrid ortho mattress",
    "the sleep company ad", "the sleep company adjustable desk review", "the sleep company ai mattress",
    "the sleep company aura executive chair", "the sleep company anil kapoor", "about the sleep company",
    "the sleep company bed", "the sleep company best mattress", "the sleep company blanket",
    "the sleep company bamboo mattress protector", "the sleep company bed price", "the sleep company bedsheet",
    "the sleep company back cushion", "best the sleep company mattress", "the sleep company recliner bed",
    "the sleep company smart bed", "the sleep company smart recliner bed", "the sleep company comforter",
    "the sleep company cervical pillow review", "the sleep company coupon code", "the sleep company car neck rest",
    "the sleep company gaming chair", "the sleep company stylux premium ergonomic office chair",
    "the sleep company massage chair", "the sleep company xgen pro gaming chair", "the sleep company desk",
    "the sleep company experience store", "the sleep company elite chair", "the sleep company elev8 smart recliner bed",
    "the sleep company emilio sofa", "emma mattress vs the sleep company", "ergosmart by the sleep company",
    "the sleep company flex ergonomic office chair", "the sleep company ultron ergonomic office chair",
    "the sleep company flex chair", "the sleep company founder", "the sleep company foot massager",
    "the sleep company mattress vs flo mattress", "the sleep company vs sleepwell", "the sleep company grand elite mattress",
    "the sleep company zero gravity", "the sleep company smart grid mattress", "the sleep company smart grid",
    "the sleep company hybrid mattress", "how to use the sleep company pillow", "the sleep company mattress honest review",
    "the sleep company smart hybrid pillow", "the sleep company smartgrid hybrid pillow",
    "the sleep company smartgrid ortho hybrid mattress", "the sleep company mattress review hindi",
    "the sleep company interview", "the sleep company in hubballi", "the sleep company job",
    "the sleep company jannat zubair", "the sleep company chennai", "the sleep company tamil",
    "the sleep company kya hai", "rashi khanna the sleep company", "the sleep company luxe motorised recliner sofa",
    "the sleep company luxe pro massager motorised recliner", "the sleep company luxe pro mattress",
    "the sleep company luxe pro massager recliner sofa", "the sleep company latex mattress",
    "the sleep company luxe mattress", "the sleep company smart luxe mattress", "the sleep company smartgrid luxe mattress review",
    "the sleep company mattress ortho pro", "the sleep company neck massager", "the sleep company ortho mattress",
    "the sleep company neck pillow", "the sleep company nylon xgen pro gaming chair",
    "the sleep company ortho pro mattress", "the sleep company office chair", "the sleep company ortho vs ortho pro",
    "the sleep company pregnancy pillow", "the sleep company pocket spring mattress", "the sleep company products",
    "the sleep company plush pillow", "the sleep company mattress protector", "the sleep company smart ortho pro mattress",
    "the sleep company recliner", "the sleep company recliner sofa 3 seater", "the sleep company snowtec mattress",
    "sleepwell vs the sleep company", "sleepycat vs the sleep company", "sunday mattress vs the sleep company",
    "the sleep company tranquil", "the sleep company thin pillow", "the sleep company tranquil massage chair",
    "the sleep company shark tank", "the sleep company uno chair", "the sleep company ultron",
    "the sleep company uno office chair", "the sleep company vs wakefit", "the sleep company vs emma mattress",
    "the sleep company vs sleepycat", "the sleep company vs green soul", "the sleep company video",
    "the sleep company store visit", "wakefit mattress vs the sleep company", "the sleep company wedge pillow",
    "wakefit vs the sleep company mattress in tamil", "the sleep company smart luxe royale", "the sleep company stylux",
    "online mattress India kaisa hota hai", "peeth dard mattress",
    "ghar ke liye mattress", "gadda kahan se kharide",
    "neend acchi kaise aaye", "kamar dard ka ilaj",
    "cervical pillow kaise use kare", "office chair kaisi honi chahiye",
    "recliner bed kya hota hai", "mattress ka price",
    "sleep company gadda review", "ortho mattress matlab kya",
    "memory foam mattress kya hota hai",

    # --- Sleep & Wellness Seeds (20) ---
    "back pain solution", "better sleep tips", "pillow for neck pain",
    "office chair for back pain", "recliner bed India",
    "ergonomic chair India", "cervical pillow India",
    "sleep quality improve", "how to sleep better",
    "spine alignment mattress", "posture correction pillow",
    "neck pain exercise", "back pain yoga", "sleeping position for back pain",
    "best pillow for side sleepers", "pillow for cervical",
    "adjustable bed benefits", "zero gravity bed",
    "sleep tracker India", "snoring solution",

    # --- Office / Furniture Seeds (15) ---
    "best office chair India", "ergonomic office chair review",
    "office chair under 10000", "office chair under 20000",
    "gaming chair India", "work from home chair",
    "recliner sofa India", "motorised recliner India",
    "standing desk India", "adjustable desk India",
    "study chair India", "computer chair review",
    "mesh office chair", "chair for long sitting",
    "best chair for coding",

    # --- Use Case / Lifestyle Seeds (20) ---
    "mattress for students", "mattress for hostel",
    "bed in a box India", "mattress delivered to door",
    "100 night trial mattress", "mattress warranty India",
    "home setup India", "bedroom makeover India",
    "mattress for heavy people", "mattress for old age",
    "mattress for joint pain", "mattress for scoliosis",
    "hotel mattress India", "luxury mattress India",
    "cheap mattress online", "mattress exchange offer",
    "mattress EMI offer", "mattress Diwali sale",
    "mattress with pillow combo", "bedroom furniture India",

    # --- Long tail / Question Seeds (15) ---
    "which mattress is best for health",
    "how to choose mattress thickness",
    "is memory foam mattress good for back pain",
    "can mattress cause back pain",
    "how often should you change mattress",
    "mattress cleaning tips",
    "is orthopedic mattress good",
    "smartgrid vs foam which is better",
    "how to test mattress before buying",
    "mattress delivery time India",
    "mattress return policy India",
    "is sleep company worth it",
    "sleep company vs other brands",
    "best mattress for Indian weather",
    "mattress for hot sleepers India",

    # --- Other Brand Seeds (100+) ---
    # Wakefit full range
    "wakefit mattress review", "wakefit ortho mattress", "wakefit pillow review",
    "wakefit bed frame", "wakefit desk", "wakefit chair review",
    "wakefit vs duroflex", "wakefit vs sleepyhead", "wakefit office chair",
    "wakefit recliner", "wakefit sofa bed", "wakefit comforter",
    # Sleepyhead full range
    "sleepyhead mattress review", "sleepyhead sense mattress", "sleepyhead pillow",
    "sleepyhead bed", "sleepyhead sofa bed", "sleepyhead office chair",
    # Duroflex full range
    "duroflex mattress review", "duroflex livein mattress", "duroflex pillow",
    "duroflex vs sleepwell", "duroflex natural living", "duroflex back magic",
    # Kurlon / Sleepwell
    "kurlon mattress review", "kurlon mattress price", "kurlon ortho mattress",
    "sleepwell mattress review", "sleepwell mattress price", "sleepwell office chair",
    "sleepwell vs kurlon", "sleepwell pro nexa",
    # Sunday / Flo / Emma
    "sunday mattress review", "sunday mattress vs wakefit", "flo mattress review",
    "flo ergo mattress review", "emma mattress review india", "emma mattress india",
    # Green Soul / Chair brands
    "green soul office chair review", "green soul gaming chair", "green soul chair assembly",
    "green soul vs sleep company chair", "featherlite office chair", "featherlite chair review",
    "godrej interio office chair", "godrej interio desk", "godrej interio bed",
    # Furniture platforms
    "urban ladder bed", "urban ladder sofa", "urban ladder mattress",
    "pepperfry bed", "pepperfry sofa", "pepperfry mattress",
    "ikea bed india", "ikea sofa india", "ikea mattress india", "ikea desk india",
    # Budget chair brands
    "cellbell office chair", "misuraa standing desk", "beaatho office chair",
    "savya home office chair", "da urban office chair",
    # Cross-brand comparisons
    "wakefit vs sleep company", "sleepyhead vs sleep company", "duroflex vs sleep company",
    "green soul vs featherlite", "wakefit vs urban ladder", "ikea vs pepperfry",
    "best office chair brand india", "best mattress brand india 2025",
    "best recliner sofa india", "best adjustable desk india",
    "best gaming chair india under 30000", "best standing desk india",
    # Product type searches
    "motorised recliner sofa india", "massage chair india",
    "zero gravity recliner india", "3 seater recliner sofa",
    "height adjustable desk india", "electric standing desk india",
    "ergonomic mesh office chair", "high back office chair india",
]


MAX_KEYWORDS = 15000
MAX_DEPTH = 1
THREADS = 6              # ✅ Fix #1: Reduced from 15 to 6
MAX_REQUESTS_PER_SEC = 8 # ✅ Fix #2: Global rate limit (total, not per thread)

# Proxy list — add your VPN/proxy IPs here
# Format: "http://IP:PORT" or "socks5://IP:PORT"
PROXIES = [
    # "http://127.0.0.1:8080",   # Example: local VPN proxy
    # "socks5://127.0.0.1:1080", # Example: SOCKS5 proxy
]

FILTER_KEYWORDS = [
    "free", "porn", "sex", "xxx", "hentai",
    "download", "mp3", "torrent"
]

ENDPOINTS = [
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=en-IN&q={}",
    "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=hi&q={}",
]

# ---------------------------------------
# ANALYSIS CONFIGURATION
# ---------------------------------------
NGRAM_WEIGHTS = {
    # High relevance
    "mattress": 0.9, "sleep": 0.8, "smartgrid": 0.9, "ortho": 0.8,
    "orthopedic": 0.8, "company": 0.7, "pillow": 0.7,
    # Intent / commercial
    "best": 0.7, "top": 0.6, "price": 0.6, "review": 0.7,
    "unboxing": 0.6, "comparison": 0.6, "vs": 0.7,
    # Product features
    "cooling": 0.7, "foam": 0.6, "memory": 0.6, "latex": 0.6,
    "firm": 0.5, "soft": 0.5, "ortho": 0.7, "recliner": 0.6,
    # Pain / health
    "pain": 0.7, "back": 0.7, "spine": 0.7, "cervical": 0.6, "neck": 0.6,
    # Competitors
    "wakefit": 0.7, "sleepyhead": 0.7, "duroflex": 0.7, "sunday": 0.5,
    # Budget
    "budget": 0.6, "cheap": 0.5, "affordable": 0.5, "under": 0.5,
    # Hindi
    "kaise": 0.4, "kya": 0.3, "kaisa": 0.4, "dard": 0.5, "gadda": 0.6,
    # Time
    "2025": 0.5, "2024": 0.4, "2026": 0.5
}

SERVICE_ACCOUNT_FILE = 'sooperblooper-llp-1c5047cbe8aa.json'
SPREADSHEET_NAME = 'Sleep Company Keywords Analysis'

# --------------------------------------------
# STORAGE
# --------------------------------------------

keyword_tree = defaultdict(list)
collected = set()
task_queue = queue.Queue()
depth_map = {}
keyword_source = {}   # NEW: track originating seed
processed_count = 0   # Global progress counter

lock = threading.Lock()

# ✅ Fix #2: Global rate limiter (semaphore + timestamp tracking)
request_times = []  # timestamps of recent requests
rate_lock = threading.Lock()

# ✅ Fix #7: Global cooldown flag
global_cooldown_until = 0  # timestamp when cooldown ends
cooldown_lock = threading.Lock()

# ✅ Fix #6: Session rotation
request_counter = 0
counter_lock = threading.Lock()


# --------------------------------------------
# FETCH FUNCTION (Dual-language) — HARDENED
# --------------------------------------------

import random
import time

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
]

# Thread-local sessions (✅ Fix #6)
thread_local = threading.local()

def get_session():
    """Get or create a requests.Session for this thread. Rotate every ~50 requests."""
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
    """✅ Fix #2: Global rate limiter — max N requests/sec across ALL threads."""
    with rate_lock:
        now = time.time()
        # Remove timestamps older than 1 second
        while request_times and request_times[0] < now - 1.0:
            request_times.pop(0)
        # If at limit, wait
        if len(request_times) >= MAX_REQUESTS_PER_SEC:
            sleep_time = 1.0 - (now - request_times[0]) + random.uniform(0.05, 0.15)
            if sleep_time > 0:
                time.sleep(sleep_time)
        request_times.append(time.time())


def check_global_cooldown():
    """✅ Fix #7: Check if we're in global cooldown."""
    global global_cooldown_until
    with cooldown_lock:
        if time.time() < global_cooldown_until:
            wait = global_cooldown_until - time.time()
            print(f"   🧊 Global cooldown active — waiting {wait:.0f}s")
            time.sleep(wait)


def trigger_global_cooldown():
    """✅ Fix #7: Trigger a global cooldown (2-5 min) on 429."""
    global global_cooldown_until
    with cooldown_lock:
        cooldown_secs = random.uniform(120, 300)
        global_cooldown_until = time.time() + cooldown_secs
        print(f"\n   🛑 429 DETECTED — GLOBAL COOLDOWN: pausing ALL threads for {cooldown_secs:.0f}s")
        print(f"   🛑 Will resume at {time.strftime('%H:%M:%S', time.localtime(global_cooldown_until))}")


def get_suggestions(query):
    results = set()
    proxy = None
    if PROXIES:
        proxy_url = random.choice(PROXIES)
        proxy = {"http": proxy_url, "https": proxy_url}

    session = get_session()

    for endpoint in ENDPOINTS:
        # ✅ Fix #7: Check global cooldown before each request
        check_global_cooldown()

        # ✅ Fix #2: Wait for rate limit
        wait_for_rate_limit()

        # ✅ Fix #4: Random jitter (not fixed delay)
        jitter = random.uniform(0.3, 0.8)
        # Occasional longer pause (~2% chance) to look human
        if random.random() < 0.02:
            jitter += random.uniform(2, 5)
        time.sleep(jitter)

        # Retry logic: 3 attempts with backoff
        for attempt in range(3):
            try:
                # ✅ Fix #6: Rotate UA per request occasionally
                if random.random() < 0.2:
                    session.headers["User-Agent"] = random.choice(USER_AGENTS)

                resp = session.get(endpoint.format(query), proxies=proxy, timeout=8)
                
                if resp.status_code == 200:
                    content = resp.text
                    if content.startswith("window.google.ac.h("):
                        content = content[content.find("(")+1 : content.rfind(")")]
                    
                    data = json.loads(content)
                    
                    if len(data) > 1 and data[1]:
                        for item in data[1]:
                            if isinstance(item, list) and len(item) > 0:
                                results.add(item[0])
                            elif isinstance(item, str):
                                results.add(item)
                    
                    break # Success
                
                elif resp.status_code in (403, 429):
                    if attempt == 0:
                        print(f"   ⚠️  Throttled on '{query[:30]}' (attempt {attempt+1})")
                    if attempt >= 1:
                        # ✅ Fix #7: Trigger global cooldown on repeated 429s
                        trigger_global_cooldown()
                        check_global_cooldown()
                    else:
                        wait_time = random.uniform(15, 45)
                        time.sleep(wait_time)
                    # Try a different proxy on retry
                    if PROXIES:
                        proxy_url = random.choice(PROXIES)
                        proxy = {"http": proxy_url, "https": proxy_url}
                    # ✅ Fix #6: New session on throttle
                    session = get_session()
                else:
                    break
            except Exception as e:
                time.sleep(2 + attempt * 2)
    
    return list(results)


# --------------------------------------------
# RELEVANCE FILTER — only keep sleep/mattress related keywords
# --------------------------------------------

RELEVANT_TERMS = [
    # The Sleep Company brand + products
    "sleep company", "sleepcompany", "smartgrid", "smart grid", "snowtec",
    "elev8", "sensai", "smart ortho", "smart luxe", "onyx", "stylux",
    "tranquil", "ergosmart", "ultron", "xgen", "emilio",
    # Core products
    "mattress", "gadda", "gadde", "pillow", "topper", "comforter",
    "mattress protector", "recliner bed", "recliner sofa", "recliner",
    "office chair", "gaming chair", "ergonomic chair", "desk",
    "adjustable desk", "standing desk", "sofa", "bed",
    # Mattress brands
    "wakefit", "sleepyhead", "sleepycat", "duroflex",
    "flo mattress", "flo ergo", "emma mattress", "springtek", "centuary",
    "kurlon", "peps", "sleepwell", "sleepsia", "nilkamal",
    "livpure", "amore", "king koil", "repose mattress",
    "sunidra", "eclipse mattress", "refresh mattress", "hush mattress",
    "sunday mattress", "wooden street", "hometown",
    # Chair / Furniture brands
    "green soul", "greensoul", "featherlite", "godrej interio",
    "urban ladder", "pepperfry", "ikea", "cellbell", "misuraa",
    "beaatho", "savya home", "da urban", "timber taste",
    "solimo", "amazonbasics", "chairs factory",
    # Materials (mattress-specific)
    "memory foam", "latex mattress", "spring mattress", "coir mattress",
    "hybrid mattress", "ortho mattress", "orthopedic mattress",
    "cooling mattress", "foam mattress", "pocket spring",
    # Sleep specific
    "sleeping", "sleep quality", "deep sleep", "sleep apnea",
    "neend", "insomnia",
    # Hindi mattress specific
    "gadda", "konsa mattress", "kaisa mattress", "mattress lena",
    "mattress kaise", "mattress chahiye",
]

def is_relevant(keyword):
    """Check if keyword contains at least one relevant term."""
    k = keyword.lower()
    return any(term in k for term in RELEVANT_TERMS)


# --------------------------------------------
# FILTER FUNCTION
# --------------------------------------------

def is_allowed(keyword):
    k = keyword.lower()
    if any(f in k for f in FILTER_KEYWORDS):
        return False
    return is_relevant(k)


# --------------------------------------------
# WORKER THREAD
# --------------------------------------------

def worker():
    global processed_count
    while True:
        try:
            kw = task_queue.get(timeout=5)
        except:
            return

        # ✅ Fix #7: Respect global cooldown
        check_global_cooldown()

        depth = depth_map.get(kw, 0)

        if len(collected) >= MAX_KEYWORDS:
            return

        if depth > MAX_DEPTH:
            continue

        suggestions = get_suggestions(kw)

        new_found = 0
        filtered_out = 0

        with lock:
            if kw not in collected:
                collected.add(kw)

        for s in suggestions:
            if not is_allowed(s):
                filtered_out += 1
                continue

            with lock:
                keyword_tree[kw].append(s)

                if s not in collected:
                    depth_map[s] = depth + 1
                    keyword_source[s] = keyword_source.get(kw, kw)
                    task_queue.put(s)
                    new_found += 1

        # Progress output
        with lock:
            processed_count += 1
            total_sugg = len(suggestions)
            remaining = task_queue.qsize()

            if new_found > 0:
                print(f"  ✅ [{processed_count}/~{processed_count + remaining}] "
                      f"\"{kw[:40]}\" → +{new_found} new (total: {len(collected)})")
            elif processed_count % 25 == 0:
                print(f"  📊 [{processed_count}/~{processed_count + remaining}] "
                      f"Processed... {total_sugg} suggestions, {filtered_out} filtered | "
                      f"Total: {len(collected)} | Queue: {remaining}")




# --------------------------------------------
# ANALYSIS & UPLOAD FUNCTION
# --------------------------------------------

def analyze_and_upload(keywords_df, seeds_df, tree_df):
    print("\nStarting Analysis...")
    
    keywords = keywords_df["Keyword"].dropna().unique()

    # 1️⃣ Recursion Frequency Score (RFS)
    recursion_frequency = defaultdict(int)

    for _, row in tree_df.iterrows():
        parent = str(row["Parent"]).strip()
        child = str(row["Child"]).strip()

        recursion_frequency[parent] += 1
        recursion_frequency[child] += 1

    # 2️⃣ Seed Strength Score (SSS)
    seed_strength = defaultdict(int)

    for _, row in seeds_df.iterrows():
        keyword = str(row["Keyword"]).strip()
        seed_strength[keyword] += 1

    # 3️⃣ N-gram Popularity Score (NPS)
    def ngram_score(keyword):
        score = 0
        words = keyword.lower().split()
        for w in words:
            if w in NGRAM_WEIGHTS:
                score += NGRAM_WEIGHTS[w]
        return score

    # COMBINE SCORES INTO FINAL VOLUME
    final_rows = []

    for kw in keywords:
        RFS = recursion_frequency[kw]
        SSS = seed_strength[kw]
        NPS = ngram_score(kw)

        # weighted final score
        volume_score = (
            0.50 * RFS +
            0.30 * SSS +
            0.20 * NPS
        )

        final_rows.append([kw, RFS, SSS, NPS, round(volume_score, 4)])

    # SAVE OUTPUT CSV
    output_df = pd.DataFrame(final_rows, columns=[
        "keyword",
        "rfs_recursion_frequency",
        "sss_seed_strength",
        "nps_ngram_score",
        "volume_score"
    ])

    output_df.to_csv("keywords_with_volume.csv", index=False)
    print("✅ Done! File saved as: keywords_with_volume.csv")

    # GOOGLE SHEETS UPLOAD
    if not os.path.exists(SERVICE_ACCOUNT_FILE):
        print(f"\n⚠️  WARNING: '{SERVICE_ACCOUNT_FILE}' not found.")
        print("   To upload to Google Sheets, place your JSON key file in this directory.")
        return

    print(f"\n🚀 Connecting to Google Sheets: '{SPREADSHEET_NAME}'...")
    
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    
    try:
        creds = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=scopes)
        client = gspread.authorize(creds)
        
        try:
            spreadsheet = client.open(SPREADSHEET_NAME)
        except gspread.SpreadsheetNotFound:
            print(f"❌ Error: Spreadsheet '{SPREADSHEET_NAME}' not found.")
            print("   Please create a Google Sheet with this exact name and share it with the service account email.")
            return

        # Generate timestamp for this run
        timestamp = datetime.now().strftime("%b%d_%H-%M-%S")

        # Define the datasets to upload
        uploads = [
            (output_df, "Volume Analysis"),
            (keywords_df, "All Keywords"),
            (seeds_df, "Keywords by Seed"),
            (tree_df, "Keyword Tree")
        ]

        for df, base_name in uploads:
            sheet_name = f"{base_name} ({timestamp})"
            print(f"   • Uploading '{sheet_name}'...")
            try:
                # Try to open the worksheet, create if it doesn't exist
                try:
                    worksheet = spreadsheet.worksheet(sheet_name)
                except gspread.WorksheetNotFound:
                    worksheet = spreadsheet.add_worksheet(title=sheet_name, rows=100, cols=20)
                
                # Prepare data
                df_clean = df.fillna("")
                data = [df_clean.columns.values.tolist()] + df_clean.values.tolist()
                
                # Clear and update
                worksheet.clear()
                worksheet.update(data)
                print(f"     ✅ Uploaded {len(df)} rows to '{sheet_name}'")
                
            except Exception as e:
                print(f"     ❌ Failed to upload '{sheet_name}': {e}")

        print("\n✨ All uploads complete!")
        
    except Exception as e:
        print(f"❌ An error occurred during connection: {e}")


# --------------------------------------------
# MAIN FUNCTION
# --------------------------------------------

def main():
    # -------------------------------------------
    # Load existing keywords from previous runs
    # -------------------------------------------
    existing_count = 0
    if os.path.exists("youtube_keywords.csv"):
        try:
            existing_df = pd.read_csv("youtube_keywords.csv")
            col = "Keyword" if "Keyword" in existing_df.columns else "keyword"
            for _, row in existing_df.iterrows():
                kw = str(row[col]).strip()
                if kw and kw != "nan":
                    collected.add(kw)
                    depth_map[kw] = row.get("Depth", 0) if "Depth" in existing_df.columns else 0
                    if "Origin_Seed" in existing_df.columns and pd.notna(row.get("Origin_Seed")):
                        keyword_source[kw] = str(row["Origin_Seed"])
            existing_count = len(collected)
            print(f"📂 Loaded {existing_count} existing keywords from youtube_keywords.csv")
        except Exception as e:
            print(f"⚠️  Could not load existing keywords: {e}")

    # Load seeds from ranked_keywords_seeds.json (priority) + hardcoded SEED_KEYWORDS
    all_seeds = list(SEED_KEYWORDS)

    # Load ranked keywords as additional seeds
    seeds_json = "ranked_keywords_seeds.json"
    if os.path.exists(seeds_json):
        try:
            with open(seeds_json, "r") as f:
                ranked_seeds = json.load(f)
            all_seeds = list(set(all_seeds + ranked_seeds))
            print(f"📂 Loaded {len(ranked_seeds)} ranked keywords from {seeds_json}")
        except Exception as e:
            print(f"⚠️  Could not load {seeds_json}: {e}")

    # Queue seeds for exploration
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

    # ✅ Fix #5: Shuffle queue to avoid burst patterns on same base keyword
    shuffled = []
    while not task_queue.empty():
        try:
            shuffled.append(task_queue.get_nowait())
        except:
            break
    random.shuffle(shuffled)
    for kw in shuffled:
        task_queue.put(kw)
    print(f"🔀 Queue shuffled to avoid burst patterns")

    print(f"🌱 Queued {queued} seeds ({new_seeds} new) for depth-{MAX_DEPTH} exploration")
    print(f"🎯 Target: {MAX_KEYWORDS} total keywords | MAX_DEPTH: {MAX_DEPTH}")
    print(f"⚙️  Threads: {THREADS} | Rate: {MAX_REQUESTS_PER_SEC} req/s | Jitter: 0.4-1.2s\n")

    try:
        with ThreadPoolExecutor(max_workers=THREADS) as executor:
            futures = [executor.submit(worker) for _ in range(THREADS)]
            for f in futures:
                f.result()

        print("\nScraping complete.")
    
    except KeyboardInterrupt:
        print("\n\n⚠️ Interrupted by User! Saving collected data...")
    
    finally:
        new_keywords = len(collected) - existing_count
        print(f"Total unique keywords: {len(collected)} (+{new_keywords} new)")

        # -----------------------------
        # Export main keyword list
        # -----------------------------
        if collected:
            df = pd.DataFrame({
                "Keyword": list(collected),
                "Depth": [depth_map.get(k, None) for k in collected],
                "Origin_Seed": [keyword_source.get(k, None) for k in collected]
            })

            df.to_csv("youtube_keywords.csv", index=False)
            df.to_excel("youtube_keywords.xlsx", index=False)

            # -----------------------------
            # Export parent → child tree
            # -----------------------------
            tree_rows = []
            for parent, children in keyword_tree.items():
                for child in children:
                    tree_rows.append([parent, child])

            tree_df = pd.DataFrame(tree_rows, columns=["Parent", "Child"])
            tree_df.to_csv("keyword_tree.csv", index=False)

            # -----------------------------
            # Export seed-based grouping
            # -----------------------------
            source_df = pd.DataFrame(
                [(k, keyword_source.get(k, None)) for k in collected],
                columns=["Keyword", "Origin_Seed"]
            )
            source_df.to_csv("keywords_by_seed.csv", index=False)

            print("\nFiles generated:")
            print(" - youtube_keywords.csv")
            print(" - youtube_keywords.xlsx")
            print(" - keyword_tree.csv")
            print(" - keywords_by_seed.csv")

            # analyze_and_upload(df, source_df, tree_df)
        else:
            print("No keywords collected to save.")


# --------------------------------------------

if __name__ == "__main__":
    main()
