import pandas as pd
import google.generativeai as genai
import argparse
import os
from tqdm import tqdm
import json
import requests
import time

# Configuration
# Configuration
MODEL_NAME = "xiaomi/mimo-v2-flash:free" # OpenRouter Model
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

def analyze_video_comments_ollama(comments, title):
    """Analyzes comments using local Ollama API."""
    prompt = f"""
    Analyze the following comments for the YouTube video titled "{title}".
    
    Identify repetitive questions, complaints, feedback, or requests.
    Group them into categories.
    Provide the count of comments for each repetitive item.
    Provide 2-3 exact quotes as examples for each item.
    
    Output strictly in JSON format with the following structure:
    {{
        "repetitive_items": [
            {{
                "type": "Question/Complaint/Feedback/Request",
                "text": "Description of the repetitive item",
                "count": Number of occurrences,
                "examples": ["Quote 1", "Quote 2"]
            }}
        ]
    }}
    
    If no repetitive content is found, return an empty list for "repetitive_items".
    Do not include any markdown formatting or explanations, just the raw JSON string.
    
    Comments:
    {comments[:35000]} 
    """
    # Truncate comments to avoid context limit issues if necessary, though llama3.2 has decent context.
    
    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "num_ctx": 8192 # Context window 8k tokens (~32k chars)
        }
    }
    
    try:
        response = requests.post(OLLAMA_URL, json=payload)
        response.raise_for_status()
        return response.json()['response']
    except Exception as e:
        return json.dumps({"error": str(e)})

def configure_genai(api_key):
    """Configures the Google GenAI SDK."""
    genai.configure(api_key=api_key)

# ... imports ...
import csv
import sys
import re
import json
import time
import argparse
import os
import threading
import queue
from typing import List, Dict, Any
import google.generativeai as genai

# Increase CSV field size limit
csv.field_size_limit(sys.maxsize)

MODEL_NAME = "gemini-2.5-flash"
RATE_LIMIT_SLEEP = 15  # 60s / 4 requests = 15s (Safe buffer for 5 RPM)

class ResultWriter:
    def __init__(self, filename, fieldnames):
        self.filename = filename
        self.fieldnames = fieldnames
        self.lock = threading.Lock()
        
        # Initialize file if needed
        if not os.path.exists(filename) or os.path.getsize(filename) == 0:
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()

    def write_rows(self, rows):
        with self.lock:
            with open(self.filename, 'a', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=self.fieldnames)
                writer.writerows(rows)
                f.flush()
            print(f"  [Writer] Saved {len(rows)} videos.")

