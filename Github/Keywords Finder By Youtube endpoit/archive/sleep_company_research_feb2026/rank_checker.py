"""
The Sleep Company — YouTube Rank Checker
=========================================
For each keyword in youtube_keywords.csv, searches YouTube and checks
if The Sleep Company appears in the top 15 results.

Uses YouTube's internal search endpoint (no API key needed).
Saves results to CSV + optionally uploads to Google Sheets.

Usage:
    python rank_checker.py                     # Check all keywords
    python rank_checker.py --limit 50          # Check first 50 only
    python rank_checker.py --resume            # Resume from last checkpoint
"""

import requests
import json
import csv
import os
import re
import time
import random
import pandas as pd
from datetime import datetime
from urllib.parse import quote_plus
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# ============================================================
# CONFIGURATION
# ============================================================

INPUT_CSV = "youtube_keywords.csv"
OUTPUT_CSV = "sleep_company_rankings.csv"
CHECKPOINT_FILE = "rank_checker_checkpoint.json"

# The Sleep Company channel identifiers (multiple ways to match)
TARGET_CHANNEL_HANDLES = [
    "@thesleepcompany",
    "@the sleep company",
]
TARGET_CHANNEL_NAME_PATTERNS = [
    "the sleep company",
    "thesleepcompany",
]

TOP_N = 15          # Check top N results
THREADS = 15        # Concurrent search threads
DELAY_MIN = 0.3     # Min delay between requests (seconds)
DELAY_MAX = 0.8     # Max delay between requests
BATCH_SIZE = 50     # Process keywords in batches of 50

# Google Sheets config
SERVICE_ACCOUNT_FILE = 'sooperblooper-llp-1c5047cbe8aa.json'
SPREADSHEET_NAME = 'Sleep Company Keywords Analysis'

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:123.0) Gecko/20100101 Firefox/123.0",
]

# ============================================================
# STORAGE
# ============================================================

results = []           # All ranking results
all_checked = set()    # Keywords already checked
lock = threading.Lock()
progress_count = 0
total_keywords = 0

# ============================================================
# YOUTUBE SEARCH FUNCTION
# ============================================================

def search_youtube(keyword, max_results=15):
    """
    Search YouTube for a keyword and return top N results.
    Uses YouTube's internal search API endpoint.
    Returns list of dicts: {rank, title, video_id, channel_name, channel_id}
    """
    encoded = quote_plus(keyword)
    
    # YouTube's internal search endpoint (returns JSON)
    url = f"https://www.youtube.com/results?search_query={encoded}&sp=EgIQAQ%253D%253D"
    
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    
    for attempt in range(3):
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            
            if resp.status_code == 429:
                wait = (attempt + 1) * 10
                print(f"   ⚠️  Rate limited, waiting {wait}s...")
                time.sleep(wait)
                continue
            
            if resp.status_code != 200:
                time.sleep(2)
                continue
            
            html = resp.text
            
            # Extract ytInitialData JSON from the HTML
            match = re.search(r'var ytInitialData\s*=\s*(\{.*?\});\s*</script>', html, re.DOTALL)
            if not match:
                # Try alternative pattern
                match = re.search(r'ytInitialData\s*=\s*(\{.*?\});\s*', html, re.DOTALL)
            
            if not match:
                time.sleep(2)
                continue
            
            data = json.loads(match.group(1))
            
            # Navigate to video results
            search_results = []
            try:
                contents = data["contents"]["twoColumnSearchResultsRenderer"]["primaryContents"]["sectionListRenderer"]["contents"]
                
                for section in contents:
                    if "itemSectionRenderer" in section:
                        items = section["itemSectionRenderer"]["contents"]
                        for item in items:
                            if "videoRenderer" in item:
                                vr = item["videoRenderer"]
                                video_id = vr.get("videoId", "")
                                title = ""
                                if "title" in vr and "runs" in vr["title"]:
                                    title = "".join(r["text"] for r in vr["title"]["runs"])
                                
                                channel_name = ""
                                channel_id = ""
                                if "ownerText" in vr and "runs" in vr["ownerText"]:
                                    channel_name = vr["ownerText"]["runs"][0].get("text", "")
                                    nav = vr["ownerText"]["runs"][0].get("navigationEndpoint", {})
                                    channel_id = nav.get("browseEndpoint", {}).get("browseId", "")
                                
                                # Also check for channel handle
                                channel_handle = ""
                                if "ownerText" in vr and "runs" in vr["ownerText"]:
                                    nav = vr["ownerText"]["runs"][0].get("navigationEndpoint", {})
                                    canonical = nav.get("browseEndpoint", {}).get("canonicalBaseUrl", "")
                                    if canonical:
                                        channel_handle = canonical.lstrip("/").lower()
                                
                                search_results.append({
                                    "rank": len(search_results) + 1,
                                    "title": title,
                                    "video_id": video_id,
                                    "channel_name": channel_name,
                                    "channel_id": channel_id,
                                    "channel_handle": channel_handle,
                                })
                                
                                if len(search_results) >= max_results:
                                    break
                    
                    if len(search_results) >= max_results:
                        break
                        
            except (KeyError, IndexError, TypeError) as e:
                pass  # Structure might vary, continue
            
            return search_results
            
        except json.JSONDecodeError:
            time.sleep(2)
            continue
        except Exception as e:
            time.sleep(2)
            continue
    
    return []


