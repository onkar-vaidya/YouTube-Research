import csv
import json
import os
import sys

# Constants
JSONL_INPUT = "comments_output.jsonl"
CSV_INPUT_METADATA = "New research - Home docor videos.csv"
CSV_OUTPUT = "scraped_videos_fast_comments.csv" # The target file to convert TO

def extract_video_id(url):
    try:
        if "v=" in url:
            from urllib.parse import urlparse, parse_qs
            return parse_qs(urlparse(url).query)['v'][0]
        elif "youtu.be" in url:
            return url.split("/")[-1]
        elif "shorts" in url:
            return url.split("/")[-1]
    except:
        return None
    return None

def main():
    print(f"Reading comments from {JSONL_INPUT}...")
    
    # 1. Load comments and aggregate by video_id
    video_comments = {} # { video_id: [comment_text1, comment_text2, ...] }
    video_comment_counts = {} # { video_id: count }

    if not os.path.exists(JSONL_INPUT):
        print(f"Error: {JSONL_INPUT} not found.")
        return

    try:
        with open(JSONL_INPUT, 'r', encoding='utf-8') as f:
            for line in f:
                if not line.strip(): continue
                try:
                    data = json.loads(line)
                    vid = data.get("video_id")
                    text = data.get("text", "").replace('\n', ' ').replace('\r', ' ')
                    likes = data.get("like_count", 0)
                    
                    if vid:
                        if vid not in video_comments:
                            video_comments[vid] = []
                            video_comment_counts[vid] = 0
                        
                        # Format: "Comment text (likes: N)"
                        formatted_comment = f"{text} (likes: {likes})"
                        video_comments[vid].append(formatted_comment)
                        video_comment_counts[vid] += 1
                        
                except Exception as e:
                    continue
    except Exception as e:
        print(f"Error reading JSONL: {e}")
        return

    print(f"Loaded comments for {len(video_comments)} videos.")

    # 2. Read Metadata from original CSV to map Video ID -> Metadata (Query, URL, etc.)
    # We need to map VideoID to (Search Query, Video Link, Title(placeholder?), Keywords(placeholder?))
    # The original CSV has: Search Query, Rank, Title, Channel, Views, Video Link, Duration
    
    print(f"Reading metadata from {CSV_INPUT_METADATA}...")
    
    video_metadata = {} # { video_id: { 'query': ..., 'url': ..., 'title': ... } }
    
    try:
        with open(CSV_INPUT_METADATA, 'r', encoding='utf-8', errors='replace') as f:
            reader = csv.reader(f)
            # No header check in code provided previously, assuming standard structure from turn 1 check
            # Row 0: Search Query
            # Row 2: Title
            # Row 5: Video Link
            
            for row in reader:
                if len(row) > 5:
                    query = row[0].strip()
                    title = row[2].strip()
                    url = row[5].strip()
                    vid = extract_video_id(url)
                    
                    if vid and vid in video_comments:
                        # We only care about videos we have comments for
                        # If a video appears multiple times (different queries), we might overwrite
                        # or we can store a list. The previous script wrote a row PER query.
                        # Let's handle list of queries if needed, but for simplicity, let's just store the first one or valid one
                        
                        if vid not in video_metadata:
                            video_metadata[vid] = []
                        
                        video_metadata[vid].append({
                            'query': query,
                            'url': url,
                            'title': title
                        })
    except Exception as e:
        print(f"Error reading metadata CSV: {e}")
        return

    # 3. Write to Output CSV
    # Schema: Search Query, Video Link, Title, Keywords, Comment Count, Comments
    # Note: 'Keywords' are not in the input CSV (it was fetched by yt-dlp in the old script).
    # Since we didn't fetch keywords in the new async script (only comments), we will leave Keywords empty or "N/A".
    
    # We will APPEND to the existing file or validly overwrite if requested? 
    # The user said "convert these new comments like this @[file]". 
    # Implicitly, they probably want the result IN that file or a new file merging them.
    # To be safe, I will write to a NEW file "scraped_videos_fast_comments_merged.csv" first
    # effectively converting the JSONL to the CSV format.
    
    OUTPUT_FILE = "scraped_videos_fast_comments_converted.csv"
    
    print(f"Writing to {OUTPUT_FILE}...")
    
    CHARACTER_LIMIT_PER_CELL = 5000
    
    with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        header = ['Search Query', 'Video Link', 'Title', 'Keywords', 'Comment Count', 'Comments']
        writer.writerow(header)
        
        count = 0
        for vid, meta_list in video_metadata.items():
            comments_list = video_comments.get(vid, [])
            full_text = "\n".join(comments_list)
            comment_count = video_comment_counts.get(vid, 0)
            
            # Split comments into chunks if exceeding limit
            chunks = []
            if full_text:
                for i in range(0, len(full_text), CHARACTER_LIMIT_PER_CELL):
                    chunks.append(full_text[i:i + CHARACTER_LIMIT_PER_CELL])
            
            # For each query associated with this video (since the same video might appear for multiple queries)
            for meta in meta_list:
                row = [
                    meta['query'],
                    meta['url'],
                    meta['title'],
                    "", # Keywords (Not fetched)
                    str(comment_count)
                ]
                row.extend(chunks)
                writer.writerow(row)
                count += 1
                
    print(f"Successfully converted data for {len(video_metadata)} videos into {count} rows in {OUTPUT_FILE}.")

if __name__ == "__main__":
    main()
