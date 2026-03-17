
import pandas as pd
import os

INPUT_CSV = "sleep_company_consolidated_report.csv"

def main():
    if not os.path.exists(INPUT_CSV):
        print(f"❌ Input file {INPUT_CSV} not found.")
        return

    print("📊 Loading full dataset...")
    df = pd.read_csv(INPUT_CSV)
    
    # Total Rows
    total_rows = len(df)
    
    # Total Unique Videos
    unique_videos_all = df['Video URL'].nunique()
    
    # Sleep Company Unique Videos
    df_sc = df[df['Top SC Type'].isin(['OFFICIAL', 'OTHER_MENTION'])]
    unique_videos_sc = df_sc['Video URL'].nunique()
    
    print("-" * 30)
    print(f"Total Search Results (Rows): {total_rows:,}")
    print(f"Total Unique Videos (ALL):   {unique_videos_all:,}")
    print(f"Total Unique SC Videos:      {unique_videos_sc:,}")
    print("-" * 30)

if __name__ == "__main__":
    main()
