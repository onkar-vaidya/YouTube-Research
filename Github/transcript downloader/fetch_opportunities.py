import asyncio
import os
import whisper
import warnings
import time
import ssl
import csv
from download_audio_robust import download_audio_robust as download_audio

# Fix SSL issue on Mac
ssl._create_default_https_context = ssl._create_unverified_context

# Filter warnings
warnings.filterwarnings("ignore")

INPUT_CSV = "sleep_content_opportunities.csv"
OUTPUT_DIR = "Sleep_Opportunities_Transcripts"
# Keep usage consistent: 3 parallel downloads, 1 serial transcription
DOWNLOAD_CONCURRENCY = 3
TRANSCRIBE_CONCURRENCY = 1
MODEL_SIZE = "base"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Global Whisper model (loaded once when needed)
whisper_model = None

def load_whisper_model():
    """Load Whisper model once and cache it"""
    global whisper_model
    if whisper_model is None:
        print(f"\n[WHISPER] Loading model '{MODEL_SIZE}'... (This might take a moment)")
        start = time.time()
        whisper_model = whisper.load_model(MODEL_SIZE)
        print(f"[WHISPER] Model loaded in {time.time() - start:.2f}s\n")
    return whisper_model

def transcribe_audio_file(audio_path, output_path, video_id):
    """Transcribe audio file using Whisper and save to output_path"""
    model = load_whisper_model()
    
    print(f"[WHISPER] Transcribing {video_id}...")
    start_time = time.time()
    
    try:
        result = model.transcribe(audio_path, task="translate")
        segments = result["segments"]
        
        # Write to file in format: "MM:SS Text"
        with open(output_path, "w", encoding="utf-8") as f:
            for segment in segments:
                start = segment['start']
                text = segment['text'].strip()
                
                # Format timestamp
                minutes = int(start // 60)
                seconds = int(start % 60)
                timestamp = f"{minutes}:{seconds:02d}"
                
                f.write(f"{timestamp} {text}\n")
        
        duration = time.time() - start_time
        print(f"[WHISPER] ✓ Transcribed {video_id} in {duration:.2f}s")
        return True
        
    except Exception as e:
        print(f"[WHISPER] ✗ Failed {video_id}: {e}")
        return False

async def main():
    if not os.path.exists(INPUT_CSV):
        print(f"Input file {INPUT_CSV} not found!")
        return

    # Extract video IDs from CSV
    video_ids = []
    print(f"Reading {INPUT_CSV}...")
    with open(INPUT_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            link = row.get("video_link", "")
            if "v=" in link:
                import re
                match = re.search(r'v=([a-zA-Z0-9_-]{11})', link)
                if match:
                    video_ids.append(match.group(1))
    
    # Deduplicate while preserving order
    video_ids = list(dict.fromkeys(video_ids))

    print(f"=" * 60)
    print(f"OPPORTUNITIES DOWNLOADER - Processing {len(video_ids)} videos")
    print(f"Input: {INPUT_CSV}")
    print(f"Output: {OUTPUT_DIR}/")
    print(f"=" * 60)

    # Ensure audio dir exists (created by robust script usually)
    os.makedirs("audio_downloads", exist_ok=True)
    
    # Concurrency control
    download_sem = asyncio.Semaphore(DOWNLOAD_CONCURRENCY)
    transcribe_sem = asyncio.Semaphore(TRANSCRIBE_CONCURRENCY)
    
    audio_success = 0
    audio_failed = []
    transcribed_count = 0
    
    async def process_video(video_id):
        nonlocal audio_success, transcribed_count
        
        # Check if transcript already exists
        transcript_path = f"{OUTPUT_DIR}/{video_id}.txt"
        if os.path.exists(transcript_path) and os.path.getsize(transcript_path) > 0:
            print(f"[SKIP] {video_id} - Transcript exists")
            return True

        # 1. Download (Concurrent)
        async with download_sem:
            success = await asyncio.to_thread(download_audio, video_id)
        
        if not success:
            print(f"[AUDIO] ✗ Download failed for {video_id}")
            audio_failed.append(video_id)
            return False
            
        audio_path = f"audio_downloads/{video_id}.m4a"
        
        # 2. Transcribe (Sequential-ish)
        async with transcribe_sem:
            if await asyncio.to_thread(transcribe_audio_file, audio_path, transcript_path, video_id):
                audio_success += 1
                transcribed_count += 1
                return True
            else:
                audio_failed.append(video_id)
                return False

    # Create tasks for all videos
    tasks = [process_video(vid) for vid in video_ids]
    
    # Run all tasks
    await asyncio.gather(*tasks)
    
    print(f"\n" + "=" * 60)
    print(f"✅ FINAL SUMMARY:")
    print(f"  Total Videos: {len(video_ids)}")
    print(f"  New Transcripts: {transcribed_count}")
    print(f"  Failed: {len(audio_failed)}")
    print(f"  Output Dir: {OUTPUT_DIR}")
    print(f"=" * 60)
    
    if audio_failed:
        print(f"\n❌ Failed video IDs:")
        for vid in audio_failed:
            print(f"  - {vid}")

if __name__ == "__main__":
    asyncio.run(main())
