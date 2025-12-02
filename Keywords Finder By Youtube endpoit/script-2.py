import requests
import time
import threading
import queue
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
import os
import gspread
from datetime import datetime
from google.oauth2.service_account import Credentials

# --------------------------------------------
# CONFIGURATION
# --------------------------------------------

# --------------------------------------------
# --------------------------------------------
# INDIA MATTRESS INDUSTRY SEED KEYWORDS
# --------------------------------------------

SEED_KEYWORDS = [
    
]


MAX_KEYWORDS = 5000
MAX_DEPTH = 4
THREADS = 10
DELAY = 0.15

# Add India proxies if you want stronger India targeting
PROXIES = [
    # "http://IP:PORT",
]

FILTER_KEYWORDS = [
    "free", "porn", "sex", "xxx", "hentai",
    "download", "mp3", "torrent"
]

# Hindi + English (India)
ENDPOINTS = [
    "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&gl=IN&hl=en-IN&q={}",
    "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&gl=IN&hl=hi&q={}",
]

# ---------------------------------------
# ANALYSIS CONFIGURATION
# ---------------------------------------
NGRAM_WEIGHTS = {
    "best": 0.7, "top": 0.6, "price": 0.6,
    "review": 0.5, "vs": 0.5, "unboxing": 0.4,
    "comparison": 0.4, "cheap": 0.3,
    "kaise": 0.3, "kya": 0.2, "2024": 0.2
}

SERVICE_ACCOUNT_FILE = 'sooperblooper-llp-1c5047cbe8aa.json'
SPREADSHEET_NAME = 'Youtube Keywords Analysis'

# --------------------------------------------
# STORAGE
# --------------------------------------------

keyword_tree = defaultdict(list)
collected = set()
task_queue = queue.Queue()
depth_map = {}
keyword_source = {}   # NEW: track originating seed

lock = threading.Lock()


# --------------------------------------------
# FETCH FUNCTION (Dual-language)
# --------------------------------------------

def get_suggestions(query):
    results = set()

    proxy = None
    if PROXIES:
        proxy = {"http": PROXIES[0], "https": PROXIES[0]}

    for endpoint in ENDPOINTS:
        try:
            resp = requests.get(endpoint.format(query), proxies=proxy, timeout=5)
            data = resp.json()
            if len(data) > 1:
                for s in data[1]:
                    results.add(s)
        except:
            continue

    return list(results)


# --------------------------------------------
# FILTER FUNCTION
# --------------------------------------------

def is_allowed(keyword):
    k = keyword.lower()
    return not any(f in k for f in FILTER_KEYWORDS)


# --------------------------------------------
# WORKER THREAD
# --------------------------------------------

def worker():
    while True:
        try:
            kw = task_queue.get(timeout=3)
        except:
            return

        depth = depth_map.get(kw, 0)

        if len(collected) >= MAX_KEYWORDS:
            return

        if depth > MAX_DEPTH:
            continue

        suggestions = get_suggestions(kw)

        with lock:
            if kw not in collected:
                collected.add(kw)
                print(f"[{len(collected)}/{MAX_KEYWORDS}] {kw}")

        for s in suggestions:
            if not is_allowed(s):
                continue

            with lock:
                keyword_tree[kw].append(s)

                if s not in collected:
                    depth_map[s] = depth + 1

                    # Track originating seed
                    if s not in keyword_source:
                        keyword_source[s] = keyword_source.get(kw, kw)

                    task_queue.put(s)

        time.sleep(DELAY)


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
    # Initialize all seed keywords
    for kw in SEED_KEYWORDS:
        depth_map[kw] = 0
        keyword_source[kw] = kw  # each seed maps to itself
        task_queue.put(kw)

    with ThreadPoolExecutor(max_workers=THREADS) as executor:
        futures = [executor.submit(worker) for _ in range(THREADS)]
        for f in futures:
            f.result()

    print("\nScraping complete.")
    print(f"Total unique keywords: {len(collected)}")

    # -----------------------------
    # Export main keyword list
    # -----------------------------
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

    # -----------------------------
    # Run Analysis & Upload
    # -----------------------------
    analyze_and_upload(df, source_df, tree_df)


# --------------------------------------------

if __name__ == "__main__":
    main()
