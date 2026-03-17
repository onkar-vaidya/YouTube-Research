import os
import logging
import json
import time
import requests
import argparse
from dotenv import load_dotenv
import certifi
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import random

# Set SSL cert
os.environ["SSL_CERT_FILE"] = certifi.where()

# Load env vars
load_dotenv(override=True)

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("video-processor")

# Gemini Client
try:
    from google import genai
    from google.genai import types
except ImportError:
    raise RuntimeError("google-genai package required. pip install google-genai")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise SystemExit("Set GEMINI_API_KEY environment variable")

MODEL = os.getenv("MODEL", "gemini-2.0-flash")
client = genai.Client(api_key=GEMINI_API_KEY)

SUGGEST_URL = "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&gl=IN&hl=en-IN&q={}"

# --- Rate Limiter & Retry Logic ---

class RateLimiter:
    """Enforce a minimum interval between calls to avoid hitting rate limits."""
    def __init__(self, calls_per_minute=15):
        self.interval = 60.0 / calls_per_minute
        self.last_call = 0
        self.lock = threading.Lock()

    def wait(self):
        with self.lock:
            now = time.time()
            elapsed = now - self.last_call
            if elapsed < self.interval:
                time.sleep(self.interval - elapsed)
            self.last_call = time.time()

# Global Rate Limiter (15 RPM for Free Tier)
# We set it slightly lower (e.g. 12 RPM) to be safe with multiple threads or bursts
rate_limiter = RateLimiter(calls_per_minute=12)

