import os

def validate_and_cleanup():
    transcript_dir = "Excel All Videos Transcript"
    audio_dir = "audio_downloads"
    video_list_file = "video_ids.txt"

    # 1. Read all expected IDs
    expected_ids = set()
    with open(video_list_file, "r") as f:
        for line in f:
            vid = line.strip()
            if len(vid) == 11 and not vid.startswith("Video ID"):
                expected_ids.add(vid)
    
    print(f"Total expected videos: {len(expected_ids)}")

    # 2. Check transcripts
    existing_transcripts = set()
    empty_transcripts = []
    
    files = os.listdir(transcript_dir)
    for f in files:
        if f.endswith(".txt"):
            vid = f[:-4]
            existing_transcripts.add(vid)
            
            full_path = os.path.join(transcript_dir, f)
            if os.path.getsize(full_path) == 0:
                empty_transcripts.append(vid)

    missing_ids = expected_ids - existing_transcripts
    extra_ids = existing_transcripts - expected_ids # Just in case

    print(f"Found transcripts: {len(existing_transcripts)}")
    
    # Report Issues
    valid = True
    if missing_ids:
        print(f"ERROR: Missing {len(missing_ids)} transcripts:")
        for vid in missing_ids:
            print(f"  - {vid}")
        valid = False
    
    if empty_transcripts:
        print(f"ERROR: Found {len(empty_transcripts)} empty transcript files:")
        for vid in empty_transcripts:
            print(f"  - {vid}")
        valid = False

    if not valid:
        print("\nValidation FAILED. Audio files will NOT be deleted.")
        return

    print("\nValidation PASSED! All transcripts are present and non-empty.")
    
    # 3. Cleanup Audio
    print(f"Deleting audio files in {audio_dir}...")
    if os.path.exists(audio_dir):
        deleted_count = 0
        for f in os.listdir(audio_dir):
            if f.endswith(".m4a") or f.endswith(".part") or f.endswith(".ytdl"):
                os.remove(os.path.join(audio_dir, f))
                deleted_count += 1
        print(f"Deleted {deleted_count} audio files.")
    else:
        print("Audio directory not found (already deleted?).")

if __name__ == "__main__":
    validate_and_cleanup()
