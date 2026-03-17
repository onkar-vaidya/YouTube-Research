import csv
import json
from urllib.parse import urlparse, parse_qs

INPUT_CSV = "archive/scraped_videos_fast_comments_old_homedecor.csv"
OUTPUT_JSON = "homedecor_comments_grouped.json"

def extract_video_id(url):
    """Extracts video ID from a YouTube URL."""
    try:
        url = str(url).strip()
        if "v=" in url:
            return parse_qs(urlparse(url).query)['v'][0]
        elif "youtu.be" in url:
            return url.split("/")[-1].split("?")[0]
        elif "shorts" in url:
            return url.split("/")[-1].split("?")[0]
    except:
        return None
    return None

def parse_comments(comments_text):
    """Parse the comments field which contains all comments for a video."""
    if not comments_text or not isinstance(comments_text, str):
        return []
    
    # The comments appear to be separated by newlines
    # Each comment ends with (likes: N)
    comments = []
    lines = comments_text.split('\n')
    
    for line in lines:
        line = line.strip()
        if line and not line.startswith('[') and line != '[]':
            # Extract just the text, remove the (likes: N) part
            if '(likes:' in line:
                comment_text = line.split('(likes:')[0].strip()
            else:
                comment_text = line.strip()
            
            if comment_text:
                comments.append(comment_text)
    
    return comments

def main():
    print(f"Reading {INPUT_CSV}...")
    
    # Dictionary to store video_id -> comments mapping
    video_data = {}
    
    with open(INPUT_CSV, 'r', encoding='utf-8', errors='replace') as f:
        reader = csv.DictReader(f)
        
        row_count = 0
        for row in reader:
            row_count += 1
            if row_count % 100000 == 0:
                print(f"Processed {row_count} rows, found {len(video_data)} unique videos...")
            
            video_link = row.get('Video Link', '')
            video_id = extract_video_id(video_link)
            
            if not video_id:
                continue
            
            # Initialize video data if first time seeing this video
            if video_id not in video_data:
                video_data[video_id] = {
                    'video_id': video_id,
                    'video_link': video_link,
                    'title': row.get('Title', ''),
                    'search_query': row.get('Search Query', ''),
                    'comments': []
                }
            
            # Parse and add comments from this row
            comments_text = row.get('Comments', '')
            parsed_comments = parse_comments(comments_text)
            video_data[video_id]['comments'].extend(parsed_comments)
    
    print(f"\nTotal rows processed: {row_count}")
    print(f"Total unique videos: {len(video_data)}")
    
    # Convert to list and calculate stats
    result = list(video_data.values())
    
    total_comments = sum(len(v['comments']) for v in result)
    print(f"Total comments: {total_comments}")
    
    # Sort by number of comments (descending)
    result.sort(key=lambda x: len(x['comments']), reverse=True)
    
    print(f"\nTop 5 videos by comment count:")
    for video in result[:5]:
        print(f"  {video['title'][:60]}: {len(video['comments'])} comments")
    
    # Write to JSON
    print(f"\nWriting to {OUTPUT_JSON}...")
    with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    
    print("Done!")

if __name__ == "__main__":
    main()
