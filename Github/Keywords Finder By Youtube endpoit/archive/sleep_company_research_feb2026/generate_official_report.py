
import pandas as pd
import json
import os
from datetime import datetime

INPUT_CSV = "sleep_company_consolidated_report.csv"
INPUT_METRICS = "video_metrics.json"
OUTPUT_TXT = "The_Sleep_Company_Official_Report.txt"

def main():
    print("🚀 Generating Official Channel Report...")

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
    
    # 2. Enrich Data
    print("📊 Enriching metrics...")
    df_all['Exact Views'] = df_all['Video URL'].apply(lambda x: get_metric(x, 'view_count'))
    df_all['Exact Likes'] = df_all['Video URL'].apply(lambda x: get_metric(x, 'like_count'))

    # 3. Filter STRICTLY for Official Channel
    # User said: "if the video is uploaded from the the sleep company offial channel"
    df_official = df_all[df_all['Top SC Type'] == 'OFFICIAL'].copy()
    
    # 4. Calculate Stats
    total_keywords_checked = 10232 # Base total from previous context
    keywords_with_official = df_official['Keyword'].nunique()
    total_official_videos = df_official['Video URL'].nunique()
    
    # 5. Best Keywords (Rank 1-3)
    df_best_keywords = df_official[df_official['Rank'] <= 3].sort_values(by='Exact Views', ascending=False)
    
    # 6. Top Videos (Official)
    df_unique_videos = df_official.drop_duplicates(subset=['Video URL']).sort_values(by='Exact Views', ascending=False)
    
    # 7. Generate Text Report
    with open(OUTPUT_TXT, "w", encoding='utf-8') as f:
        # --- SECTION 1: DATA COUNTS ---
        f.write("================================================================================\n")
        f.write("                       OFFICIAL CHANNEL DATA REPORT\n")
        f.write("================================================================================\n\n")
        
        f.write("1. DATA OVERVIEW (COUNTS)\n")
        f.write("-------------------------\n")
        f.write(f"• Total Keywords Analyzed:            {total_keywords_checked:,}\n")
        f.write(f"• Keywords with Official Ranking:     {keywords_with_official:,}\n")
        f.write(f"• Total Unique Official Videos Ranking: {total_official_videos:,}\n\n")
        
        # --- SECTION 2: BEST KEYWORDS ---
        f.write("2. BEST KEYWORDS (Official Channel Rank 1-3)\n")
        f.write("---------------------------------------------\n")
        f.write(f"Showing top 20 high-traffic keywords where you dominate:\n\n")
        f.write(f"{'RANK':<5} {'KEYWORD':<40} | {'VIDEO TITLE':<50} | {'VIEWS':<10}\n")
        f.write("-" * 115 + "\n")
        
        for _, row in df_best_keywords.head(20).iterrows():
            title = row['Video Title'][:45] + "..."
            f.write(f"#{row['Rank']:<4} {row['Keyword']:<40} | {title:<50} | {row['Exact Views']:,}\n")
        f.write("\n\n")

        # --- SECTION 3: TOP VIDEOS ---
        f.write("3. TOP OFFICIAL VIDEOS (By Views)\n")
        f.write("---------------------------------\n")
        f.write(f"Your assets driving the most visibility:\n\n")
        
        for _, row in df_unique_videos.head(20).iterrows():
            f.write(f"VIDEO: {row['Video Title']}\n")
            f.write(f"VIEWs: {row['Exact Views']:,} | LIKEs: {row['Exact Likes']:,}\n")
            f.write(f"LINK:  {row['Video URL']}\n")
            f.write("-" * 80 + "\n")
        f.write("\n\n")

        # --- SECTION 4: FULL OFFICIAL RANKINGS ---
        f.write("4. FULL OFFICIAL RANKINGS (ALL DATA)\n")
        f.write("------------------------------------\n")
        f.write("Complete list of every keyword where The Sleep Company Official Channel ranks.\n")
        f.write("Sorted by Keyword.\n\n")
        
        grouped = df_official.sort_values('Keyword').groupby('Keyword')
        
        count = 0
        for keyword, group in grouped:
            count += 1
            f.write(f"KEYWORD [{count}]: {keyword}\n")
            
            for _, row in group.iterrows():
                f.write(f"   • Rank #{row['Rank']}: {row['Video Title']}\n")
                f.write(f"     Link: {row['Video URL']} | Views: {row['Exact Views']:,}\n")
            f.write("\n")

    print(f"✅ Official report generated: {OUTPUT_TXT}")

if __name__ == "__main__":
    main()
