import os

INPUT_FILE = "video_ids.txt"
TRANSCRIPT_DIR = "Excel All Videos Transcript"

def cleanup():
    # 1. Read the list of IDs to keep
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found!")
        return

    keep_ids = set()
    with open(INPUT_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("Video ID"):
                continue
            # Assume strict 11-char ID
            if len(line) == 11:
                keep_ids.add(line)

    print(f"Found {len(keep_ids)} video IDs to keep.")

    # 2. Iterate through directory and delete unwanted files
    if not os.path.exists(TRANSCRIPT_DIR):
        print(f"Directory {TRANSCRIPT_DIR} not found!")
        return

    files = os.listdir(TRANSCRIPT_DIR)
    deleted_count = 0
    kept_count = 0

    for filename in files:
        if not filename.endswith(".txt"):
            continue
        
        # Get ID from filename (remove .txt)
        vid_id = os.path.splitext(filename)[0]
        
        file_path = os.path.join(TRANSCRIPT_DIR, filename)

        if vid_id in keep_ids:
            kept_count += 1
            # print(f"Keeping: {filename}")
        else:
            try:
                os.remove(file_path)
                deleted_count += 1
                # print(f"Deleted: {filename}")
            except Exception as e:
                print(f"Error deleting {filename}: {e}")

    print("-" * 30)
    print(f"Cleanup Complete.")
    print(f"Kept: {kept_count}")
    print(f"Deleted: {deleted_count}")

if __name__ == "__main__":
    cleanup()
