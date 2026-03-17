
import pandas as pd
import json
import os
from datetime import datetime

INPUT_CSV = "sleep_company_consolidated_report.csv"
INPUT_METRICS = "video_metrics.json"
OUTPUT_TXT = "The_Sleep_Company_Mentions_Only_Report.txt"
OFFICIAL_CHANNEL_NAME = "The Sleep Company"

def main():
    print("🚀 Generating Mentions-Only Report (Excluding Official Channel)...")

    if not os.path.exists(INPUT_CSV):
        print(f"❌ Input CSV {INPUT_CSV} not found.")
        return
    
    # 1. Load Data
    df_all = pd.read_csv(INPUT_CSV)
    
    metrics_map = {}
    if os.path.exists(INPUT_METRICS):
        with open(INPUT_METRICS, "r") as f:
            metrics_map = json.load(f)

    def get_metric(url, key):
        vid = ""
        if isinstance(url, str):
            if "v=" in url: vid = url.split("v=")[1].split("&")[0]
            elif "/shorts/" in url: vid = url.split("/shorts/")[1].split("?")[0]
        return metrics_map.get(vid, {}).get(key, 0)
    
    # helper for channel name fix
    def get_channel_name(url, original_channel):
        vid = ""
        if isinstance(url, str):
            if "v=" in url: vid = url.split("v=")[1].split("&")[0]
            elif "/shorts/" in url: vid = url.split("/shorts/")[1].split("?")[0]
        
        api_channel = metrics_map.get(vid, {}).get('channel_title')
        if api_channel: return api_channel.strip()
        return str(original_channel).strip()

    # 2. Enrich & Fix Data
    print("📊 Enriching metrics & Fixing Channel Names...")
    df_all['Exact Views'] = df_all['Video URL'].apply(lambda x: get_metric(x, 'view_count'))
    df_all['Exact Likes'] = df_all['Video URL'].apply(lambda x: get_metric(x, 'like_count'))
    
    # CRITICAL: Fix "Unknown" channel names using API data
    df_all['Fixed Channel'] = df_all.apply(lambda row: get_channel_name(row['Video URL'], row['Channel']), axis=1)

    # 3. Filter: MENTIONS ONLY
    # Include: Ranking videos that are NOT from "The Sleep Company" official channel
    # We check the FIXED channel name.
    
    # Filter 1: Must be relevant (Top SC Type is OFFICIAL or OTHER_MENTION or SmartGrid in title)
    # But wait, if we exclude OFFICIAL, we only want OTHER_MENTION or SmartGrid from others.
    
    mask_relevant = (
        (df_all['Top SC Type'].isin(['OFFICIAL', 'OTHER_MENTION'])) | 
        (df_all['Video Title'].astype(str).str.contains(r'smart\s*grid', case=False, regex=True))
    )
    df_relevant = df_all[mask_relevant].copy()
    
    # Filter 2: EXCLUDE Official Channel
    # Check against standard name AND the specific user request ID implies the main channel
    # Since we only have names, we exclude "The Sleep Company" (case insensitive)
    
    df_mentions = df_relevant[~df_relevant['Fixed Channel'].str.lower().eq("the sleep company")].copy()
    
    # 4. Calculate Stats
    total_keywords = 10232
    mentions_keywords_count = df_mentions['Keyword'].nunique()
    unique_mention_videos = df_mentions['Video URL'].nunique()
    
    # Deduplicate for top videos
    df_unique_mentions = df_mentions.drop_duplicates(subset=['Video URL']).sort_values(by='Exact Views', ascending=False)

    # 4b. Pre-calculate Official Channel Views per Keyword (for comparison)
    # We need to go back to df_relevant (which includes official) to get this data
    df_official_only = df_relevant[df_relevant['Fixed Channel'].str.lower().eq("the sleep company")]
    official_views_map = df_official_only.groupby('Keyword')['Exact Views'].sum().to_dict()

    # 5. Best Keywords for Mentions (Where Influencers Rank High)
    df_best_keywords = df_mentions[df_mentions['Rank'] <= 3].sort_values(by='Exact Views', ascending=False).head(200)

    # 6. Generate Text Report
    with open(OUTPUT_TXT, "w", encoding='utf-8') as f:
        f.write("================================================================================\n")
        f.write("         THE SLEEP COMPANY - EARNED MEDIA REPORT (MENTIONS ONLY)\n")
        f.write("================================================================================\n")
        f.write("NOTE: Data from 'The Sleep Company' Official Channel has been EXCLUDED from rows.\n")
        f.write("      *Official Views* column added for context only.\n\n")
        
        f.write("1. DATA OVERVIEW\n")
        f.write("----------------\n")
        f.write(f"• Total Keywords Analyzed:            {total_keywords:,}\n")
        f.write(f"• Keywords with Influencer/Media Rank: {mentions_keywords_count:,}\n")
        f.write(f"• Unique Non-Official Videos Found:    {unique_mention_videos:,}\n\n")
        
        f.write("2. TOP 200 PERFORMING KEYWORDS (By Dominant Mention)\n")
        f.write("----------------------------------------------------\n")
        f.write(f"{'KEYWORD':<45} | {'DOMINANT CHANNEL':<30} | {'VIEWS':<9} | {'OFFICIAL SC VIEWS'}\n")
        f.write("-" * 120 + "\n")
        
        # Deduplicate keywords for the list (show best video for each)
        seen_kw = set()
        for _, row in df_best_keywords.iterrows():
            if row['Keyword'] in seen_kw: continue
            seen_kw.add(row['Keyword'])
            
            channel = row['Fixed Channel'][:30]
            views = row['Exact Views']
            
            # Lookup official stats
            sc_views = official_views_map.get(row['Keyword'], 0)
            sc_views_str = f"{sc_views:,}" if sc_views > 0 else "-"
            
            f.write(f"{row['Keyword']:<45} | {channel:<30} | {views:<9,} | {sc_views_str}\n")
        f.write("\n\n")

        f.write("3. TOP 50 PERFORMING VIDEOS (With Ranking Keywords)\n")
        f.write("---------------------------------------------------\n")
        
        # Get top 50 unique videos
        top_50_videos = df_unique_mentions.head(50)
        
        for _, row in top_50_videos.iterrows():
            vid_url = row['Video URL']
            # Find all keywords for this video
            kws = df_mentions[df_mentions['Video URL'] == vid_url]['Keyword'].unique().tolist()
            
            # Limit to top 20 keywords for readability
            DISPLAY_LIMIT = 20
            kw_subset = kws[:DISPLAY_LIMIT]
            kw_str = ", ".join(kw_subset)
            
            suffix = ""
            if len(kws) > DISPLAY_LIMIT:
                suffix = f" ... (and {len(kws) - DISPLAY_LIMIT} more)"
            
            f.write(f"VIDEO:   {row['Video Title']}\n")
            f.write(f"CHANNEL: {row['Fixed Channel']}\n")
            f.write(f"STATS:   {row['Exact Views']:,} Views | {row['Exact Likes']:,} Likes\n")
            f.write(f"LINK:    {vid_url}\n")
            f.write(f"KEYWORDS: {kw_str}{suffix}\n")
            f.write("-" * 80 + "\n")
        f.write("\n\n")

        f.write("4. TOP 100 CHANNELS (Most Frequent Mentions)\n")
        f.write("--------------------------------------------\n")
        f.write("Channels that appear most often in your earned media keywords.\n\n")
        f.write(f"{'#':<4} {'CHANNEL NAME':<40} | {'APPEARANCES'}\n")
        f.write("-" * 60 + "\n")
        
        # Calculate Top Channels from the FULL mentions dataset
        top_channels = df_mentions['Fixed Channel'].value_counts().head(100)
        
        for i, (channel, count) in enumerate(top_channels.items(), 1):
            f.write(f"{i:<4} {channel:<40} | {count}\n")
        
        f.write("\n\n")
        f.write("5. HIGH FREQUENCY MENTIONS WITH LOW VIEWS (Buzz but Low Traffic)\n")
        f.write("----------------------------------------------------------------\n")
        f.write("Keywords where mentions rank frequently (High Volume) but total views are low.\n")
        f.write("These may represent niche opportunities or saturated low-value topics.\n\n")
        f.write(f"{'KEYWORD':<50} | {'MENTIONS':<10} | {'TOTAL VIEWS'}\n")
        f.write("-" * 80 + "\n")

        # Group by Keyword to get Mention Count and Total Views
        df_freq = df_mentions.groupby('Keyword').agg(
            Mention_Count=('Video URL', 'nunique'),
            Total_Views=('Exact Views', 'sum')
        ).reset_index()

        # Sort by Mention Count (DESC) then Total Views (ASC)
        # We want "Appeared the most" (High Count) "But views are low" (Low Views)
        df_freq_sorted = df_freq.sort_values(by=['Mention_Count', 'Total_Views'], ascending=[False, True]).head(50)

        for _, row in df_freq_sorted.iterrows():
            f.write(f"{row['Keyword']:<50} | {row['Mention_Count']:<10} | {row['Total_Views']:,}\n")

        f.write("\n\n")
        f.write("================================================================================\n")
        f.write("End of Report\n")

    print(f"✅ Mentions report generated: {OUTPUT_TXT}")

if __name__ == "__main__":
    main()
