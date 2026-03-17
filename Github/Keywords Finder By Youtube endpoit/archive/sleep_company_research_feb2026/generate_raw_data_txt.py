
import pandas as pd
import json
import os
from datetime import datetime

INPUT_CSV = "sleep_company_consolidated_report.csv"
INPUT_METRICS = "video_metrics.json"
OUTPUT_TXT = "The_Sleep_Company_Raw_Data.txt"

def main():
    print("🚀 Generating Raw Data Dump...")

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
        if "v=" in url: vid = url.split("v=")[1].split("&")[0]
        elif "/shorts/" in url: vid = url.split("/shorts/")[1].split("?")[0]
        return metrics_map.get(vid, {}).get(key, 0)
    
    # 2. Enrich Data
    df_all['Exact Views'] = df_all['Video URL'].apply(lambda x: get_metric(x, 'view_count'))

    # 3. Filter: Where SC is ranking (Official/Mention/SmartGrid)
    mask_sc = (
        (df_all['Top SC Type'].isin(['OFFICIAL', 'OTHER_MENTION'])) | 
        (df_all['Video Title'].astype(str).str.contains(r'smart\s*grid', case=False, regex=True))
    )
    df_sc_rankings = df_all[mask_sc].sort_values(by=['Keyword', 'Rank'])
    
    # 4. Generate Raw Dump
    with open(OUTPUT_TXT, "w") as f:
        f.write(f"THE SLEEP COMPANY - RAW RANKING DATA\n")
        f.write(f"Generated: {datetime.now()}\n")
        f.write("="*80 + "\n\n")

        # Group by Keyword to show all SC videos for that keyword
        grouped = df_sc_rankings.groupby('Keyword')
        
        count = 0
        for keyword, group in grouped:
            count += 1
            f.write(f"KEYWORD [{count}]: {keyword}\n")
            f.write("-" * 80 + "\n")
            
            # Find the #1 Ranker for this keyword (from full dataset)
            # This gives context: Who is #1?
            top_ranker = df_all[(df_all['Keyword'] == keyword) & (df_all['Rank'] == 1)]
            if not top_ranker.empty:
                top_row = top_ranker.iloc[0]
                t_title = top_row['Video Title'][:60]
                t_channel = top_row['Channel']
                t_views = get_metric(top_row['Video URL'], 'view_count')
                f.write(f"   🏆 TOP RANK #1: {t_channel} | {t_title} ({t_views:,} views)\n")
                f.write("   " + "." * 70 + "\n")

            # List SC Rankings
            for _, row in group.iterrows():
                rank = row['Rank']
                title = row['Video Title']
                channel = row['Channel']
                views = row['Exact Views']
                url = row['Video URL']
                type_ = row['Top SC Type']
                
                f.write(f"   ► YOUR RANK #{rank}: {title}\n")
                f.write(f"      Channel: {channel} ({type_})\n")
                f.write(f"      Views:   {views:,}\n")
                f.write(f"      Link:    {url}\n")
                f.write("\n")
            
            f.write("\n\n")

    print(f"✅ Raw data generated: {OUTPUT_TXT}")

if __name__ == "__main__":
    main()
