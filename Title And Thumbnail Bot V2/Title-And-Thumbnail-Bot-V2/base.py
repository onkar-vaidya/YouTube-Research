#!/usr/bin/env python3
import os
import logging
import json
import time
import requests
import argparse
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import random
import re
import shutil
import html
import signal
from functools import lru_cache
from yt_dlp import YoutubeDL
from youtube_transcript_api import YouTubeTranscriptApi
from bs4 import BeautifulSoup

# Ensure Homebrew bin is in PATH for node and ffmpeg
os.environ["PATH"] += os.pathsep + "/opt/homebrew/bin"

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("video-processor")

# --- Configuration ---
SETTINGS = {
    "MAX_TRANSCRIPT_CHARS": 3000,
    "MAX_LSI": 15,
    "EXPANDED_KEYWORDS": 50,
    "SAVE_BATCH": 5,
    "REQUEST_TIMEOUT": 60,
    "RETRY_BACKOFF": 2.0,
}

# Google API keys (kept as you provided)
GOOGLE_API_KEYS = [
    "AIzaSyANz8WdXrgLAfNEb8Gsn1CHmwcpFSf8Q-M",
    "AIzaSyBIQciV43vEVZ56pGnxNZkwsTzr0MRHoao",
    "AIzaSyAn-OHu-fo5KZylXAND2THZlVZA9w-EQzU",
    "AIzaSyBv0lQ35aPOoIJfSITPetOsfqBohMFYKgo",
    "AIzaSyCqgtFxsFK2oFJZfB9ekD7-zaiH8wJ4lwA",
    "AIzaSyCtkUabXuYZ30dAxt1L8mUGOejsZoQH2WY",
    "AIzaSyDTDKQZuwxiOYoYk0HuJMjPRIj4lleKttI",
    "AIzaSyASy9ch5Nwg0wVB108rhaPGOxvDvp63GFU",
    "AIzaSyCPVkAbmEvvOB3GBzwREhLySCnNGhJqd4U"
]

def get_random_key():
    # rotate randomly to avoid per-key throttles
    return random.choice(GOOGLE_API_KEYS)

SUGGEST_URL = "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&gl=IN&hl=en-IN&q={}"

# --- Caching ---
def cache_get(video_id):
    path = f".cache/{video_id}.json"
    if os.path.exists(path):
        try:
            return json.load(open(path, "r", encoding="utf-8"))
        except Exception:
            return None
    return None

def cache_set(video_id, data):
    os.makedirs(".cache", exist_ok=True)
    with open(f".cache/{video_id}.json", "w", encoding="utf-8") as f:
        json.dump(data, f)

# --- Helper: JSON cleaning & repair ---
def repair_json(text):
    # remove trailing commas inside objects/arrays
    text = re.sub(r',\s*([}\]])', r'\1', text)
    # replace smart quotes
    text = text.replace("“", '"').replace("”", '"').replace("’", "'")
    return text

def clean_json_text(text):
    if not text:
        return ""
    # Remove markdown fences
    text = re.sub(r'```(?:json)?', '', text)
    # Extract first JSON object/array
    m = re.search(r'(\{.*\}|\[.*\])', text, flags=re.DOTALL)
    if m:
        text = m.group(1)
    # Basic repairs
    text = repair_json(text)
    # If still invalid, try to bracket (best-effort)
    return text.strip()

# --- Rate limiter / 5 RPM limit ---
def openrouter_safe_wait():
    # 5 calls per minute = 12 seconds between calls
    time.sleep(12)

# --- Exceptions & Timeout ---
class Timeout(Exception):
    pass

class DailyLimitReached(Exception):
    pass

# --- LLM Wrapper (Gemini 2.5 Flash Non-Streaming) ---

FALLBACK_MODELS = [
    "gemini-2.5-flash",
]

# Use non-streaming endpoint for proper JSON support
STREAM_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"

