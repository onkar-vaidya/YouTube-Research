import csv
import json
import os
import subprocess
import time

INPUT_CSV = 'sleep_videos_top_200_candidates.csv'
OUTPUT_JSON = 'sleep_content_full.json'

def get_transcript_and_comments(video_link):
    # Use yt-dlp to dump json specifically for subtitles and comments
    # We use --io-text to capture stdout.
    # Note: yt-dlp JSON dump includes EVERYTHING. It might be huge.
    # Better to extracting specific fields or download to temp files.
    
    video_id = video_link.split('v=')[-1].split('&')[0]
    
    # 1. Fetch Comments (Max 20) and Subtitles
    # We will use subprocess to run yt-dlp and save to a temporary JSON file
    cmd = [
        'yt-dlp',
        '--write-comments',
        '--max-comments', '20',
        '--write-auto-sub',
        '--sub-lang', 'en',
        '--skip-download',
        '--print-json', # Output metadata to stdout
        video_link
    ]
    
    try:
        # We only want the JSON output. 
        # Note: yt-dlp might print multiple JSONs if playlist, but here it's single video.
        process = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        
        if process.returncode != 0:
            print(f"Error fetching {video_id}: {process.stderr[:200]}")
            return None
            
        data = json.loads(process.stdout)
        
        # Extract Comments
        comments = []
        if 'comments' in data:
            for c in data['comments']:
                comments.append({
                    'author': c.get('author'),
                    'text': c.get('text'),
                    'like_count': c.get('like_count', 0)
                })
        
        # Extract Transcript
        # yt-dlp with --print-json doesn't give the full subtitle text directly in JSON 
        # unless we parse the 'automatic_captions' or 'subtitles' field which contains URLs.
        # However, since we used --write-auto-sub, it saved a .vtt file to disk.
        # We need to find that file.
        # Filename format is typically default. We should have set a filename template.
        
        return {
            'comments': comments,
            'title': data.get('title'),
            'description': data.get('description'),
            'view_count': data.get('view_count'),
            'duration': data.get('duration')
        }
        
    except Exception as e:
        print(f"Exception for {video_id}: {e}")
        return None

# Improved approach: Use Python library or stricter file handling?
# Text files are safer for transcripts.

def fetch_content_v2():
    if not os.path.exists(INPUT_CSV):
        print(f"{INPUT_CSV} not found. Run ranking script first.")
        return

    videos = []
    with open(INPUT_CSV, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            videos.append(row)
    
    print(f"Fetching content for {len(videos)} videos...")
    
    final_data = []
    
    for i, video in enumerate(videos):
        vid_link = video.get('video_link')
        vid_id = video.get('video_id')
        if not vid_id and vid_link:
             vid_id = vid_link.split('v=')[-1].split('&')[0]
             
        print(f"Processing {i+1}/{len(videos)}: {vid_id}")
        
        # Download Subs and Comments to a temp file structure
        # We use a unique output template
        temp_base = f"temp_{vid_id}"
        
        cmd = [
            'yt-dlp',
            '--write-comments', '--max-comments', '20',
            '--write-auto-sub', '--sub-lang', 'en',
            '--skip-download',
            '--output', temp_base,
            vid_link
        ]
        
        subprocess.run(cmd, capture_output=True)
        
        # Read Comments (extracted to infojson if we used --write-info-json, but here strict comments?)
        # yt-dlp --write-comments typically puts comments in the info.json
        # Let's simple write-info-json
        
        cmd_info = [
            'yt-dlp',
            '--write-info-json',
            '--write-comments', '--max-comments', '20',
            '--write-auto-sub', '--sub-lang', 'en',
            '--skip-download',
            '--output', temp_base,
            vid_link
        ]
        subprocess.run(cmd_info, capture_output=True)
        
        # Load JSON
        json_path = f"{temp_base}.info.json"
        vtt_path = f"{temp_base}.en.vtt" # Auto-sub
        
        video_data = {
            'video_id': vid_id,
            'title': video.get('video_title'),
            'transcript': "",
            'comments': []
        }
        
        if os.path.exists(json_path):
            try:
                with open(json_path, 'r', encoding='utf-8') as jf:
                    info = json.load(jf)
                    # Comments
                    if 'comments' in info and info['comments']:
                        video_data['comments'] = [
                            {'text': c.get('text'), 'likes': c.get('like_count')} 
                            for c in info['comments'][:20]
                        ]
            except: pass
            os.remove(json_path) # Cleanup
            
        if os.path.exists(vtt_path):
            try:
                # Read VTT and clean it heavily
                with open(vtt_path, 'r', encoding='utf-8') as vf:
                    lines = vf.readlines()
                    # Simple cleaner: remove timestamps and WebVTT header
                    text_lines = []
                    seen = set()
                    for line in lines:
                        if '-->' in line or line.strip() == 'WEBVTT' or not line.strip():
                            continue
                        l = line.strip()
                        if l not in seen:
                            text_lines.append(l)
                            seen.add(l)
                    video_data['transcript'] = " ".join(text_lines)
            except: pass
            os.remove(vtt_path)
            
        final_data.append(video_data)
    
    with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
        json.dump({'videos': final_data}, f, indent=2)
    
    print(f"Saved rich data to {OUTPUT_JSON}")

if __name__ == "__main__":
    fetch_content_v2()
