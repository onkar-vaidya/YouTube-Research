#!/usr/bin/env python3
"""
Download YouTube transcripts using the youtube-transcript-api library.
This is more reliable than browser scraping since it uses YouTube's official API.
"""

import os
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound, VideoUnavailable

INPUT_FILE = "missing_transcripts_ids.txt"
OUTPUT_DIR = "Excel All Videos Transcript"

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

def download_transcript(video_id):
    """Download transcript for a single video"""
    output_path = f"{OUTPUT_DIR}/{video_id}.txt"
    
    # Skip if already exists
    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
        print(f"[SKIP] Already downloaded: {video_id}")
        return True
    
    try:
        # Create API instance and get transcripts list
        api = YouTubeTranscriptApi()
        transcript_list = api.list(video_id)
        
        # Try to find English or Hindi transcript
        transcript = None
        for t in transcript_list:
            if t.language_code in ['en', 'hi']:
                transcript = t
                break
        
        if not transcript:
            # Just take the first available
            transcripts = list(transcript_list)
            transcript = transcripts[0] if transcripts else None
        
        if not transcript:
            print(f"[FAIL] {video_id} - No transcript available")
            return False
        
        # Fetch the actual transcript data - returns a FetchedTranscriptSnippet
        fetched = transcript.fetch()
        
        # Access the data property which contains the list of segments
        transcript_data = fetched.data if hasattr(fetched, 'data') else fetched
        
        # Format: timestamp text
        lines = []
        for entry in transcript_data:
            # Convert seconds to timestamp format (MM:SS or HH:MM:SS)
            seconds = int(entry['start'])
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            secs = seconds % 60
            
            if hours > 0:
                timestamp = f"{hours:02d}:{minutes:02d}:{secs:02d}"
            else:
                timestamp = f"{minutes:02d}:{secs:02d}"
            
            text = entry['text'].strip()
            lines.append(f"{timestamp} {text}")
        
        # Save to file
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        
        print(f"[SUCCESS] {video_id} - {len(lines)} lines ({transcript.language_code})")
        return True
        
    except TranscriptsDisabled:
        print(f"[FAIL] {video_id} - Transcripts disabled")
        return False
    except NoTranscriptFound:
        print(f"[FAIL] {video_id} - No transcript available")
        return False
    except VideoUnavailable:
        print(f"[FAIL] {video_id} - Video unavailable")
        return False
    except Exception as e:
        print(f"[ERROR] {video_id} - {e}")
        return False




def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found!")
        return
    
    # Read video IDs
    video_ids = []
    with open(INPUT_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                # Extract ID if it's a URL
                if "v=" in line:
                    line = line.split("v=")[1].split("&")[0]
                elif "youtu.be/" in line:
                    line = line.split("youtu.be/")[1].split("?")[0]
                video_ids.append(line)
    
    print(f"Starting transcript download for {len(video_ids)} videos...\n")
    
    success_count = 0
    failed = []
    
    for i, vid in enumerate(video_ids, 1):
        print(f"[{i}/{len(video_ids)}] ", end="")
        if download_transcript(vid):
            success_count += 1
        else:
            failed.append(vid)
    
    print(f"\n{'='*50}")
    print(f"Download Complete")
    print(f"Success: {success_count}/{len(video_ids)}")
    
    if failed:
        print(f"\nFailed IDs ({len(failed)}):")
        for vid in failed:
            print(f"  - {vid}")

if __name__ == "__main__":
    main()