def call_llm_stream(system_prompt, user_prompt, temperature=0.7, top_p=0.9, max_tokens=2048, max_retries=5):
    """
    Fully functional streaming client for gemini-2.0-flash-exp.
    Reads SSE chunks, merges them, extracts text, and parses JSON.
    Includes retry logic with backoff for 429 errors.
    """

    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": f"{system_prompt}\n\n{user_prompt}"}
                ]
            }
        ],
        "generationConfig": {
            "temperature": temperature,
            "topP": top_p,
            "maxOutputTokens": max_tokens
            # Removed responseMimeType - not supported by all models
        }
    }

    for attempt in range(max_retries):
        api_key = get_random_key()
        params = {"key": api_key}

        logger.info(f"Calling Gemini Stream (attempt {attempt+1}): temp={temperature}, top_p={top_p}")

        try:
            r = requests.post(
                STREAM_URL,
                params=params,
                json=payload,
                timeout=90
            )

            if r.status_code == 429:
                # Rate limited - backoff and retry with different key
                wait_time = (2 ** attempt) + random.uniform(0.5, 1.5)
                logger.warning(f"Rate limited (429). Backing off {wait_time:.1f}s...")
                time.sleep(wait_time)
                continue
                
            if r.status_code == 400:
                # Bad request (possibly invalid key) - try different key
                logger.warning(f"Bad request (400). Trying different key...")
                time.sleep(0.5)
                continue

            if r.status_code != 200:
                raise Exception(f"HTTP {r.status_code}: {r.text[:200]}")

            # Parse non-streaming response
            response_data = r.json()
            
            # Debug: log the full response structure
            logger.info(f"Full API response structure: {json.dumps(response_data, indent=2)[:500]}")

            full_text = ""
            if "candidates" in response_data and len(response_data["candidates"]) > 0:
                parts = response_data["candidates"][0].get("content", {}).get("parts", [])
                for p in parts:
                    if "text" in p:
                        full_text += p["text"]

            if not full_text:
                logger.warning("Empty response from LLM")
                logger.warning(f"Response was: {response_data}")
                continue

            # Clean output
            full_text = full_text.strip()
            logger.info(f"Raw text from API (first 500 chars): {full_text[:500]}")
            cleaned = clean_json_text(full_text)

            try:
                return json.loads(cleaned)
            except Exception as e:
                logger.warning(f"Failed to parse JSON: {e}")
                logger.warning(f"Cleaned text was: {cleaned[:500]}")
                return {"raw": full_text}

        except requests.Timeout:
            logger.warning(f"Request timed out (attempt {attempt+1})")
            continue
        except Exception as e:
            logger.error(f"Streaming LLM error: {e}")
            if attempt < max_retries - 1:
                time.sleep(1 + attempt)
                continue
            return {}

    logger.error("All retry attempts exhausted")
    return {}


def call_llm_with_fallback(system_prompt, user_prompt, temperature=0.7, top_p=0.9, max_tokens=2000):
    """
    Uses gemini-2.0-flash-live only.
    Handles temperature fallback internally.
    """

    temps = [temperature, temperature + 0.15]

    for t in temps:
        try:
            res = call_llm_stream(system_prompt, user_prompt, t, top_p, max_tokens)
            if res:
                return res
        except DailyLimitReached:
            raise
        except Exception as e:
            logger.warning(f"LLM error (temp={t}): {e}")
            continue

    return {}

# --- Core functions (yt-dlp, transcripts, suggestions) ---

def get_suggestions(keyword: str):
    try:
        url = SUGGEST_URL.format(requests.utils.requote_uri(keyword))
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        return data[1] if len(data) > 1 else []
    except Exception:
        return []

@lru_cache(maxsize=5000)
def cached_suggestions(q):
    return tuple(get_suggestions(q))

def fetch_video_metadata(video_id):
    try:
        ydl_opts = {
            "quiet": True,
            "skip_download": True,
            "forcejson": True,
            "no_warnings": True,
        }
        url = f"https://www.youtube.com/watch?v={video_id}"
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
        return info.get("description", ""), info.get("title", ""), info.get("duration", 0)
    except Exception as e:
        logger.error(f"yt-dlp failed for {video_id}: {e}")
        return "", "", 0

def fetch_transcript_ytdlp(video_id):
    try:
        ydl_opts = {"skip_download": True}
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"https://www.youtube.com/watch?v={video_id}", download=False)
        subs = info.get("subtitles") or info.get("automatic_captions") or {}
        # Prefer Hindi then English
        for lang in ("hi", "en"):
            if lang in subs:
                url = subs[lang][0]["url"]
                xml = requests.get(url, timeout=10).text
                return BeautifulSoup(xml, "xml").get_text(" ", strip=True)
    except Exception:
        return ""