# ============================================================
# CHANNEL MATCHING
# ============================================================

def is_sleep_company(result):
    """Check if a search result belongs to The Sleep Company."""
    channel_name = result.get("channel_name", "").lower().strip()
    channel_handle = result.get("channel_handle", "").lower().strip()
    
    # Check channel handle
    for handle in TARGET_CHANNEL_HANDLES:
        if handle in channel_handle:
            return True
    
    # Check channel name
    for pattern in TARGET_CHANNEL_NAME_PATTERNS:
        if pattern in channel_name:
            return True
    
    return False


# ============================================================
# WORKER FUNCTION
# ============================================================

def check_keyword(keyword):
    """Search YouTube for keyword, check if Sleep Company ranks in top N."""
    global progress_count
    
    time.sleep(random.uniform(DELAY_MIN, DELAY_MAX))
    
    search_results = search_youtube(keyword, max_results=TOP_N)
    
    matches = []
    for result in search_results:
        if is_sleep_company(result):
            matches.append({
                "keyword": keyword,
                "rank": result["rank"],
                "video_title": result["title"],
                "video_id": result["video_id"],
                "video_url": f"https://www.youtube.com/watch?v={result['video_id']}",
                "channel_name": result["channel_name"],
                "channel_id": result["channel_id"],
                "total_results_checked": len(search_results),
            })
    
    with lock:
        progress_count += 1
        if matches:
            results.extend(matches)
            for m in matches:
                print(f"  ✅ [{progress_count}/{total_keywords}] \"{keyword}\" → Rank #{m['rank']}: {m['video_title'][:60]}")
        
        all_checked.add(keyword)
    
    return matches


# ============================================================
# CHECKPOINT / RESUME
# ============================================================

def save_checkpoint():
    """Save current progress to checkpoint file."""
    checkpoint = {
        "checked_keywords": list(all_checked),
        "results": results,
        "timestamp": datetime.now().isoformat(),
    }
    with open(CHECKPOINT_FILE, "w") as f:
        json.dump(checkpoint, f, indent=2, ensure_ascii=False)


def load_checkpoint():
    """Load progress from checkpoint file. Returns (checked_set, results_list)."""
    if not os.path.exists(CHECKPOINT_FILE):
        return set(), []
    
    try:
        with open(CHECKPOINT_FILE, "r") as f:
            checkpoint = json.load(f)
        checked = set(checkpoint.get("checked_keywords", []))
        res = checkpoint.get("results", [])
        print(f"📂 Loaded checkpoint: {len(checked)} keywords already checked, {len(res)} rankings found")
        return checked, res
    except Exception as e:
        print(f"⚠️  Failed to load checkpoint: {e}")
        return set(), []


