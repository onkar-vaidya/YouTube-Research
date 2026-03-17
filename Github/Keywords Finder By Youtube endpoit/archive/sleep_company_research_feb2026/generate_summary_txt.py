
import pandas as pd
import json
import os
from datetime import datetime

INPUT_CSV = "sleep_company_consolidated_report.csv"
INPUT_METRICS = "video_metrics.json"
OUTPUT_TXT = "The_Sleep_Company_Search_Analysis_Summary.txt"

def main():
    print("🚀 Generating Comprehensive Data Audit...")

    if not os.path.exists(INPUT_CSV):
        print(f"❌ Input CSV {INPUT_CSV} not found.")
        return
    
    # 1. Load & Prepare Data
    df_all = pd.read_csv(INPUT_CSV)
    
    metrics_map = {}
    if os.path.exists(INPUT_METRICS):
        with open(INPUT_METRICS, "r") as f:
            metrics_map = json.load(f)

    # Helper: Get Metric
    def get_metric(url, key):
        vid = ""
        if "v=" in url: vid = url.split("v=")[1].split("&")[0]
        elif "/shorts/" in url: vid = url.split("/shorts/")[1].split("?")[0]
        return metrics_map.get(vid, {}).get(key, 0)

    # Backfill metrics into dataframe for sorting
    df_all['temp_views'] = df_all['Video URL'].apply(lambda x: get_metric(x, 'view_count'))
    df_all['temp_likes'] = df_all['Video URL'].apply(lambda x: get_metric(x, 'like_count'))

    # SC Filter
    mask_sc = (
        (df_all['Top SC Type'].isin(['OFFICIAL', 'OTHER_MENTION'])) | 
        (df_all['Video Title'].astype(str).str.contains(r'smart\s*grid', case=False, regex=True))
    )
    df_sc = df_all[mask_sc].copy()
    
    # Competitor Filter
    df_competitors = df_all[~mask_sc].copy()

    # 2. ANALYSIS SECTIONS

    # A. Top Performing Keywords (Rank 1-3)
    # Get keywords where SC ranks <= 3
    top_rank_keywords = df_sc[df_sc['Rank'] <= 3].sort_values(by='temp_views', ascending=False)
    # Deduplicate by keyword, keeping highest view one
    top_rank_keywords = top_rank_keywords.drop_duplicates(subset=['Keyword']).head(50)

    # B. Content Gaps (High Potential)
    # Keywords where SC is NOT present
    sc_kw_set = set(df_sc['Keyword'].unique())
    all_kw_set = set(df_all['Keyword'].unique())
    gap_kw_list = list(all_kw_set - sc_kw_set)
    
    # Find potential of these gaps (Avg views of top 3 results)
    df_gaps = df_all[(df_all['Keyword'].isin(gap_kw_list)) & (df_all['Rank'] <= 3)]
    gap_analysis = df_gaps.groupby('Keyword')['temp_views'].mean().reset_index()
    gap_analysis = gap_analysis.sort_values(by='temp_views', ascending=False).head(50)

    # C. Competitor Dominance
    # Who owns the high-volume gaps?
    # Get top videos for the gap keywords
    df_gaps_top = df_all[df_all['Keyword'].isin(gap_analysis['Keyword'])]
    top_competitor_channels = df_gaps_top['Channel'].value_counts().head(15)

    # 3. GENERATE TEXT REPORT
    report = f"""================================================================================
                    THE SLEEP COMPANY - COMPREHENSIVE DATA AUDIT
================================================================================
Generated On: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

This report analyzes 10,232 keywords to identify:
1. Where you are WINNING (Top Ranks with High Traffic)
2. Where you are MISSING (High Volume Content Gaps)
3. Who is BEATING you (Competitor Analysis)

--------------------------------------------------------------------------------
SECTION 1: YOUR TOP PERFORMING KEYWORDS (Proof of Dominance)
--------------------------------------------------------------------------------
These are the keywords where The Sleep Company currently ranks #1-3.
Sorted by View Count (Impact). Use these as benchmarks.

Format: [RANK] Keyword  |  (Video Title - Views)

"""
    for _, row in top_rank_keywords.iterrows():
        kw = row['Keyword']
        rank = row['Rank']
        views = row['temp_views']
        title = row['Video Title'][:50] + "..."
        report += f"[#{rank}] {kw:<40} | ({title} - {views:,} Views)\n"

    report += f"""
--------------------------------------------------------------------------------
SECTION 2: CRITICAL CONTENT GAPS (High Priority Targets)
--------------------------------------------------------------------------------
These 50 keywords have HUGE view potential (based on competitors' views), but 
The Sleep Company does NOT appear in the top results. 
ACTION: Create content for these specific terms.

Format: Keyword  |  (Avg Competitor Views for Top 3 Ranking)

"""
    for _, row in gap_analysis.iterrows():
        kw = row['Keyword']
        views = int(row['temp_views'])
        report += f"❌ {kw:<45} | Potential: {views:,} Views/Video\n"

    report += f"""
--------------------------------------------------------------------------------
SECTION 3: COMPETITOR STRONGHOLDS
--------------------------------------------------------------------------------
These channels are dominating the 'Content Gaps' listed above. 
They are your direct obstacles for the missing keywords.

"""
    for channel, count in top_competitor_channels.items():
        report += f"• {channel:<40} (Owns {count} top rankings in your gaps)\n"

    report += f"""
--------------------------------------------------------------------------------
SECTION 4: TOP 20 HIGH-IMPACT VIDEOS ANALYSIS
--------------------------------------------------------------------------------
These individual videos are your biggest assets. They generate the most visibility.
Analyze the Titles and Thumbnails of these specific videos to understand what works.

"""
    # Group by Video URL to avoid duplicates for multiple keywords
    unique_top_videos = df_sc.sort_values(by='temp_views', ascending=False).drop_duplicates(subset=['Video URL']).head(20)
    
    for _, row in unique_top_videos.iterrows():
        title = row['Video Title']
        views = row['temp_views']
        likes = row['temp_likes']
        url = row['Video URL']
        report += f"VIDEO: {title}\n"
        report += f"STATS: {views:,} Views | {likes:,} Likes\n"
        report += f"LINK:  {url}\n"
        report += "-"*60 + "\n"

    report += f"""
================================================================================
End of Analysis
"""

    with open(OUTPUT_TXT, "w") as f:
        f.write(report)
    
    print(f"✅ Comprehensive summary generated: {OUTPUT_TXT}")

if __name__ == "__main__":
    main()