def retry_with_backoff(retries=5, backoff_in_seconds=5):
    """Decorator to retry functions on exception with exponential backoff."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            x = 0
            while True:
                try:
                    # Enforce rate limit before calling
                    rate_limiter.wait()
                    return func(*args, **kwargs)
                except Exception as e:
                    if x == retries:
                        logger.error(f"Failed after {retries} retries: {e}")
                        raise
                    
                    # Check if it's a 429 or similar
                    msg = str(e).lower()
                    if "429" in msg or "quota" in msg or "resource_exhausted" in msg:
                        sleep = (backoff_in_seconds * 2 ** x) + random.uniform(0, 1)
                        logger.warning(f"Rate limit hit. Retrying in {sleep:.1f}s...")
                        time.sleep(sleep)
                    else:
                        # For other errors, maybe don't retry or retry less? 
                        # For now, we retry everything to be robust.
                        logger.warning(f"Error: {e}. Retrying...")
                        time.sleep(backoff_in_seconds)
                    x += 1
        return wrapper
    return decorator

# --- Core Functions ---

def get_suggestions(keyword: str):
    """Return list of suggestions from suggestqueries endpoint."""
    try:
        url = SUGGEST_URL.format(requests.utils.requote_uri(keyword))
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        return data[1] if len(data) > 1 else []
    except Exception as e:
        return []

@retry_with_backoff(retries=5, backoff_in_seconds=10)
def analyze_title_intent(title: str):
    """Analyze title intent using Gemini."""
    system_prompt = (
        "You are an expert YouTube Strategist. "
        "Your task is to analyze an 'old' YouTube title to guide a new content creation process. "
        "Return ONLY a valid JSON object."
    )
    user_prompt = f"""
    Old YouTube Title: "{title}"

    Your task is to:
    1. Infer the most likely topic of the video
    2. Identify the primary keyword
    3. List 5–15 semantic/LSI keywords
    4. Predict the full content structure of the video (what sections it likely contains)
    5. Classify the intent (Educational, Entertainment, Transactional)
    6. Write a clean, short context summary that will help a Python script decide which keywords to scrape from YouTube.

    DO NOT generate a new title or description here.
    Only return the context and keyword predictions.

    Output Format (JSON ONLY):
    {{
      "topic": "...",
      "primary_keyword": "...",
      "lsi_keywords": ["keyword1", "keyword2", ...],
      "content_structure": ["Section 1", "Section 2", ...],
      "intent": "...",
      "context_summary": "..."
    }}
    """
    
    response = client.models.generate_content(model=MODEL, contents=[system_prompt, user_prompt])
    text = response.text if hasattr(response, "text") else str(response)
    start = text.find("{")
    end = text.rfind("}") + 1
    if start != -1 and end != -1:
        return json.loads(text[start:end])
    return {"primary_keyword": title, "lsi_keywords": [title], "context_summary": "Analysis failed."}

def deep_expand(seeds: list, target_count=50):
    """Recursively expand keywords."""
    collected = set(s.lower().strip() for s in seeds)
    queue = list(collected)
    searched = set()

    while len(collected) < target_count and queue:
        current_seed = queue.pop(0)
        if current_seed in searched:
            continue
        searched.add(current_seed)
        
        suggestions = get_suggestions(current_seed)
        for s in suggestions:
            s_clean = s.lower().strip()
            if len(s_clean) < 3: continue
            if s_clean not in collected:
                collected.add(s_clean)
                queue.append(s_clean)
                if len(collected) >= target_count: break
        time.sleep(0.05)
    return list(collected)

@retry_with_backoff(retries=5, backoff_in_seconds=10)
def generate_final_metadata(primary_keyword: str, lsi_keywords: list, scraped_keywords: list, context_summary: str):
    """Generate final metadata using Gemini."""
    system_prompt = "You are an expert YouTube Strategist. Return ONLY a valid JSON object."
    user_prompt = f"""
    I will give you the following inputs:
    Primary keyword: {primary_keyword}
    LSI keywords: {', '.join(lsi_keywords)}
    Scraped YouTube/Google keyword suggestions: {', '.join(scraped_keywords)}
    Original context summary: {context_summary}

    Using all inputs, generate final optimized YouTube metadata by following these steps:

    1. Create 3 Highly-Optimized Titles
    SEO-focused title (front-load keyword, under 60 chars)
    CTR/viral title (curiosity gap, emotional trigger, still accurate)
    Balanced title (CTR + SEO combined)

    2. Write a Fully Optimized Description
    Must include:
    2-line SEO hook with primary keyword
    200–250 word mini-blog body using semantic keywords
    Timestamps (you must generate them based on topic)
    Strong CTA

    3. Generate Tags & Hashtags
    15–20 tags (mix of broad, niche, long-tail, misspellings)
    Exactly 3–5 hashtags

    4. Thumbnail Direction
    Create a visual concept that matches the strongest title.

    Output Format (JSON ONLY):
    {{
      "titles": [
        {{"type": "SEO", "text": "..."}},
        {{"type": "Viral", "text": "..."}},
        {{"type": "Balanced", "text": "..."}}
      ],
      "description": "...",
      "tags": ["tag1", "tag2", ...],
      "hashtags": ["#tag1", "#tag2", ...],
      "thumbnail_direction": "..."
    }}
    """
    
    response = client.models.generate_content(model=MODEL, contents=[system_prompt, user_prompt])
    text = response.text if hasattr(response, "text") else str(response)
    start = text.find("{")
    end = text.rfind("}") + 1
    if start != -1 and end != -1:
        return json.loads(text[start:end])
    return {}

# --- Worker Function ---

def process_single_row(row, index, total):
    """Process a single row and return the updated row dictionary."""
    try:
        title = str(row.get("Video Title", "")).strip()
        if not title or title.lower() == "nan":
            return row

        # 1. Analyze
        analysis = analyze_title_intent(title)
        primary_kw = analysis.get("primary_keyword", title)
        lsi_kws = analysis.get("lsi_keywords", [])
        context = analysis.get("context_summary", "")

        # 2. Scrape
        seeds = [primary_kw] + lsi_kws
        scraped = deep_expand(seeds, target_count=40)

        # 3. Generate
        metadata = generate_final_metadata(primary_kw, lsi_kws, scraped, context)

        # 4. Fill Data
        titles = metadata.get("titles", [])
        seo_title = next((t["text"] for t in titles if t.get("type") == "SEO"), "")
        viral_title = next((t["text"] for t in titles if t.get("type") == "Viral"), "")
        balanced_title = next((t["text"] for t in titles if t.get("type") == "Balanced"), "")

        # Update Row
        updated_row = row.copy()
        updated_row["Optimized Title (SEO)"] = seo_title
        updated_row["Optimized Title (Viral)"] = viral_title
        updated_row["Optimized Title (Balanced)"] = balanced_title
        updated_row["New Description"] = metadata.get("description", "")
        updated_row["New Tags"] = ", ".join(metadata.get("tags", []))
        updated_row["New Hashtags"] = ", ".join(metadata.get("hashtags", []))
        updated_row["Thumbnail Direction"] = metadata.get("thumbnail_direction", "")
        updated_row["Primary Keyword"] = primary_kw
        updated_row["Context Summary"] = context
        
        return updated_row
    except Exception as e:
        logger.error(f"Error processing row {index}: {e}")
        return row

# --- Main Processing Logic ---

def process_file(input_file, output_file, max_workers=1):
    if not os.path.exists(input_file):
        logger.error(f"Input file not found: {input_file}")
        return

    logger.info(f"Reading from {input_file}...")
    
    # Read Input
    ext = os.path.splitext(input_file)[1].lower()
    try:
        if ext == '.xlsx':
            df_input = pd.read_excel(input_file)
        elif ext == '.csv':
            df_input = pd.read_csv(input_file)
        else:
            logger.error(f"Unsupported file extension: {ext}")
            return
    except Exception as e:
        logger.error(f"Error reading file: {e}")
        return

    # Check for existing output to resume
    processed_ids = set()
    df_output = pd.DataFrame()
    
    if os.path.exists(output_file):
        logger.info(f"Found existing output file {output_file}. Resuming...")
        try:
            out_ext = os.path.splitext(output_file)[1].lower()
            if out_ext == '.xlsx':
                df_output = pd.read_excel(output_file)
            else:
                df_output = pd.read_csv(output_file)
            
            # Check which IDs are *successfully* processed
            if "Video ID" in df_output.columns:
                for index, row in df_output.iterrows():
                    vid_id = str(row.get("Video ID", ""))
                    # Check if it was an error or empty
                    context = str(row.get("Context Summary", ""))
                    seo_title = str(row.get("Optimized Title (SEO)", ""))
                    
                    if context != "Error." and seo_title != "nan" and seo_title != "":
                        processed_ids.add(vid_id)
                
                logger.info(f"Already successfully processed {len(processed_ids)} videos.")
        except Exception as e:
            logger.warning(f"Could not read existing output file: {e}. Starting fresh.")

    # Filter rows to process
    all_rows = df_input.to_dict('records')
    rows_to_process = []
    
    for row in all_rows:
        vid_id = str(row.get("Video ID", ""))
        if vid_id not in processed_ids:
            rows_to_process.append(row)
    
    total = len(rows_to_process)
    if total == 0:
        logger.info("All videos already successfully processed!")
        return

    logger.info(f"Processing {total} remaining videos with {max_workers} threads...")

    # Initialize results with existing rows (including failed ones, which we will overwrite/append)
    # Actually, if we want to *fix* failed ones, we should probably rebuild the list or update in place.
    # Simpler approach: Load existing valid rows, and append new ones. 
    # But we need to preserve the order or at least not duplicate.
    # Let's just append new results to the file. If the file has "Error" rows, we will just append correct ones at the end?
    # No, that duplicates IDs. 
    # Better: Read the file, keep ONLY the successful ones, and then start processing the rest.
    
    final_results = []
    if not df_output.empty:
        # Keep only successful rows in the starting buffer
        for index, row in df_output.iterrows():
            vid_id = str(row.get("Video ID", ""))
            if vid_id in processed_ids:
                final_results.append(row.to_dict())
    
    # Now we have a clean slate of successful rows. We will process the rest.
    # Note: This effectively "deletes" the error rows from the output file when we first save.

    
    completed_count = 0
    lock = threading.Lock()

    # Use ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_index = {
            executor.submit(process_single_row, row, i, total): i 
            for i, row in enumerate(rows_to_process)
        }
        
        for future in as_completed(future_to_index):
            i = future_to_index[future]
            try:
                result_row = future.result()
                
                with lock:
                    final_results.append(result_row)
                    completed_count += 1
                    
                    # Real-time saving: Save every 1 row (since user asked for real-time)
                    # For performance on large files, maybe every 5 is better, but let's do 1 for safety.
                    if completed_count % 1 == 0:
                        logger.info(f"Progress: {completed_count}/{total} - Saving...")
                        temp_df = pd.DataFrame(final_results)
                        out_ext = os.path.splitext(output_file)[1].lower()
                        if out_ext == '.xlsx':
                            temp_df.to_excel(output_file, index=False)
                        else:
                            temp_df.to_csv(output_file, index=False)

            except Exception as e:
                logger.error(f"Row {i} failed: {e}")

    logger.info("All tasks completed.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Batch process YouTube videos for metadata optimization.")
    parser.add_argument("input_file", help="Path to input file (CSV or Excel)")
    parser.add_argument("output_file", help="Path to output file (CSV or Excel)")
    parser.add_argument("--threads", type=int, default=1, help="Number of threads (default: 1)")
    
    args = parser.parse_args()
    
    # Force threads to 1 or low number to respect rate limits, unless user overrides
    # But even with high threads, the RateLimiter will bottleneck it.
    process_file(args.input_file, args.output_file, max_workers=args.threads)