def load_grouped_comments(file_path):
    # ... (Same as before, keeping the logic)
    """Loads comments and groups them by Video Link, aggregating keywords and search queries."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
    
    video_groups = {}
    print(f"Reading {file_path}...")
    
    try:
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            if file_path.endswith('.tsv'):
                delimiter = '\t'
            else:
                delimiter = ','
                
            pos = f.tell()
            first_line = f.readline()
            f.seek(pos)
            
            has_header = False
            fieldnames = None
            
            # Heuristic to check for header
            lower_line = first_line.lower()
            if 'http' in lower_line: 
                 has_header = False
            elif 'link' in lower_line or 'title' in lower_line or 'comments' in lower_line:
                has_header = True
            
            if has_header:
                reader = csv.DictReader(f, delimiter=delimiter)
                fieldnames = reader.fieldnames
            else:
                # Reset to start to read data including first line
                f.seek(pos)
                parts = first_line.split(delimiter)
                # Auto-assign headers based on column count
                if len(parts) >= 5:
                     fieldnames = ['Search Queries', 'Video Link', 'Title', 'Count', 'Comments']
                elif len(parts) >= 4:
                     fieldnames = ['Video Link', 'Title', 'Count', 'Comments']
                else:
                     fieldnames = ['Video Link', 'Title', 'Count', 'Comments']
                
                print(f"No header detected. Assigned fieldnames: {fieldnames}")
                reader = csv.DictReader(f, delimiter=delimiter, fieldnames=fieldnames)

            comment_col = None
            link_col = None
            title_col = None
            keywords_col = None
            search_query_col = None
            
            if fieldnames:
                candidates = ['Comments', 'comments', 'comment', 'text', 'content']
                for col in fieldnames:
                    if col in candidates:
                        comment_col = col
                        break
                for col in fieldnames:
                    if 'link' in col.lower() or 'url' in col.lower():
                        link_col = col
                        break
                for col in fieldnames:
                    if 'title' in col.lower():
                        title_col = col
                        break
                for col in fieldnames:
                    if 'keywords' in col.lower():
                        keywords_col = col
                        break
                for col in fieldnames:
                    if 'search query' in col.lower():
                        search_query_col = col
                        break

            if not comment_col:
                print(f"Warning: Could not auto-detect comment column in {fieldnames}")
                return {}
            
            print(f"Columns Detected - Comment: '{comment_col}', Link: '{link_col}', Title: '{title_col}'")
            
            row_count = 0
            for row in reader:
                row_count += 1
                video_key = "Unknown Video"
                if link_col and row.get(link_col):
                    video_key = row[link_col]
                
                video_title = ""
                if title_col and row.get(title_col):
                    video_title = row[title_col]
                
                if video_key not in video_groups:
                    video_groups[video_key] = {
                        "title": video_title, 
                        "comments": [],
                        "keywords": set(),
                        "search_queries": set(),
                        "occurrence_count": 0
                    }
                
                video_groups[video_key]["occurrence_count"] += 1
                
                if keywords_col and row.get(keywords_col):
                    kws = [k.strip() for k in row[keywords_col].split(',') if k.strip()]
                    video_groups[video_key]["keywords"].update(kws)
                
                if search_query_col and row.get(search_query_col):
                    video_groups[video_key]["search_queries"].add(row[search_query_col].strip())

                if True: # Modified to always process comments, merging from multiple rows
                    if comment_col in row and row[comment_col]:
                        entry = row[comment_col]
                        if None in row and row[None]:
                            entry += " " + " ".join(row[None])
                        
                        raw_comments = re.split(r'\s*\(likes:\s*\d+\)\s*', entry, flags=re.IGNORECASE)
                        for line in raw_comments:
                            line = line.strip()
                            if not line: continue
                            sub_lines = line.split('\n')
                            for sub in sub_lines:
                                sub = sub.strip()
                                # specific filter for "Show more" artifacts
                                if sub.lower() in ['show more', 'read more', 'show less']:
                                    continue
                                if sub:
                                    video_groups[video_key]["comments"].append(sub)
                            
            print(f"Processed {row_count} rows. Found {len(video_groups)} unique videos.")
            
            # Debug stats
            counts = [len(v['comments']) for v in video_groups.values()]
            if counts:
                print(f"Comment Count Stats: Min={min(counts)}, Max={max(counts)}, Avg={sum(counts)/len(counts):.1f}")
                over_2k = sum(1 for c in counts if c > 2000)
                print(f"Videos with > 2000 comments: {over_2k}")
                small_cnt = sum(1 for c in counts if c <= 20)
                print(f"Videos with <= 20 comments: {small_cnt}")
                
            return video_groups
            
    except Exception as e:
        raise Exception(f"Error reading file: {e}")

def analyze_video_batch(model, current_batch: List[Dict]):
    """Analyzes a batch of videos in one prompt."""
    
    prompt_parts = [
        "You are an expert data analyst. I will provide comments for multiple YouTube videos.",
        "Your task is to analyze each video's comments independently and identify questions, complaints, feedback, patterns, or requests (even if they occur only once).",
        "**Output Requirements**:",
        "1. Return ONLY a valid JSON list of objects.",
        "2. Each object in the list must correspond to one video input and contain:",
        "   - 'video_link': The exact link provided.",
        "   - 'repetitive_items': A list of objects with:",
        "       - 'type': 'Question', 'Complaint', 'Feedback', or 'Request'.",
        "       - 'text': Summary of the item (theme or specific comment).",
        "       - 'count': Count of occurrences (1 or more).",
        "       - 'examples': List of 1-2 quotes.",
        "",
        "**Input Videos**:"
    ]
    
    for v in current_batch:
        comments_text = "\n".join([f"- {c}" for c in v['comments']]) # Process all comments
        prompt_parts.append(f"\n--- VIDEO START ---\nLink: {v['id']}\nTitle: {v['title']}\nComments:\n{comments_text}\n--- VIDEO END ---")
    
    prompt = "\n".join(prompt_parts)
    prompt += "\n\nProvide the JSON output now."

    try:
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.2,
                response_mime_type="application/json"
            )
        )
        return response.text
    except Exception as e:
        # Check for 429 specifically in the exception message
        if "429" in str(e) or "exhausted" in str(e):
             raise e # Re-raise to handle in worker
        return json.dumps({"error": str(e)})

def analyze_video_batch_openrouter(api_key, current_batch: List[Dict]):
    """Analyzes a batch of videos using OpenRouter API."""
    
    prompt_parts = [
        "You are an expert data analyst. I will provide comments for multiple YouTube videos.",
        "Your task is to analyze each video's comments independently and identify questions, complaints, feedback, patterns, or requests (even if they occur only once).",
        "**Output Requirements**:",
        "1. Return ONLY a valid JSON list of objects.",
        "2. Each object in the list must correspond to one video input and contain:",
        "   - 'video_link': The exact link provided.",
        "   - 'repetitive_items': A list of objects with:",
        "       - 'type': 'Question', 'Complaint', 'Feedback', or 'Request'.",
        "       - 'text': Summary of the item (theme or specific comment).",
        "       - 'count': Count of occurrences (1 or more).",
        "       - 'examples': List of 1-2 quotes.",
        "",
        "**Input Videos**:"
    ]
    
    for v in current_batch:
        comments_text = "\n".join([f"- {c}" for c in v['comments']]) # Process all comments
        prompt_parts.append(f"\n--- VIDEO START ---\nLink: {v['id']}\nTitle: {v['title']}\nComments:\n{comments_text}\n--- VIDEO END ---")
    
    prompt = "\n".join(prompt_parts)
    prompt += "\n\nProvide the JSON output now."

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
         "HTTP-Referer": "https://github.com/CommentsAnalyzer", # Optional, for OpenRouter rankings
        "X-Title": "Comments Analyzer" # Optional
    }
    
    data = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "response_format": {"type": "json_object"}
    }
    
    try:
        response = requests.post(OPENROUTER_API_URL, headers=headers, json=data)
        
        if response.status_code == 429:
            raise Exception("429 Quota Exceeded")
            
        response.raise_for_status()
        result = response.json()
        
        if 'choices' in result and len(result['choices']) > 0:
            return result['choices'][0]['message']['content']
        else:
            return json.dumps({"error": "Empty response from OpenRouter"})
            
    except Exception as e:
        if "429" in str(e):
            raise e
        return json.dumps({"error": str(e)})

def worker_thread(api_key, batch_queue, writer, key_id):
    """Thread function that processes batches using a specific API key."""
    print(f"[Thread-{key_id}] Started.")
    
    is_gemini = MODEL_NAME.startswith("gemini")
    model = None
    
    if is_gemini:
        # Configure model for this thread
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(MODEL_NAME)
    
    while True:
        try:
            batch = batch_queue.get(timeout=3)
        except queue.Empty:
            print(f"[Thread-{key_id}] Queue empty. Exiting.")
            break

        print(f"[Thread-{key_id}] Processing batch ({len(batch)} videos)...")
        
        retry_count = 0
        success = False
        response_json = []
        
        while retry_count < 3 and not success:
            try:
                if is_gemini:
                    raw_resp = analyze_video_batch(model, batch)
                else:
                    raw_resp = analyze_video_batch_openrouter(api_key, batch)
                
                # Check for error returned as JSON string
                if '{"error":' in raw_resp:
                    err_obj = json.loads(raw_resp)
                    if "429" in err_obj.get("error", ""):
                        raise Exception("429 Quota Exceeded")
                
                # Clean markdown
                text = raw_resp
                if text.startswith("```json"): text = text[7:]
                if text.startswith("```"): text = text[3:]
                if text.endswith("```"): text = text[:-3]
                text = text.strip()
                
                response_json = json.loads(text)
                
                # Verify we got results for the videos
                results_map = {item.get('video_link'): item for item in response_json}
                missing_videos = [v['id'] for v in batch if v['id'] not in results_map]
                
                if len(missing_videos) > 0:
                    print(f"[Thread-{key_id}] Warning: Missing analysis for {len(missing_videos)} videos. Retrying...")
                    # If batch size > 1 and we are failing, maybe the batch is too big or complex?
                    # For now, just retry.
                    success = False
                    raise Exception(f"Incomplete batch response. Missing: {len(missing_videos)}")
                
                success = True
                
            except Exception as e:
                print(f"[Thread-{key_id}] Error: {e}")
                if "429" in str(e) or "exhausted" in str(e):
                    print(f"[Thread-{key_id}] Rate limit hit. Sleeping 60s...")
                    time.sleep(60) # Long sleep for quota
                else:
                    time.sleep(5)
                retry_count += 1
                
        if success:
             # Map results back to videos
            results_map = {item.get('video_link'): item for item in response_json}
            
            rows_to_write = []
            for v in batch:
                link = v['id']
                res = results_map.get(link, {})
                orig = v['orig_data']
                
                repetitive_text_all = []
                examples_all = []
                
                items = res.get('repetitive_items', [])
                if not items and not res:
                        repetitive_text_all.append("ERROR: Analysis missing in batch response")
                
                for item in items:

                    itype = item.get('type', 'General')
                    itext = item.get('text', '')
                    icount = item.get('count', '')
                    iexamples = item.get('examples', [])
                    
                    entry = f"{itext} ({icount})"
                    ex_entry = f"[{itype}] " + ", ".join([f'"{ex}"' for ex in iexamples])
                    
                    repetitive_text_all.append(f"[{itype}] {entry}")
                    examples_all.append(ex_entry)
                
                rep_content = "\n".join(repetitive_text_all)
                exact_examples = "\n".join(examples_all)
                
                # Truncate to 5000 chars as per Google Sheets limit
                if len(rep_content) > 5000:
                    rep_content = rep_content[:4997] + "..."
                if len(exact_examples) > 5000:
                    exact_examples = exact_examples[:4997] + "..."

                row = {
                    'Video Link': link,
                    'Search Queries': ", ".join(sorted(list(orig['search_queries']))),
                    'Title': v['title'],
                    'Comment Count': len(v['comments']),
                    'Repetitive Content': rep_content,
                    'Exact Examples': exact_examples
                }
                rows_to_write.append(row)
            
            writer.write_rows(rows_to_write)
        else:
            print(f"[Thread-{key_id}] Failed batch. Putting back directly to error log or skip.")
        
        batch_queue.task_done()
        
        # Rate Limit Sleep
        print(f"[Thread-{key_id}] Sleeping {RATE_LIMIT_SLEEP}s...")
        time.sleep(RATE_LIMIT_SLEEP)


def main():
    print("Script started (Concurrent Batch Mode)...")
    parser = argparse.ArgumentParser()
    parser.add_argument("file", nargs='?', help="Path to the TSV/CSV file")
    parser.add_argument("--key_file", help="Path to file containing API keys", default="api_keys.txt")
    args = parser.parse_args()

    # Load Keys
    api_keys = []
    if os.path.exists(args.key_file):
        with open(args.key_file, 'r') as f:
            api_keys = [line.strip() for line in f if line.strip()]
    
    if not api_keys:
        print("Error: No API keys found in api_keys.txt")
        return
        
    print(f"Loaded {len(api_keys)} API keys.")

    # Load Data
    file_path = args.file
    if not file_path:
        files = [f for f in os.listdir('.') if f.endswith('.csv') and 'report' not in f and 'video_data' in f]
        if files:
            file_path = files[0]
            print(f"Auto-selected file: {file_path}")
        else:
            print("Please provide a file path.")
            return

    try:
        video_groups = load_grouped_comments(file_path)
        if not video_groups:
            print("No data found.")
            return
    except Exception as e:
        print(f"Error loading data: {e}")
        return

    # Prepare Output
    base_name = os.path.splitext(os.path.basename(file_path))[0]
    output_csv = f"{base_name}_report.csv"
    print(f"Output will be saved to: {output_csv}")
    
    # Check already processed
    processed_links = set()
    if os.path.exists(output_csv):
        try:
            with open(output_csv, 'r', encoding='utf-8', errors='replace') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get('Video Link') and not row.get('Repetitive Content', '').startswith('ERROR'):
                        processed_links.add(row['Video Link'])
            print(f"Resuming... {len(processed_links)} videos already processed.")
        except:
            pass
            
    # Create Processing Queue
    videos_to_process = []
    for link, data in video_groups.items():
        if link not in processed_links:
            videos_to_process.append({
                'id': link,
                'title': data['title'],
                'comments': data['comments'],
                'orig_data': data
            })
            
    if not videos_to_process:
        print("All videos processed!")
        return
        
    print(f"Videos to process: {len(videos_to_process)}")
    
    # BATCH SETTINGS
    # Define categories based on comment counts
    v_tiny = [v for v in videos_to_process if len(v['comments']) <= 20]
    v_small = [v for v in videos_to_process if 20 < len(v['comments']) <= 100]
    v_medium = [v for v in videos_to_process if 100 < len(v['comments']) <= 500]
    v_large = [v for v in videos_to_process if 500 < len(v['comments']) <= 3000]
    v_huge = [v for v in videos_to_process if len(v['comments']) > 3000]
    
    batches = []
    
    # helper to process batches
    def create_batches(videos, batch_size, label):
        if not videos: return
        print(f"Grouping {len(videos)} {label} videos into batches of {batch_size}...")
        for i in range(0, len(videos), batch_size):
            batches.append(videos[i:i + batch_size])

    create_batches(v_tiny, 50, "Tiny (<=20 comments)")
    create_batches(v_small, 20, "Small (21-100 comments)")
    create_batches(v_medium, 3, "Medium (101-500 comments)") # Reduced to 3 for better quality
    create_batches(v_large, 1, "Large (501-3000 comments)") # Batch size 1 for high attention
    create_batches(v_huge, 1, "Huge (>3000 comments)")    # Batch size 1 for massive videos

    print(f"Created {len(batches)} total batches.")

    batch_queue = queue.Queue()
    for b in batches:
        batch_queue.put(b)

    # Initialize Writer
    fieldnames = ['Video Link', 'Search Queries', 'Title', 'Comment Count', 'Repetitive Content', 'Exact Examples']
    writer = ResultWriter(output_csv, fieldnames)

    # Start Threads (One per Key)
    threads = []
    print(f"Starting {len(api_keys)} worker threads...")
    for i, key in enumerate(api_keys):
        t = threading.Thread(target=worker_thread, args=(key, batch_queue, writer, i+1))
        t.start()
        threads.append(t)
        time.sleep(1.0) # Increase stagger to reduce initial burst

    # Wait for completion
    batch_queue.join()
    print("All batches processed.")
    
    # Wait for threads to finish (they exit when queue is empty)
    for t in threads:
        t.join()

    print(f"\nAnalysis complete! Report saved to {output_csv}")

if __name__ == "__main__":
    main()
