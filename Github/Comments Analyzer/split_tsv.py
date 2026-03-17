import csv
import os
from collections import defaultdict

INPUT_FILE = "video_data_with_keywords.tsv"
OUTPUT_FILE_1 = "video_data_part1.tsv"
OUTPUT_FILE_2 = "video_data_part2.tsv"

def split_tsv():
    print(f"Reading {INPUT_FILE}...")
    
    # Store rows by video link to keep them together
    video_rows = defaultdict(list)
    header = None
    
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8', errors='replace') as f:
            reader = csv.reader(f, delimiter='\t')
            try:
                header = next(reader)
            except StopIteration:
                print("Error: File is empty.")
                return

            for row in reader:
                if len(row) >= 2:
                    link = row[1] # Video Link is the second column
                    video_rows[link].append(row)
    except Exception as e:
        print(f"Error reading file: {e}")
        return

    unique_links = list(video_rows.keys())
    total_videos = len(unique_links)
    print(f"Found {total_videos} unique videos.")
    
    # Split videos into two halves
    mid_point = total_videos // 2
    links_part1 = unique_links[:mid_point]
    links_part2 = unique_links[mid_point:]
    
    print(f"Splitting into Part 1 ({len(links_part1)} videos) and Part 2 ({len(links_part2)} videos).")
    
    # Write Part 1
    with open(OUTPUT_FILE_1, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, delimiter='\t')
        writer.writerow(header)
        for link in links_part1:
            writer.writerows(video_rows[link])
    print(f"Created {OUTPUT_FILE_1}")

    # Write Part 2
    with open(OUTPUT_FILE_2, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, delimiter='\t')
        writer.writerow(header)
        for link in links_part2:
            writer.writerows(video_rows[link])
    print(f"Created {OUTPUT_FILE_2}")

if __name__ == "__main__":
    split_tsv()
