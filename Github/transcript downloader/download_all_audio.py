import os
from download_audio import download_audio

INPUT_FILE = "video_ids.txt"
OUTPUT_DIR = "Excel All Videos Transcript"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found!")
        return

    # Read video IDs
    video_ids = []
    with open(INPUT_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("Video ID"):
                continue
            if len(line) == 11:
                video_ids.append(line)

    print(f"=" * 60)
    print(f"AUDIO DOWNLOADER - Processing {len(video_ids)} videos")
    print(f"=" * 60)
    
    # Filter out videos that already have transcripts
    videos_to_download = []
    for video_id in video_ids:
        transcript_path = f"{OUTPUT_DIR}/{video_id}.txt"
        if os.path.exists(transcript_path) and os.path.getsize(transcript_path) > 0:
            print(f"[SKIP] {video_id} - Already has transcript")
        else:
            videos_to_download.append(video_id)
    
    print(f"\n📥 Downloading audio for {len(videos_to_download)} videos")
    print("-" * 60)
    
    success = 0
    failed = []
    
    for i, video_id in enumerate(videos_to_download, 1):
        print(f"\n[{i}/{len(videos_to_download)}] {video_id}")
        audio_path = download_audio(video_id)
        
        if audio_path:
            success += 1
        else:
            failed.append(video_id)
    
    print(f"\n" + "=" * 60)
    print(f"✅ RESULTS: {success}/{len(videos_to_download)} audio files downloaded")
    print(f"=" * 60)
    
    if failed:
        print(f"\n❌ Failed downloads ({len(failed)}):")
        for vid in failed:
            print(f"  - {vid}")

if __name__ == "__main__":
    main()