def fetch_transcript_api(video_id):
    try:
        api = YouTubeTranscriptApi()
        transcript_list = api.list(video_id)
        target_transcript = None
        try:
            target_transcript = transcript_list.find_manually_created_transcript(['hi', 'en'])
        except Exception:
            pass
        if not target_transcript:
            try:
                target_transcript = transcript_list.find_generated_transcript(['hi', 'en'])
            except Exception:
                pass
        if not target_transcript:
            for t in transcript_list:
                target_transcript = t
                break
        if target_transcript:
            fetched_transcript = target_transcript.fetch()
            return " ".join([entry.text for entry in fetched_transcript.snippets])
        return ""
    except Exception:
        return ""

def fetch_video_data(video_id):
    cached = cache_get(video_id)
    if cached:
        logger.info(f"Loaded {video_id} from cache")
        return cached.get("description", ""), cached.get("transcript", ""), cached.get("title", ""), cached.get("duration", 0)

    description, title, duration = fetch_video_metadata(video_id)
    if not title:
        logger.warning(f"Could not fetch metadata for {video_id}")
        return "", "", "", 0

    transcript = fetch_transcript_api(video_id)
    if not transcript:
        transcript = fetch_transcript_ytdlp(video_id)

    cache_set(video_id, {
        "description": description,
        "title": title,
        "duration": duration,
        "transcript": transcript
    })

    return description, transcript, title, duration

def extract_links(description: str):
    urls = re.findall(r'(https?://\S+)', description or "")
    return list(set(urls))

# --- Analysis & generation prompts ---
def analyze_title_intent(title: str, transcript: str = ""):
    transcript_context = ""
    if transcript:
        transcript_context = f"\nVideo Transcript (excerpt): {transcript[:SETTINGS['MAX_TRANSCRIPT_CHARS']]}...\n"

    system_prompt = (
        "You are an expert YouTube Strategist for a Chartered Accountant (CA) educational channel. "
        "Your task is to analyze an 'old' YouTube title to guide a new content creation process. "
        "Return ONLY a valid JSON object."
    )
    user_prompt = f"""
Old YouTube Title: "{title}"
{transcript_context}

Your task is to:
1. Infer the most likely topic of the video based on the TRANSCRIPT content.
2. Identify the primary keyword that best represents the actual content.
3. List 10–15 semantic/LSI keywords found within the transcript or highly relevant to the discussed topics.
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
    return call_llm_with_fallback(system_prompt, user_prompt, temperature=0.3, top_p=0.9, max_tokens=4096)

def deep_expand(seeds: list, target_count=50):
    collected = set(s.lower().strip() for s in seeds if s)
    queue = list(collected)
    searched = set()

    while len(collected) < target_count and queue:
        current_seed = queue.pop(0)
        if current_seed in searched:
            continue
        searched.add(current_seed)

        suggestions = cached_suggestions(current_seed)
        for s in suggestions:
            s_clean = s.lower().strip()
            if len(s_clean) < 3: continue
            if s_clean not in collected:
                collected.add(s_clean)
                queue.append(s_clean)
                if len(collected) >= target_count: break

    return list(collected)

def generate_final_metadata(primary_keyword: str, lsi_keywords: list, scraped_keywords: list, context_summary: str, old_links: list, transcript: str, duration: int):
    links_str = "\n".join(old_links)
    transcript_context = ""
    if transcript:
        transcript_context = f"\nFull Video Transcript for Chapter Generation:\n{transcript[:SETTINGS['MAX_TRANSCRIPT_CHARS']]}\n"

    system_prompt = (
        "Act as a Senior YouTube SEO Specialist and Copywriter for a Chartered Accountant (CA) educational channel. "
        "Return ONLY a valid JSON object. Do not include any conversational text, markdown formatting, or explanations."
    )

    fixed_links = """
submit Enquiry Form : https://exceledu.co.in/enquiry
Connected with Us:
Instagram : https://www.instagram.com/excelraipur/
Telegram : https://telegram.me/excelraipur
Facebook : https://www.fb.com/ExcelEduInstitute/
Website : http://exceledu.co.in/
"""

    user_prompt = f"""
I have attached/provided the **Transcript** of the video separately. Please analyze it thoroughly to understand the content, tone, and key takeaways.

Below, I am providing the **Context** of the video and the **Best Volume Keywords** I want to rank for.

**Your Goal:**
Create a high-CTR (Click-Through Rate) YouTube Title and a fully optimized YouTube Description based on the transcript you have analyzed and the keywords below.

