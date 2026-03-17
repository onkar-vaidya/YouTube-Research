#!/usr/bin/env python3
import pandas as pd

# Read the CSV
df = pd.read_csv('youtube_top_videos.csv')

# Sort by Views Per Day instead of total views
df_sorted = df.sort_values(['Channel Name', 'Views Per Day'], ascending=[True, False])

# Get top 10 videos per channel by Views Per Day
top10_vpd = df_sorted.groupby('Channel Name').head(10).reset_index(drop=True)

# Re-sort for better readability (by channel and then by VPD descending)
top10_vpd = top10_vpd.sort_values(['Channel Name', 'Views Per Day'], ascending=[True, False])

# Save to new CSV
top10_vpd.to_csv('youtube_top_10_by_performance.csv', index=False, encoding='utf-8-sig')

print(f'✅ Created youtube_top_10_by_performance.csv with {len(top10_vpd)} videos')
print(f'\n📊 Top Performers (by Views Per Day):')
print('='*70)

for channel in top10_vpd['Channel Name'].unique():
    channel_data = top10_vpd[top10_vpd['Channel Name'] == channel]
    count = len(channel_data)
    top_vpd = channel_data.iloc[0]
    
    print(f'\n🔹 {channel}: {count} videos')
    print(f'  Top performer: {top_vpd["Views Per Day"]:,.0f} views/day')
    print(f'  "{top_vpd["Video Title"][:60]}..."' if len(top_vpd["Video Title"]) > 60 else f'  "{top_vpd["Video Title"]}"')
    print(f'  ({top_vpd["Views"]:,} total views in {top_vpd["Days Old"]} days)')