# ============================================================
# SAVE RESULTS
# ============================================================

def save_results_csv():
    """Save ranking results to CSV."""
    if not results:
        print("\n⚠️  No rankings found for The Sleep Company.")
        # Still save an empty file so user knows the run completed
        with open(OUTPUT_CSV, "w") as f:
            f.write("keyword,rank,video_title,video_id,video_url,channel_name,channel_id,total_results_checked\n")
        return
    
    df = pd.DataFrame(results)
    df = df.sort_values(["rank", "keyword"])
    df.to_csv(OUTPUT_CSV, index=False)
    print(f"\n✅ Results saved to {OUTPUT_CSV}")
    print(f"   → {len(results)} keyword-video ranking pairs found")
    
    # Also save a summary by keyword
    summary_file = "sleep_company_rankings_summary.csv"
    if results:
        summary_rows = []
        keywords_found = set()
        for r in results:
            kw = r["keyword"]
            if kw not in keywords_found:
                keywords_found.add(kw)
                # Find best (lowest) rank for this keyword
                best_rank = min(
                    item["rank"] for item in results if item["keyword"] == kw
                )
                count = sum(1 for item in results if item["keyword"] == kw)
                summary_rows.append({
                    "keyword": kw,
                    "best_rank": best_rank,
                    "videos_in_top_15": count,
                })
        
        summary_df = pd.DataFrame(summary_rows)
        summary_df = summary_df.sort_values("best_rank")
        summary_df.to_csv(summary_file, index=False)
        print(f"✅ Summary saved to {summary_file}")
        print(f"   → {len(keywords_found)} unique keywords where Sleep Company ranks in top {TOP_N}")


def upload_to_sheets():
    """Upload results to Google Sheets."""
    if not os.path.exists(SERVICE_ACCOUNT_FILE):
        print(f"\n⚠️  '{SERVICE_ACCOUNT_FILE}' not found. Skipping Sheets upload.")
        return
    
    if not results:
        print("\n⚠️  No results to upload.")
        return
    
    try:
        import gspread
        from google.oauth2.service_account import Credentials
    except ImportError:
        print("\n⚠️  gspread not installed. Skipping Sheets upload.")
        return
    
    print(f"\n🚀 Uploading to Google Sheets: '{SPREADSHEET_NAME}'...")
    
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    
    try:
        creds = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=scopes)
        client = gspread.authorize(creds)
        
        try:
            spreadsheet = client.open(SPREADSHEET_NAME)
        except Exception:
            print(f"❌ Spreadsheet '{SPREADSHEET_NAME}' not found. Skipping upload.")
            return
        
        timestamp = datetime.now().strftime("%b%d_%H-%M")
        
        # Upload rankings
        df = pd.DataFrame(results).sort_values(["rank", "keyword"])
        sheet_name = f"Rankings ({timestamp})"
        print(f"   • Uploading '{sheet_name}'...")
        
        try:
            worksheet = spreadsheet.worksheet(sheet_name)
        except Exception:
            worksheet = spreadsheet.add_worksheet(title=sheet_name, rows=100, cols=20)
        
        df_clean = df.fillna("")
        data = [df_clean.columns.values.tolist()] + df_clean.values.tolist()
        worksheet.clear()
        worksheet.update(data)
        print(f"     ✅ Uploaded {len(df)} rows")
        
    except Exception as e:
        print(f"❌ Sheets upload error: {e}")


# ============================================================
# MAIN
# ============================================================

