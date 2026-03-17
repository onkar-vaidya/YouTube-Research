"""
Full YouTube Search Logger + Sleep Company Rank Checker
========================================================
For each keyword in youtube_keywords.csv:
  1. Search YouTube (India region, gl=IN)
  2. Fetch top 20 results (shorts + long videos)
  3. Log ALL results to JSON (full data preserved)
  4. Mark: OFFICIAL (Sleep Company channel), OTHER_MENTION, UNRELATED
  5. Generate summary CSV for Sleep Company rankings

Usage:
    python full_search_logger.py                  # Check all keywords
    python full_search_logger.py --limit 100      # Check first 100 only
    python full_search_logger.py --resume         # Resume from checkpoint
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
OUTPUT_JSON = "youtube_search_full_log.json"
OUTPUT_RANKINGS_CSV = "sleep_company_rankings.csv"
OUTPUT_SUMMARY_CSV = "sleep_company_rankings_summary.csv"
CHECKPOINT_FILE = "search_logger_checkpoint.json"

TOP_N = 50           # Fetch top 50 results
THREADS = 15         # Concurrent threads
DELAY_MIN = 0.3      # Min delay between requests
DELAY_MAX = 0.8      # Max delay
BATCH_SIZE = 50      # Save checkpoint every N keywords
SAVE_EVERY = 200     # Save full JSON every N keywords

# The Sleep Company channel identifiers
OFFICIAL_HANDLES = [
    "@thesleepcompany",
    "@the sleep company",
    "@sleepcompany",
]
OFFICIAL_NAME_PATTERNS = [
    "the sleep company",
    "thesleepcompany",
    "sleep company official",
]

# Patterns to detect "sleep company" mentions in titles
MENTION_PATTERNS = [
    "sleep company",
    "sleepcompany",
    "smartgrid",
    "smart grid",
]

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

all_results = {}        # keyword -> [list of 20 results]
checked_keywords = set()
lock = threading.Lock()
progress_count = 0
total_keywords = 0
rankings_found = 0

# ============================================================
# YOUTUBE SEARCH
# ============================================================

def search_youtube(keyword, max_results=20):
    """
    Search YouTube for a keyword (India region).
    Returns list of dicts with full video info.
    """
    encoded = quote_plus(keyword)
    url = f"https://www.youtube.com/results?search_query={encoded}&gl=IN&hl=en"

    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    def parse_views(view_text):
        if not view_text:
            return 0
        try:
            # Remove " views" and other text
            text = view_text.lower().replace("views", "").replace("view", "").strip()
            if "k" in text:
                return int(float(text.replace("k", "")) * 1000)
            elif "m" in text:
                return int(float(text.replace("m", "")) * 1000000)
            elif "b" in text:
                return int(float(text.replace("b", "")) * 1000000000)
            elif "lakh" in text:
                 return int(float(text.replace("lakh", "")) * 100000)
            elif "crore" in text:
                 return int(float(text.replace("crore", "")) * 10000000)
            else:
                # Remove commas
                text = text.replace(",", "")
                return int(float(text))
        except:
            return 0

    for attempt in range(3):
        try:
            resp = requests.get(url, headers=headers, timeout=15)

            if resp.status_code == 429:
                wait = (attempt + 1) * 15
                print(f"   ⚠️  Rate limited on '{keyword}', waiting {wait}s...")
                time.sleep(wait)
                continue

            if resp.status_code != 200:
                time.sleep(3)
                continue

            html = resp.text

            # Extract ytInitialData
            match = re.search(r'var ytInitialData\s*=\s*(\{.*?\});\s*</script>', html, re.DOTALL)
            if not match:
                match = re.search(r'ytInitialData\s*=\s*(\{.*?\});\s*', html, re.DOTALL)

            if not match:
                print(f"DEBUG: No ytInitialData match for {keyword}. HTML size: {len(html)}")
                time.sleep(2)
                continue

            data = json.loads(match.group(1))
            # print(f"DEBUG: Data loaded for {keyword}. Keys in data: {list(data.keys())}")

            search_results = []
            try:
                contents = data["contents"]["twoColumnSearchResultsRenderer"]["primaryContents"]["sectionListRenderer"]["contents"]
                # print(f"DEBUG: Found sectionListRenderer contents (len={len(contents)})")

                for section in contents:
                    if "itemSectionRenderer" in section:
                        items = section["itemSectionRenderer"]["contents"]
                        # print(f"DEBUG: Found itemSectionRenderer with {len(items)} items")
                        for item in items:
                            # print(f"DEBUG: Item keys: {list(item.keys())}")
                            video_data = None

                            if "videoRenderer" in item:
                                vr = item["videoRenderer"]
                                video_data = parse_video_renderer(vr, "video")
                                if video_data:
                                    pass
                                    # print(f"DEBUG: Parsed video: {video_data.get('title', 'No Title')}")
                                else:
                                    pass
                                    # print("DEBUG: parse_video_renderer returned None")

                            elif "gridShelfViewModel" in item:
                                # print("DEBUG: Processing gridShelfViewModel")
                                # New Shorts Shelf (grid format)
                                grid_contents = item["gridShelfViewModel"].get("contents", [])
                                for grid_item in grid_contents:
                                    if "shortsLockupViewModel" in grid_item:
                                        short = grid_item["shortsLockupViewModel"]
                                        entity_id = short.get("entityId", "")
                                        video_id = entity_id.replace("shorts-shelf-item-", "")
                                        
                                        overlay = short.get("overlayMetadata", {})
                                        title = overlay.get("primaryText", {}).get("content", "Unknown Short")
                                        views = overlay.get("secondaryText", {}).get("content", "")
                                        
                                        # Use accessibility text as fallback or for extra info
                                        # acc_text = short.get("accessibilityText", "")
                                        
                                        # Channel name is hard to get in this view model. 
                                        # We'll rely on title for classification or mark as Unknown.
                                        channel_name = "Unknown Channel (Short)"
                                        
                                        video_data = {
                                            "title": title,
                                            "url": f"https://www.youtube.com/shorts/{video_id}",
                                            "video_id": video_id,
                                            "views": views,
                                            "channel_name": channel_name,
                                            "cleaned_views": parse_views(views),
                                            "classification": "SHORTS", # Temporary, will be re-classified later
                                            "rank": len(search_results) + 1
                                        }
                                        search_results.append(video_data)
                                        if len(search_results) >= max_results:
                                            break
                                        
                                        # Reset video_data so it doesn't get added twice by the outer check
                                        video_data = None 

                            elif "reelShelfRenderer" in item:
                                # Old Shorts shelf
                                reels = item["reelShelfRenderer"].get("items", [])
                                for reel in reels:
                                    if "reelItemRenderer" in reel:
                                        ri = reel["reelItemRenderer"]
                                        video_data = parse_reel_renderer(ri)
                                        if video_data:
                                            video_data["rank"] = len(search_results) + 1
                                            search_results.append(video_data)
                                            if len(search_results) >= max_results:
                                                break
                                        video_data = None  # Already appended
                                    elif "shortsLockupViewModel" in reel:
                                        slvm = reel["shortsLockupViewModel"]
                                        video_data = parse_shorts_lockup(slvm)
                                        if video_data:
                                            video_data["rank"] = len(search_results) + 1
                                            search_results.append(video_data)
                                            if len(search_results) >= max_results:
                                                break
                                        video_data = None

                            if video_data:
                                video_data["rank"] = len(search_results) + 1
                                search_results.append(video_data)

                            if len(search_results) >= max_results:
                                break

                    if len(search_results) >= max_results:
                        break

            except (KeyError, IndexError, TypeError):
                pass

            return search_results

        except json.JSONDecodeError:
            time.sleep(2)
            continue
        except Exception:
            time.sleep(2)
            continue

    return []


def parse_video_renderer(vr, video_type="video"):
    """Parse a videoRenderer into a clean dict."""
    video_id = vr.get("videoId", "")

    title = ""
    if "title" in vr and "runs" in vr["title"]:
        title = "".join(r["text"] for r in vr["title"]["runs"])

    channel_name = ""
    channel_id = ""
    channel_handle = ""

    if "ownerText" in vr and "runs" in vr["ownerText"]:
        channel_name = vr["ownerText"]["runs"][0].get("text", "")
        nav = vr["ownerText"]["runs"][0].get("navigationEndpoint", {})
        channel_id = nav.get("browseEndpoint", {}).get("browseId", "")
        canonical = nav.get("browseEndpoint", {}).get("canonicalBaseUrl", "")
        if canonical:
            channel_handle = canonical.lstrip("/").lower()

    # Duration
    duration = ""
    if "lengthText" in vr:
        if "simpleText" in vr["lengthText"]:
            duration = vr["lengthText"]["simpleText"]

    # Check if it's a short based on overlay
    is_short = False
    if "thumbnailOverlays" in vr:
        for overlay in vr["thumbnailOverlays"]:
            if "thumbnailOverlayTimeStatusRenderer" in overlay:
                style = overlay["thumbnailOverlayTimeStatusRenderer"].get("style", "")
                if style == "SHORTS":
                    is_short = True
                    video_type = "short"

    # View count
    view_count = ""
    if "viewCountText" in vr:
        if "simpleText" in vr["viewCountText"]:
            view_count = vr["viewCountText"]["simpleText"]
        elif "runs" in vr["viewCountText"]:
            view_count = "".join(r["text"] for r in vr["viewCountText"]["runs"])

    # Published time
    published = ""
    if "publishedTimeText" in vr and "simpleText" in vr["publishedTimeText"]:
        published = vr["publishedTimeText"]["simpleText"]

    return {
        "video_id": video_id,
        "title": title,
        "channel_name": channel_name,
        "channel_id": channel_id,
        "channel_handle": channel_handle,
        "duration": duration,
        "video_type": "short" if is_short else video_type,
        "view_count": view_count,
        "published": published,
        "url": f"https://www.youtube.com/watch?v={video_id}",
    }


def parse_reel_renderer(ri):
    """Parse a reelItemRenderer (Shorts)."""
    video_id = ri.get("videoId", "")
    title = ""
    if "headline" in ri and "simpleText" in ri["headline"]:
        title = ri["headline"]["simpleText"]

    channel_name = ""
    if "channelTitleText" in ri and "runs" in ri["channelTitleText"]:
        channel_name = ri["channelTitleText"]["runs"][0].get("text", "")

    view_count = ""
    if "viewCountText" in ri and "simpleText" in ri["viewCountText"]:
        view_count = ri["viewCountText"]["simpleText"]

    return {
        "video_id": video_id,
        "title": title,
        "channel_name": channel_name,
        "channel_id": "",
        "channel_handle": "",
        "duration": "short",
        "video_type": "short",
        "view_count": view_count,
        "published": "",
        "url": f"https://www.youtube.com/shorts/{video_id}",
    }


def parse_shorts_lockup(slvm):
    """Parse a shortsLockupViewModel."""
    entity_id = slvm.get("entityId", "")
    video_id = ""
    # Try to extract video ID from onNavigationEndpoint or entityId
    if "onNavigationEndpoint" in slvm:
        nav = slvm["onNavigationEndpoint"]
        if "reelWatchEndpoint" in nav:
            video_id = nav["reelWatchEndpoint"].get("videoId", "")
    if not video_id:
        video_id = entity_id

    title = ""
    if "overlayMetadata" in slvm and "primaryText" in slvm["overlayMetadata"]:
        pt = slvm["overlayMetadata"]["primaryText"]
        if "content" in pt:
            title = pt["content"]

    return {
        "video_id": video_id,
        "title": title,
        "channel_name": "",
        "channel_id": "",
        "channel_handle": "",
        "duration": "short",
        "video_type": "short",
        "view_count": "",
        "published": "",
        "url": f"https://www.youtube.com/shorts/{video_id}" if video_id else "",
    }


# ============================================================
# CLASSIFICATION
# ============================================================

def classify_result(result):
    """
    Classify a search result:
      OFFICIAL     = The Sleep Company's own channel
      OTHER_MENTION = Another channel but title mentions Sleep Company
      UNRELATED    = No relation
    """
    channel_name = result.get("channel_name", "").lower().strip()
    channel_handle = result.get("channel_handle", "").lower().strip()
    title = result.get("title", "").lower()

    # Check if official channel
    for handle in OFFICIAL_HANDLES:
        if handle in channel_handle:
            return "OFFICIAL"

    for pattern in OFFICIAL_NAME_PATTERNS:
        if pattern in channel_name:
            return "OFFICIAL"

    # Check if title mentions Sleep Company
    for pattern in MENTION_PATTERNS:
        if pattern in title:
            return "OTHER_MENTION"

    # Also check channel name for partial matches
    if "sleep company" in channel_name:
        return "OFFICIAL"

    return "UNRELATED"


# ============================================================
# WORKER
# ============================================================

def check_keyword(keyword):
    """Search YouTube for keyword and classify all results."""
    global progress_count, rankings_found

    time.sleep(random.uniform(DELAY_MIN, DELAY_MAX))

    results = search_youtube(keyword, max_results=TOP_N)

    # Classify each result
    keyword_data = {
        "keyword": keyword,
        "searched_at": datetime.now().isoformat(),
        "total_results": len(results),
        "results": [],
        "sleep_company_ranks": [],
    }

    for result in results:
        classification = classify_result(result)
        result["classification"] = classification

        keyword_data["results"].append(result)

        if classification in ("OFFICIAL", "OTHER_MENTION"):
            keyword_data["sleep_company_ranks"].append({
                "rank": result["rank"],
                "type": classification,
                "title": result["title"],
                "channel": result["channel_name"],
                "video_id": result["video_id"],
            })

    with lock:
        progress_count += 1
        all_results[keyword] = keyword_data
        checked_keywords.add(keyword)

        sc_count = len(keyword_data["sleep_company_ranks"])
        if sc_count > 0:
            rankings_found += sc_count
            best = keyword_data["sleep_company_ranks"][0]
            print(f"  ✅ [{progress_count}/{total_keywords}] \"{keyword}\" → "
                  f"{best['type']} Rank #{best['rank']}: {best['title'][:55]}")
        elif progress_count % 50 == 0:
            print(f"  📊 [{progress_count}/{total_keywords}] Processed... "
                  f"({rankings_found} Sleep Company rankings so far)")

    return keyword_data


# ============================================================
# CHECKPOINT / RESUME
# ============================================================

def save_checkpoint():
    """Save progress checkpoint (lightweight)."""
    cp = {
        "checked_keywords": list(checked_keywords),
        "rankings_found": rankings_found,
        "timestamp": datetime.now().isoformat(),
    }
    with open(CHECKPOINT_FILE, "w") as f:
        json.dump(cp, f, ensure_ascii=False)


def load_checkpoint():
    """Load checkpoint."""
    if not os.path.exists(CHECKPOINT_FILE):
        return set()
    try:
        with open(CHECKPOINT_FILE, "r") as f:
            cp = json.load(f)
        checked = set(cp.get("checked_keywords", []))
        print(f"📂 Loaded checkpoint: {len(checked)} keywords already checked")
        return checked
    except Exception as e:
        print(f"⚠️  Failed to load checkpoint: {e}")
        return set()


def save_full_json():
    """Save all results to JSON."""
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)


def save_rankings_csv():
    """Save Sleep Company rankings to CSV."""
    rows = []
    for keyword, data in all_results.items():
        for sc in data.get("sleep_company_ranks", []):
            rows.append({
                "keyword": keyword,
                "rank": sc["rank"],
                "classification": sc["type"],
                "video_title": sc["title"],
                "channel_name": sc["channel"],
                "video_id": sc["video_id"],
                "video_url": f"https://www.youtube.com/watch?v={sc['video_id']}",
            })

    if rows:
        df = pd.DataFrame(rows)
        df = df.sort_values(["rank", "keyword"])
        df.to_csv(OUTPUT_RANKINGS_CSV, index=False)
        print(f"✅ Rankings saved to {OUTPUT_RANKINGS_CSV} ({len(rows)} entries)")

        # Summary
        summary = []
        seen = set()
        for r in rows:
            kw = r["keyword"]
            if kw not in seen:
                seen.add(kw)
                best = min(r2["rank"] for r2 in rows if r2["keyword"] == kw)
                count = sum(1 for r2 in rows if r2["keyword"] == kw)
                official = sum(1 for r2 in rows if r2["keyword"] == kw and r2["classification"] == "OFFICIAL")
                summary.append({
                    "keyword": kw,
                    "best_rank": best,
                    "total_appearances": count,
                    "official_count": official,
                })

        sdf = pd.DataFrame(summary).sort_values("best_rank")
        sdf.to_csv(OUTPUT_SUMMARY_CSV, index=False)
        print(f"✅ Summary saved to {OUTPUT_SUMMARY_CSV} ({len(summary)} keywords)")
    else:
        print("⚠️  No Sleep Company rankings found.")


# ============================================================
# MAIN
# ============================================================

def main():
    global total_keywords, all_results, rankings_found

    import argparse
    parser = argparse.ArgumentParser(description="Full YouTube Search Logger")
    parser.add_argument("--limit", type=int, default=0, help="Limit number of keywords to check")
    parser.add_argument("--workers", type=int, default=50, help="Number of threads")
    parser.add_argument("--resume", action="store_true", help="Resume from checkpoint")
    parser.add_argument("--input", type=str, default=INPUT_CSV, help="Input CSV")
    args = parser.parse_args()

    # Load keywords
    if not os.path.exists(args.input):
        print(f"❌ Input file '{args.input}' not found.")
        return

    df = pd.read_csv(args.input)
    col = "Keyword" if "Keyword" in df.columns else "keyword"
    keywords = df[col].dropna().unique().tolist()

    # Resume
    if args.resume:
        already_checked = load_checkpoint()
        
        # ALSO load from existing JSON to be sure
        if os.path.exists(OUTPUT_JSON):
            try:
                with open(OUTPUT_JSON, "r") as f:
                    data = json.load(f)
                    json_keys = set(data.keys())
                    before_count = len(already_checked)
                    already_checked.update(json_keys)
                    after_count = len(already_checked)
                    
                    if after_count > before_count:
                        print(f"📂 Added {after_count - before_count} keywords from JSON log to checked list")
                    
                    all_results = data
                    rankings_found = sum(
                        len(v.get("sleep_company_ranks", []))
                        for v in all_results.values()
                    )
                    print(f"📂 Loaded {len(all_results)} existing results from {OUTPUT_JSON}")
            except Exception as e:
                print(f"⚠️  Could not load existing JSON: {e}")

        keywords = [kw for kw in keywords if kw not in already_checked]

    if args.limit > 0:
        keywords = keywords[:args.limit]

    total_keywords = len(keywords)

    if total_keywords == 0:
        print("✅ All keywords already checked!")
        save_rankings_csv()
        return

    # Constants for batching and saving
    BATCH_SIZE = 500      # Save checkpoint every N keywords
    SAVE_EVERY = 500     # Save full JSON every N keywords

    print(f"""
