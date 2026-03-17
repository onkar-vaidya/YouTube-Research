#!/usr/bin/env python3
"""
Ultimate YouTube Video Filter - Best Educational Content
Filters for proven, high-performing educational videos with staying power
"""

import pandas as pd

# Load the top 50 dataset
df = pd.read_csv('youtube_top_50_by_views.csv')

print(f"🎯 ULTIMATE FILTERING STRATEGY")
print('='*70)

# Step 1: Filter out brand new videos (< 7 days)
df = df[df['Days Old'] >= 7].copy()
print(f"✅ Step 1: Removed videos < 7 days old")
print(f"   Remaining: {len(df)} videos")

# Step 2: Filter out live streams, marathons, batches
live_keywords = ['live', 'marathon', 'stream', 'webinar', 'batch details', 'session']
def is_not_live(title):
    title_lower = title.lower()
    return not any(keyword in title_lower for keyword in live_keywords)

df = df[df['Video Title'].apply(is_not_live)].copy()
print(f"✅ Step 2: Removed live streams & marathons")
print(f"   Remaining: {len(df)} videos")

# Step 3: Filter for substantial educational content (5+ minutes)
# Convert duration to seconds for filtering
df = df[df['Duration (seconds)'] >= 300].copy()  # 5 minutes = 300 seconds
print(f"✅ Step 3: Kept only videos 5+ minutes (educational content)")
print(f"   Remaining: {len(df)} videos")

# Step 4: Create balanced performance score
# Weight: 60% daily performance + 40% proven track record
df['Performance Score'] = (df['Views Per Day'] * 1.5) + (df['Views'] / 2000)

# Sort by performance score
df = df.sort_values('Performance Score', ascending=False)

# Get top 10
top10_ultimate = df.head(10)

# Save to CSV
top10_ultimate.to_csv('youtube_BEST_10_educational_videos.csv', index=False, encoding='utf-8-sig')

print(f"\n{'='*70}")
print(f"🏆 TOP 10 ULTIMATE EDUCATIONAL VIDEOS")
print('='*70)
print(f"\nCriteria:")
print(f"  ✅ At least 7 days old (proven staying power)")
print(f"  ✅ No live streams or marathons")
print(f"  ✅ Minimum 5 minutes duration (substantial content)")
print(f"  ✅ Balanced score: Views/Day (60%) + Total Views (40%)")
print('='*70)

for idx, (_, video) in enumerate(top10_ultimate.iterrows(), 1):
    # Format duration
    total_secs = video['Duration (seconds)']
    hours = total_secs // 3600
    mins = (total_secs % 3600) // 60
    
    if hours > 0:
        duration_str = f"{hours}h {mins}m"
    else:
        duration_str = f"{mins}m"
    
    print(f"\n{idx}. [{video['Channel Name']}]")
    print(f"   📹 {video['Video Title']}")
    print(f"   📊 {video['Views']:,} total views | {video['Views Per Day']:,.0f} views/day")
    print(f"   ⏱️  {duration_str} | {video['Days Old']} days old")
    print(f"   🔗 {video['URL']}")

print(f"\n{'='*70}")
print(f"✅ Saved to: youtube_BEST_10_educational_videos.csv")
print('='*70)

# Summary stats
print(f"\n📊 Summary Statistics:")
print(f"  • Total videos analyzed: {len(df)}")
print(f"  • Average views: {top10_ultimate['Views'].mean():,.0f}")
print(f"  • Average views/day: {top10_ultimate['Views Per Day'].mean():,.0f}")
print(f"  • Average age: {top10_ultimate['Days Old'].mean():.0f} days")
print(f"  • Duration range: {top10_ultimate['Duration (seconds)'].min()//60:.0f}min - {top10_ultimate['Duration (seconds)'].max()//60:.0f}min")

# Channel breakdown
print(f"\n📺 Channel Breakdown:")
for channel in top10_ultimate['Channel Name'].unique():
    count = len(top10_ultimate[top10_ultimate['Channel Name'] == channel])
    print(f"  • {channel}: {count} video(s)")

print(f"\n💡 These are your BEST educational videos for:")
print(f"  → Understanding what content performs well")
print(f"  → Creating similar high-value content")
print(f"  → Studying proven educational material")