def main():
    global results, all_checked, total_keywords
    
    import argparse
    parser = argparse.ArgumentParser(description="Check The Sleep Company YouTube rankings")
    parser.add_argument("--limit", type=int, default=0, help="Limit number of keywords to check (0 = all)")
    parser.add_argument("--resume", action="store_true", help="Resume from last checkpoint")
    parser.add_argument("--input", type=str, default=INPUT_CSV, help=f"Input CSV file (default: {INPUT_CSV})")
    args = parser.parse_args()
    
    input_file = args.input
    
    # Load keywords
    if not os.path.exists(input_file):
        print(f"❌ Input file '{input_file}' not found.")
        print(f"   Run script-2.py first to generate keywords, or provide a different file with --input")
        return
    
    df = pd.read_csv(input_file)
    if "Keyword" not in df.columns and "keyword" not in df.columns:
        print(f"❌ Input CSV must have a 'Keyword' or 'keyword' column.")
        return
    
    col = "Keyword" if "Keyword" in df.columns else "keyword"
    keywords = df[col].dropna().unique().tolist()
    
    # Resume from checkpoint if requested
    if args.resume:
        all_checked, results = load_checkpoint()
        keywords = [kw for kw in keywords if kw not in all_checked]
    
    if args.limit > 0:
        keywords = keywords[:args.limit]
    
    total_keywords = len(keywords)
    
    if total_keywords == 0:
        print("✅ All keywords already checked! No work to do.")
        save_results_csv()
        return
    
    print(f"""
╔══════════════════════════════════════════════════════╗
║   The Sleep Company — YouTube Rank Checker           ║
╠══════════════════════════════════════════════════════╣
║  Keywords to check : {total_keywords:<10}                       ║
║  Top N results     : {TOP_N:<10}                       ║
║  Threads           : {THREADS:<10}                       ║
║  Target channel    : @TheSleepCompany                ║
╚══════════════════════════════════════════════════════╝
""")
    
    # Split into batches of BATCH_SIZE
    batches = [keywords[i:i+BATCH_SIZE] for i in range(0, len(keywords), BATCH_SIZE)]
    total_batches = len(batches)
    
    try:
        for batch_num, batch in enumerate(batches, 1):
            batch_start = time.time()
            rankings_before = len(results)
            
            print(f"\n{'─'*55}")
            print(f"  📦 BATCH {batch_num}/{total_batches} ({len(batch)} keywords)")
            print(f"{'─'*55}")
            
            with ThreadPoolExecutor(max_workers=THREADS) as executor:
                futures = {executor.submit(check_keyword, kw): kw for kw in batch}
                
                for future in as_completed(futures):
                    try:
                        future.result()
                    except Exception as e:
                        kw = futures[future]
                        print(f"  ❌ Error checking '{kw}': {e}")
            
            # Batch complete — save checkpoint and print batch summary
            save_checkpoint()
            batch_time = time.time() - batch_start
            new_rankings = len(results) - rankings_before
            unique_kw = len(set(r["keyword"] for r in results)) if results else 0
            
            print(f"\n  📊 Batch {batch_num} done in {batch_time:.1f}s | "
                  f"+{new_rankings} rankings | "
                  f"Total: {len(results)} rankings across {unique_kw} keywords | "
                  f"Checked: {len(all_checked)}/{total_keywords}")
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted! Saving progress...")
    
    finally:
        # Always save results
        save_checkpoint()
        save_results_csv()
        
        # Print summary
        print(f"\n{'='*55}")
        print(f"  FINAL SUMMARY")
        print(f"{'='*55}")
        print(f"  Keywords checked     : {len(all_checked)}")
        print(f"  Rankings found       : {len(results)}")
        unique_kw = len(set(r["keyword"] for r in results)) if results else 0
        print(f"  Unique keywords      : {unique_kw}")
        if results:
            rank_1 = sum(1 for r in results if r["rank"] == 1)
            rank_1_to_3 = sum(1 for r in results if r["rank"] <= 3)
            rank_1_to_5 = sum(1 for r in results if r["rank"] <= 5)
            print(f"  Rank #1              : {rank_1} keywords")
            print(f"  Rank #1-3            : {rank_1_to_3} keywords")
            print(f"  Rank #1-5            : {rank_1_to_5} keywords")
        print(f"{'='*55}")


if __name__ == "__main__":
    main()
