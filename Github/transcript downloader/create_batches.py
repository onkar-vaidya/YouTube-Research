import csv
import os

# Configuration
INPUT_FILE = "emma_1315_clean.csv"
BATCH_SIZES = [200, 400]  # First batch 200, second 400, last remainder
OUTPUT_DIRS = ["Windows_Portable_Scripts/Batch_200", "Windows_Portable_Scripts/Batch_400"]
REMAINDER_FILE = "emma_remainder_mac.csv"

def create_batches():
    # Read all videos
    videos = []
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for row in reader:
            videos.append(row)
    
    total_videos = len(videos)
    print(f"Total videos found: {total_videos}")
    
    current_idx = 0
    
    # Create batches
    for i, size in enumerate(BATCH_SIZES):
        batch_videos = videos[current_idx : current_idx + size]
        current_idx += size
        
        # Create directory
        output_dir = OUTPUT_DIRS[i]
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, "videos.csv")
        
        with open(output_file, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(batch_videos)
            
        print(f"Created batch {i+1} with {len(batch_videos)} videos in {output_file}")
        
    # Create remainder batch
    remainder_videos = videos[current_idx:]
    with open(REMAINDER_FILE, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(remainder_videos)
        
    print(f"Created remainder batch with {len(remainder_videos)} videos in {REMAINDER_FILE}")

if __name__ == "__main__":
    create_batches()