╔══════════════════════════════════════════════════════╗
║   YouTube Search Logger + Sleep Company Checker      ║
╠══════════════════════════════════════════════════════╣
║  Keywords to check : {total_keywords:<10}                       ║
║  Top N results     : {TOP_N:<10}                       ║
║  Threads           : {args.workers:<10}                       ║
║  Region            : India (gl=IN)                   ║
║  Output            : {OUTPUT_JSON:<30} ║
╚══════════════════════════════════════════════════════╝
""")

    batches = [keywords[i:i+BATCH_SIZE] for i in range(0, len(keywords), BATCH_SIZE)]
    total_batches = len(batches)

    try:
        for batch_num, batch in enumerate(batches, 1):
            batch_start = time.time()
            rankings_before = rankings_found

            print(f"\n{'─'*55}")
            print(f"  📦 BATCH {batch_num}/{total_batches} ({len(batch)} keywords)")
            print(f"{'─'*55}")

            with ThreadPoolExecutor(max_workers=args.workers) as executor:
                futures = {executor.submit(check_keyword, kw): kw for kw in batch}
                for future in as_completed(futures):
                    try:
                        future.result()
                    except Exception as e:
                        kw = futures[future]
                        print(f"  ❌ Error: '{kw}': {e}")

            # Checkpoint after each batch
            save_checkpoint()
            batch_time = time.time() - batch_start
            new_rankings = rankings_found - rankings_before

            print(f"\n  📊 Batch {batch_num} done in {batch_time:.1f}s | "
                  f"+{new_rankings} rankings | "
                  f"Total: {rankings_found} | "
                  f"Checked: {len(checked_keywords)}/{total_keywords}")

            # Save full JSON periodically
            if len(checked_keywords) % SAVE_EVERY < BATCH_SIZE:
                save_full_json()
                print(f"  💾 JSON saved ({len(all_results)} keywords logged)")

    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted! Saving progress...")

    finally:
        # Always save everything
        print(f"\n💾 Saving all data...")
        save_full_json()
        save_checkpoint()
        save_rankings_csv()

        # Final summary
        total_checked = len(checked_keywords)
        total_results_logged = sum(len(v.get("results", [])) for v in all_results.values())
        unique_ranking_kws = len(set(
            kw for kw, v in all_results.items()
            if v.get("sleep_company_ranks")
        ))

        print(f"\n{'='*55}")
        print(f"  FINAL SUMMARY")
        print(f"{'='*55}")
        print(f"  Keywords checked     : {total_checked}")
        print(f"  Total results logged : {total_results_logged}")
        print(f"  JSON log file        : {OUTPUT_JSON}")
        print(f"  Sleep Company found  : {unique_ranking_kws} keywords")
        print(f"  Total SC rankings    : {rankings_found}")

        # Rank distribution
        official_count = 0
        other_count = 0
        for v in all_results.values():
            for sc in v.get("sleep_company_ranks", []):
                if sc["type"] == "OFFICIAL":
                    official_count += 1
                else:
                    other_count += 1

        print(f"    → OFFICIAL channel : {official_count}")
        print(f"    → OTHER_MENTION    : {other_count}")
        print(f"{'='*55}")


if __name__ == "__main__":
    main()
