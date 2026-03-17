#!/usr/bin/env python3
"""
Merge all Emma Mattress video CSV files into one unique dataset.
Removes duplicates based on video URL.
"""

import pandas as pd
import glob
from datetime import datetime

# Find all emma mattress video CSV files
csv_files = glob.glob('emma_mattress_videos_*.csv')

print(f"Found {len(csv_files)} CSV files:")
for f in csv_files:
    print(f"  - {f}")

# Load and combine all CSVs
all_videos = []
for csv_file in csv_files:
    try:
        df = pd.read_csv(csv_file)
        print(f"\n{csv_file}: {len(df)} videos")
        all_videos.append(df)
    except Exception as e:
        print(f"Error reading {csv_file}: {e}")

# Combine all dataframes
if all_videos:
    combined_df = pd.concat(all_videos, ignore_index=True)
    print(f"\nTotal videos before deduplication: {len(combined_df)}")
    
    # Remove duplicates based on Video Link
    unique_df = combined_df.drop_duplicates(subset=['Video Link'], keep='first')
    print(f"Unique videos after deduplication: {len(unique_df)}")
    print(f"Duplicates removed: {len(combined_df) - len(unique_df)}")
    
    # Sort by views (descending)
    unique_df = unique_df.sort_values('Views', ascending=False)
    
    # Save to new CSV
    output_file = 'emma_mattress_all_unique_videos.csv'
    unique_df.to_csv(output_file, index=False)
    
    print(f"\n✅ Saved {len(unique_df)} unique videos to: {output_file}")
    
    # Show some stats
    print(f"\nTop 10 most viewed videos:")
    for idx, row in unique_df.head(10).iterrows():
        print(f"  {row['Views']:>10,} - {row['Video Title'][:60]}")
else:
    print("No CSV files found!")
