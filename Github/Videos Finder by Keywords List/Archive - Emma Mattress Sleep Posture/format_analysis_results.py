import json
import os
import glob

# Configuration
INPUT_FILES = ['1.txt', '2.txt', '3.txt', '4.txt']
MASTER_DB = 'emma_unique_browser_videos_clean.json'
OUTPUT_FILE = 'formatted_analysis_results.json'

def load_json_file(filepath):
    """Safely load JSON from a file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            # Handle potential markdown code blocks if the user copy-pasted raw LLM output
            if content.startswith('```json'):
                content = content.replace('```json', '', 1)
            if content.endswith('```'):
                content = content.replace('```', '', 1)
            return json.loads(content)
    except Exception as e:
        print(f"❌ Error reading {filepath}: {e}")
        return []

def main():
    print("🚀 Starting formatting process...")
    
    # 1. Load Master Data (Video ID -> Title map)
    print(f"📖 Loading master data from {MASTER_DB}...")
    try:
        with open(MASTER_DB, 'r', encoding='utf-8') as f:
            master_data = json.load(f)
            # Create lookup dict: video_id -> title
            video_map = {item['video_id']: item.get('title', 'Unknown Title') for item in master_data}
    except FileNotFoundError:
        print(f"❌ Master DB {MASTER_DB} not found!")
        return

    all_formatted_videos = []
    total_input_count = 0

    # 2. Process each input file
    for input_file in INPUT_FILES:
        if not os.path.exists(input_file):
            print(f"⚠️  File {input_file} not found, skipping.")
            continue
            
        print(f"🔍 Processing {input_file}...")
        videos = load_json_file(input_file)
        
        if not videos:
            print(f"   ⚠️  No valid JSON data found in {input_file}")
            continue
            
        file_count = len(videos)
        total_input_count += file_count
        print(f"   Found {file_count} videos.")
        
        for video in videos:
            vid = video.get('id')
            if not vid:
                continue
                
            # Enrich data
            title = video_map.get(vid, "Title Not Found")
            url = f"https://www.youtube.com/watch?v={vid}"
            
            # Create new formatted object
            formatted_video = {
                'id': vid,
                'title': title,
                'url': url,
                'status': video.get('status', 'Unknown'),
                'evidence': video.get('evidence', ''),
                'score': video.get('score', 0)
            }
            all_formatted_videos.append(formatted_video)

    # 3. Save Output
    print("-" * 50)
    print(f"📊 Total matching videos found: {len(all_formatted_videos)}")
    
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(all_formatted_videos, f, indent=2, ensure_ascii=False)
        
    print(f"✅ Saved formatted results to: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
