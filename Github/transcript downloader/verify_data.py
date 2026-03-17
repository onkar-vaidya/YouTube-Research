import os

FAILED_FILE = "failed_video_ids.txt"
VIDEO_IDS_FILE = "video_ids.txt"
TRANSCRIPT_DIR = "Excel All Videos Transcript"

def read_ids(filepath):
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        return set()
    with open(filepath, "r") as f:
        # Filter out header and empty lines
        return {line.strip() for line in f if line.strip() and not line.startswith("Video ID")}

def get_transcript_ids(directory):
    if not os.path.exists(directory):
        print(f"Directory not found: {directory}")
        return set()
    return {f.replace(".txt", "") for f in os.listdir(directory) if f.endswith(".txt")}

def main():
    print("--- Data Verification Report ---\n")

    # 1. Load Data
    failed_ids = read_ids(FAILED_FILE)
    video_ids = read_ids(VIDEO_IDS_FILE)
    transcript_ids = get_transcript_ids(TRANSCRIPT_DIR)

    print(f"Count in {FAILED_FILE}: {len(failed_ids)}")
    print(f"Count in {VIDEO_IDS_FILE}: {len(video_ids)}")
    print(f"Count in '{TRANSCRIPT_DIR}': {len(transcript_ids)}")
    
    # 2. Check for Overlaps (Failed vs Transcripts)
    # Ideally, this should be 0. If a 'failed' ID has a transcript, it's not actually failed.
    failed_but_downloaded = failed_ids.intersection(transcript_ids)
    print(f"\n[Check 1] Failed IDs that actually have transcripts: {len(failed_but_downloaded)}")
    if failed_but_downloaded:
        print(f"  -> These {len(failed_but_downloaded)} IDs are marked as failed but we HAVE their transcripts.")
        # Optional: Print first 5
        print(f"  -> Examples: {list(failed_but_downloaded)[:5]}")

    # 3. Check for Missing Transcripts (Video IDs vs Transcripts)
    # IDs in video_ids.txt that DO NOT have a transcript.
    # Since video_ids.txt was supposedly cleaned, this should be low/zero, 
    # UNLESS video_ids.txt contains IDs we haven't processed yet (which shouldn't be the case if we finished).
    missing_transcripts = video_ids.difference(transcript_ids)
    print(f"\n[Check 2] IDs in {VIDEO_IDS_FILE} missing transcripts: {len(missing_transcripts)}")
    if missing_transcripts:
        print(f"  -> These {len(missing_transcripts)} IDs are in the main list but have NO transcript.")
        print(f"  -> Examples: {list(missing_transcripts)[:5]}")

    # 4. Check for Extra Transcripts
    # Transcripts we have that are NOT in video_ids.txt (and not in failed).
    # These are likely from previous runs or the split file.
    extra_transcripts = transcript_ids.difference(video_ids)
    print(f"\n[Check 3] Transcripts NOT in {VIDEO_IDS_FILE}: {len(extra_transcripts)}")
    
    # Check if these extras are in the failed list (which would be weird, covered in Check 1)
    extra_in_failed = extra_transcripts.intersection(failed_ids)
    print(f"  -> Of these extras, {len(extra_in_failed)} are in the failed list.")
    
    pure_extras = extra_transcripts.difference(failed_ids)
    print(f"  -> Pure extras (not in video_ids.txt AND not in failed list): {len(pure_extras)}")

    # 5. Total Unique Coverage
    all_known_ids = failed_ids.union(video_ids).union(transcript_ids)
    print(f"\n[Summary] Total unique IDs tracked across all sources: {len(all_known_ids)}")

if __name__ == "__main__":
    main()