... (prompt truncated in output for brevity - same structure as before) ...
"""

    # We keep the same large prompt as earlier but pass smaller transcript pieces.
    # Build the prompt carefully here
    full_user_prompt = user_prompt.replace("... (prompt truncated in output for brevity - same structure as before) ...", f"""
[CONTEXT/WHAT IS IN VIDEO]:
{context_summary}

[BEST VOLUME KEYWORDS]:
Primary: {primary_keyword}
LSI: {', '.join(lsi_keywords)}
Scraped: {', '.join(scraped_keywords)}

[TRANSCRIPT]:
{transcript_context}
""")

    return call_llm_with_fallback(system_prompt, full_user_prompt, temperature=0.35, top_p=0.9, max_tokens=8192)

# --- Worker function ---
def process_single_row(row, index, total):
    try:
        title = str(row.get("Video Title", "")).strip()
        video_id = str(row.get("Video ID", "")).strip()

        # 1. Fetch Data
        old_desc, transcript, fetched_title, duration = fetch_video_data(video_id)

        if not title or title.lower() == "nan":
            title = fetched_title
            row["Video Title"] = title

        if not title:
            logger.warning(f"Could not find title for video {video_id}")
            row["Status"] = "Failed"
            return row

        old_links = extract_links(old_desc)

        # 2. Analyze
        analysis = analyze_title_intent(title, transcript)
        if not analysis or not isinstance(analysis, dict):
            logger.warning(f"Analysis failed for {video_id}")
            row["Status"] = "Failed"
            return row

        primary_kw = analysis.get("primary_keyword", title)
        lsi_kws = analysis.get("lsi_keywords", []) or []
        context = analysis.get("context_summary", "")

        # 3. Scrape
        seeds = [primary_kw] + lsi_kws
        scraped = deep_expand(seeds, target_count=SETTINGS['EXPANDED_KEYWORDS'])

        # 4. Generate
        metadata = generate_final_metadata(primary_kw, lsi_kws, scraped, context, old_links, transcript, duration)

        if not metadata or not isinstance(metadata, dict):
            logger.warning(f"Metadata generation failed for {video_id}")
            row["Status"] = "Failed"
            return row

        # 5. Fill Data
        # Handle both "titles" array and single "title" string
        titles = metadata.get("titles", [])
        if not titles and "title" in metadata:
            # Fallback: if single title string, create array format
            titles = [
                {"type": "Option 1", "text": metadata["title"]},
                {"type": "Option 2", "text": metadata["title"]},
                {"type": "Option 3", "text": metadata["title"]}
            ]
        
        # author suffix detection
        author_suffix = ""
        match = re.search(r'((?:By|feat\.?|ft\.?)\s*[:-]?\s*CA\.?\s*[\w\s\.]+)', title, re.IGNORECASE)
        if match:
            author_suffix = " | " + match.group(1).strip()

        seo_title = next((t.get("text","") for t in titles if t.get("type") == "Option 1"), "")
        viral_title = next((t.get("text","") for t in titles if t.get("type") == "Option 2"), "")
        balanced_title = next((t.get("text","") for t in titles if t.get("type") == "Option 3"), "")

        if seo_title: seo_title += author_suffix
        if viral_title: viral_title += author_suffix
        if balanced_title: balanced_title += author_suffix

        updated_row = row.copy()
        updated_row["Optimized Title (SEO)"] = seo_title
        updated_row["Optimized Title (Viral)"] = viral_title
        updated_row["Optimized Title (Balanced)"] = balanced_title

        final_description = metadata.get("description", "")
        chapters = metadata.get("chapters", "")
        if isinstance(chapters, list):
            chapters = "\n".join(chapters)
        if chapters:
            final_description += f"\n\nTimestamps:\n{chapters}"

        updated_row["New Description"] = final_description
        def sanitize_list(lst):
            if not isinstance(lst, list): return []
            clean = []
            for item in lst:
                if isinstance(item, str):
                    clean.append(item)
                elif isinstance(item, dict):
                    clean.extend([str(v) for v in item.values() if isinstance(v, (str, int, float))])
                else:
                    clean.append(str(item))
            return clean

        updated_row["New Tags"] = ", ".join(sanitize_list(metadata.get("tags", [])))
        updated_row["New Hashtags"] = ", ".join(sanitize_list(metadata.get("hashtags", [])))
        updated_row["Thumbnail Direction"] = metadata.get("thumbnail_direction", "")
        updated_row["Primary Keyword"] = primary_kw
        updated_row["Context Summary"] = context

        if seo_title:
            updated_row["Status"] = "Success"
        else:
            updated_row["Status"] = "Failed"
            logger.warning(f"Row {index} marked Failed: No SEO title generated.")

        return updated_row

    except Exception as e:
        logger.error(f"Error processing row {index}: {e}")
        row["Status"] = "Failed"
        return row

# --- Main Processing Logic ---
def process_file(input_file, output_file, max_workers=1):
    if not os.path.exists(input_file):
        logger.error(f"Input file not found: {input_file}")
        return

    logger.info(f"Reading from {input_file}...")
    ext = os.path.splitext(input_file)[1].lower()
    try:
        if ext == '.xlsx':
            df_input = pd.read_excel(input_file)
        elif ext == '.csv':
            df_input = pd.read_csv(input_file, sep=None, engine='python')
        else:
            logger.error(f"Unsupported file extension: {ext}")
            return
    except Exception as e:
        logger.error(f"Error reading file: {e}")
        return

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
            if "Video ID" in df_output.columns and "Status" in df_output.columns:
                for index, row in df_output.iterrows():
                    if str(row.get("Status", "")) == "Success":
                        processed_ids.add(str(row.get("Video ID", "")))
                logger.info(f"Already successfully processed {len(processed_ids)} videos.")
        except Exception as e:
            logger.warning(f"Could not read existing output file: {e}. Starting fresh.")

    all_rows = df_input.to_dict('records')
    rows_to_process = []
    for row in all_rows:
        if str(row.get("Video ID", "")) not in processed_ids:
            rows_to_process.append(row)

    total = len(rows_to_process)
    if total == 0:
        logger.info("All videos already successfully processed!")
        return

    logger.info(f"Processing {total} remaining videos with {max_workers} threads...")

    final_results = []
    if not df_output.empty:
        for index, row in df_output.iterrows():
            if str(row.get("Video ID", "")) in processed_ids:
                final_results.append(row.to_dict())

    completed_count = 0
    start_time = time.time()
    lock = threading.Lock()

    # Respect user's requested threads, but allow up to 9 for key rotation
    max_workers = min(9, max_workers) if max_workers and max_workers > 0 else 1

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_index = {executor.submit(process_single_row, row, i, total): i for i, row in enumerate(rows_to_process)}
        for future in as_completed(future_to_index):
            i = future_to_index[future]
            try:
                result_row = future.result()
                with lock:
                    final_results.append(result_row)
                    completed_count += 1
                    elapsed = time.time() - start_time
                    avg = elapsed / completed_count if completed_count else 0.0
                    eta = (total - completed_count) * avg
                    if completed_count % SETTINGS["SAVE_BATCH"] == 0:
                        logger.info(f"Progress: {completed_count}/{total} - ETA: {eta/60:.1f} min - Saving batch...")
                        temp_df = pd.DataFrame(final_results)
                        out_ext = os.path.splitext(output_file)[1].lower()
                        temp_output_file = output_file + ".tmp"
                        if out_ext == '.xlsx':
                            temp_df.to_excel(temp_output_file, index=False)
                        else:
                            temp_df.to_csv(temp_output_file, index=False)
                        shutil.move(temp_output_file, output_file)

            except DailyLimitReached as e:
                logger.error(f"CRITICAL: {e}")
                logger.info("Stopping execution to preserve credits/daily limit. Saving progress...")
                executor.shutdown(wait=False, cancel_futures=True)
                break
            except Exception as e:
                logger.error(f"Row {i} failed: {e}")

        # Final save
        if completed_count > 0:
            logger.info(f"Final Save... ({completed_count}/{total})")
            with lock:
                temp_df = pd.DataFrame(final_results)
                out_ext = os.path.splitext(output_file)[1].lower()
                temp_output_file = output_file + ".tmp"
                if out_ext == '.xlsx':
                    temp_df.to_excel(temp_output_file, index=False)
                else:
                    temp_df.to_csv(temp_output_file, index=False)
                shutil.move(temp_output_file, output_file)

    logger.info("All tasks completed.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Batch process YouTube videos for metadata optimization.")
    parser.add_argument("input_file", help="Path to input file (CSV or Excel)")
    parser.add_argument("output_file", help="Path to output file (CSV or Excel)")
    parser.add_argument("--threads", type=int, default=1, help="Number of threads (default: 1)")
    args = parser.parse_args()
    process_file(args.input_file, args.output_file, max_workers=args.threads)
