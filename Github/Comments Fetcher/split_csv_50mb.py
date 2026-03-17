import csv
import os
import sys

INPUT_FILE = "scraped_videos_fast_comments_converted.csv"
OUTPUT_FILE = "scraped_videos_fast_comments_top_50MB.csv"
MAX_SIZE_BYTES = 50 * 1024 * 1024 # 50 MB

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found.")
        return

    print(f"Reading {INPUT_FILE}...")
    
    current_size = 0
    row_count = 0
    
    with open(INPUT_FILE, 'r', encoding='utf-8', errors='replace') as infile, \
         open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as outfile:
        
        reader = csv.reader(infile)
        writer = csv.writer(outfile)
        
        try:
            header = next(reader)
            writer.writerow(header)
            
            # Estimate header size
            # We can just check file size, but flushed file size is accurate.
            outfile.flush()
            current_size = os.path.getsize(OUTPUT_FILE)
            
            for row in reader:
                # We need to write to buffer to know exact size or estimate.
                # CSV writer formatting adds quotes/commas, so estimating is tricky.
                # Best way: Check file size periodically or aggressively flush? 
                # Flushing every row is slow.
                # Let's estimate:
                # Calculate size of row in string format roughly matches CSV line.
                
                # Check current size every 100 rows to avoid too much IO
                if row_count % 100 == 0:
                    outfile.flush()
                    if os.path.getsize(OUTPUT_FILE) >= MAX_SIZE_BYTES:
                        break
                
                writer.writerow(row)
                row_count += 1
                
        except StopIteration:
            pass
            
    print(f"Finished. Created {OUTPUT_FILE} with {row_count} rows.")
    final_size = os.path.getsize(OUTPUT_FILE)
    print(f"Final Size: {final_size / (1024*1024):.2f} MB")

if __name__ == "__main__":
    main()
