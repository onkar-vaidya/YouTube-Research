import json
import os
import math

INPUT_FILE = "sleep_comments_grouped.json"
OUTPUT_DIR = "batches"
BATCH_SIZE = 5

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Input file {INPUT_FILE} not found.")
        return

    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print(f"Created directory {OUTPUT_DIR}")

    print(f"Reading {INPUT_FILE}...")
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    total_videos = len(data)
    print(f"Found {total_videos} videos.")

    # Calculate weight (total text length) for each video
    # Store as (weight, video_obj)
    video_weights = []
    for vid_obj in data:
        weight = sum(len(c) for c in vid_obj.get("comments", []))
        video_weights.append((weight, vid_obj))
    
    # Sort by weight descending for greedy algorithm
    video_weights.sort(key=lambda x: x[0], reverse=True)
    
    # Initialize 6 batches
    num_batches = 6
    batches = [{"weight": 0, "videos": []} for _ in range(num_batches)]
    
    # Greedy assignment: add heaviest video to lightest batch
    for weight, vid_obj in video_weights:
        min_batch = min(batches, key=lambda b: b["weight"])
        min_batch["videos"].append(vid_obj)
        min_batch["weight"] += weight

    print(f"Creating {num_batches} balanced batches...")
    
    for i, batch in enumerate(batches):
        batch_filename = os.path.join(OUTPUT_DIR, f"batch_{i+1}.json")
        with open(batch_filename, "w", encoding="utf-8") as f:
            json.dump(batch["videos"], f, indent=4, ensure_ascii=False)
            
        print(f"wrote {batch_filename} (videos: {len(batch['videos'])}, total_chars: {batch['weight']})")
        
    print("Done.")

if __name__ == "__main__":
    main()
