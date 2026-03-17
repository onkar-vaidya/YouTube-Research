#!/usr/bin/env python3
"""
Filter Emma videos from the unfiltered dataset.
Extracts only videos with "emma" in the title.
"""

import pandas as pd

# Read the unfiltered CSV
input_file = 'emma_mattress_videos_2026-02-04_16-33-45.csv'
output_file = 'emma_videos_filtered.csv'

print(f"Reading {input_file}...")
df = pd.read_csv(input_file)
print(f"Total videos: {len(df)}")

# Filter for videos with "emma" in the title (case-insensitive)
emma_videos = df[df['Video Title'].str.contains('emma', case=False, na=False)]

print(f"\nVideos with 'emma' in title: {len(emma_videos)}")
print(f"Videos filtered out: {len(df) - len(emma_videos)}")

# Sort by views (descending)
emma_videos = emma_videos.sort_values('Views', ascending=False)

# Save to CSV
emma_videos.to_csv(output_file, index=False)

print(f"\n✅ Saved {len(emma_videos)} Emma videos to: {output_file}")

# Show breakdown
mattress_count = emma_videos['Video Title'].str.contains('emma mattress', case=False, na=False).sum()
print(f"\nBreakdown:")
print(f"  - Videos with 'emma mattress': {mattress_count}")
print(f"  - Other Emma videos: {len(emma_videos) - mattress_count}")

# Show top 10
print(f"\nTop 10 most viewed Emma videos:")
for idx, row in emma_videos.head(10).iterrows():
    title = row['Video Title'][:60]
    print(f"  {row['Views']:>10,} - {title}")
