
import csv
import sys

# Increase CSV field size limit
csv.field_size_limit(sys.maxsize)

def normalize_url(url):
    """Normalize URL to basics for comparison"""
    if 'v=' in url:
        return url.split('v=')[1].split('&')[0]
    if 'shorts/' in url:
        return url.split('shorts/')[1].split('?')[0]
    return url

def check_progress():
    input_file = "scraped_videos_fast.csv"
    comments_file = "scraped_videos_fast_comments.csv"
    
    # 1. Get all target URLs from input
    target_video_ids = set()
    total_input_rows = 0
    
    print(f"Reading input inputs from {input_file}...")
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) >= 6:
                    url = row[5]
                    vid_id = normalize_url(url)
                    target_video_ids.add(vid_id)
                    total_input_rows += 1
    except Exception as e:
        print(f"Error reading input file: {e}")
        return

    print(f"Found {len(target_video_ids)} unique videos to check.")

    # 2. Get processed URLs from comments file
    processed_video_ids = set()
    print(f"Reading processed videos from {comments_file}...")
    
    try:
        # We can't easily parse the whole huge CSV with standard CSV reader if it has complex multiline fields 
        # that might be malformed, but let's try reading it line by line or using a robust method.
        # Since we just need to check existence of the ID/URL which is usually early in the line.
        # Actually, let's try standard CSV reader first, it handles quoted newlines.
        
        with open(comments_file, 'r', encoding='utf-8', errors='replace') as f:
            reader = csv.reader(f)
            header = next(reader, None)
            
            # The header is: Search Query, Video Link, Title, Keywords, Comment Count, Comments
            # Video Link is index 1
            
            for i, row in enumerate(reader):
                if row and len(row) > 1:
                    url = row[1]
                    # Simple check if it looks like a url
                    if 'youtube.com' in url or 'youtu.be' in url:
                        vid_id = normalize_url(url)
                        processed_video_ids.add(vid_id)
                
                if i % 100000 == 0 and i > 0:
                    print(f"Scanned {i} rows...", end='\r')
                    
    except Exception as e:
        print(f"\nError reading comments file: {e}") 
        # Fallback: simple text search if CSV parsing fails due to limits or formatting
        pass

    print(f"\nFound {len(processed_video_ids)} processed videos in comments file.")
    
    # 3. Compare
    missing = target_video_ids - processed_video_ids
    found = target_video_ids.intersection(processed_video_ids)
    
    print(f"\nAnalysis:")
    print(f"Total Videos in Input: {len(target_video_ids)}")
    print(f"Videos Found in Comments File: {len(found)}")
    print(f"Videos Missing: {len(missing)}")
    
    if len(missing) > 0 and len(missing) < 20:
        print("\nMissing Video IDs:")
        for m in missing:
            print(m)

if __name__ == "__main__":
    check_progress()
