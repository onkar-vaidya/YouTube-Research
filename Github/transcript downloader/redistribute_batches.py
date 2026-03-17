import json
import math
import os

BATCH_DIR = "/Users/onkar/Development/Python/Github/transcript downloader/Batches"
FILE_1 = os.path.join(BATCH_DIR, "batch_long_8.json")
FILE_2 = os.path.join(BATCH_DIR, "batch_long_9.json")
FILE_3 = os.path.join(BATCH_DIR, "batch_long_10.json") # New file

def load_json(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_json(filepath, data):
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def main():
    if not os.path.exists(FILE_1) or not os.path.exists(FILE_2):
        print("One or both input files do not exist.")
        return

    data1 = load_json(FILE_1)
    data2 = load_json(FILE_2)
    
    combined = data1 + data2
    total = len(combined)
    print(f"Total videos to redistribute: {total}")
    
    # Calculate chunk size for 3 batches
    # We want roughly equal distribution
    chunk_size = math.ceil(total / 3)
    
    batch1 = combined[:chunk_size]
    batch2 = combined[chunk_size:chunk_size*2]
    batch3 = combined[chunk_size*2:]
    
    print(f"Batch 8 size: {len(batch1)}")
    print(f"Batch 9 size: {len(batch2)}")
    print(f"Batch 10 size: {len(batch3)}")
    
    save_json(FILE_1, batch1)
    save_json(FILE_2, batch2)
    save_json(FILE_3, batch3)
    
    print("Redistribution complete.")

if __name__ == "__main__":
    main()
