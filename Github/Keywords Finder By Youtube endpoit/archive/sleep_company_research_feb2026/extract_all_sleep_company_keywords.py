import pandas as pd
import os
import json

INPUT_CSV = "sleep_company_consolidated_report.csv"
OUTPUT_CSV = "The_Sleep_Company_All_Appearances_Keywords.csv"
WAKEFIT_DIR = "WakeFit"

def main():
    print("🚀 Extracting ALL 5000+ Keywords where The Sleep Company appears...")

    if not os.path.exists(INPUT_CSV):
        print(f"❌ Input CSV {INPUT_CSV} not found.")
        return
    
    # 1. Load Data
    df_all = pd.read_csv(INPUT_CSV)
    print(f"   - Total rows in consolidated report: {len(df_all)}")

    # 2. Filter for Sleep Company Presence
    # Presence is defined as having a 'Top SC Rank' (not null)
    df_presence = df_all[df_all['Top SC Rank'].notna()].copy()
    
    # We want unique keywords. 
    # Since the consolidated report has 1 row per video result, a keyword might appear multiple times if SC ranks multiple times.
    # We should keep the BEST rank (minimum value).
    df_unique = df_presence.sort_values(by='Top SC Rank', ascending=True).drop_duplicates(subset=['Keyword'], keep='first')
    
    print(f"   - Unique Keywords with SC Presence: {len(df_unique)}")

    # 3. Select Columns
    # We want to show: Keyword, Rank, Type (Official/Mention), Video Title, URL
    cols_to_keep = ['Keyword', 'Top SC Rank', 'Top SC Type', 'Video Title', 'Video URL', 'Channel']
    df_export = df_unique[cols_to_keep].copy()
    
    # Rename for clarity
    df_export.rename(columns={
        'Top SC Rank': 'Best_Rank',
        'Top SC Type': 'Appearance_Type',
        'Video Title': 'Ranking_Video_Title',
        'Video URL': 'Ranking_Video_URL',
        'Channel': 'Ranking_Channel'
    }, inplace=True)

    # 4. Merge VidIQ Data (Optional but helpful)
    if os.path.exists(WAKEFIT_DIR):
        print(f"🔄 Merging VidIQ data from {WAKEFIT_DIR}...")
        vidiq_frames = []
        for file in os.listdir(WAKEFIT_DIR):
            if file.endswith(".csv"):
                try:
                    vf = pd.read_csv(os.path.join(WAKEFIT_DIR, file))
                    vidiq_frames.append(vf)
                except: pass
        
        if vidiq_frames:
            df_vidiq = pd.concat(vidiq_frames, ignore_index=True)
            df_vidiq['Keyword'] = df_vidiq['Keyword'].astype(str).str.strip()
            # Keep only relevant columns
            vidiq_cols = ['Keyword', 'Search volume', 'Competition', 'Overall']
            existing = [c for c in vidiq_cols if c in df_vidiq.columns]
            df_vidiq = df_vidiq[existing].drop_duplicates(subset=['Keyword'])
            
            # Left Merge (Keep all 5765 keywords, add VidIQ data if found)
            df_export = pd.merge(df_export, df_vidiq, on='Keyword', how='left')
            print("✅ Merged VidIQ data.")

    # 5. Output
    print(f"💾 Saving {len(df_export)} keywords to {OUTPUT_CSV}...")
    df_export.to_csv(OUTPUT_CSV, index=False)
    print("✅ Done!")

if __name__ == "__main__":
    main()
