
import pandas as pd
import json
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

INPUT_CSV = "sleep_company_consolidated_report.csv"
INPUT_METRICS = "video_metrics.json"
OUTPUT_XLSX = "unique_sleep_company_videos.xlsx"

def load_metrics():
    metrics_map = {}
    if os.path.exists(INPUT_METRICS):
        try:
            with open(INPUT_METRICS, "r") as f:
                data = json.load(f)
                for vid, details in data.items():
                    metrics_map[vid] = details
            print(f"📂 Loaded metrics for {len(metrics_map)} videos.")
        except Exception as e:
            print(f"⚠️ Error loading metrics: {e}")
    return metrics_map

def get_id_from_url(url):
    if not isinstance(url, str): return ""
    if "v=" in url: return url.split("v=")[1].split("&")[0]
    if "/shorts/" in url: return url.split("/shorts/")[1].split("?")[0]
    return ""

def main():
    if not os.path.exists(INPUT_CSV):
        print(f"❌ Input file {INPUT_CSV} not found.")
        return

    print("📊 Loading data...")
    df = pd.read_csv(INPUT_CSV)
    metrics_map = load_metrics()
    
    # Enrich with Metrics & Channel
    print("✨ Enriching with View/Like/Comment counts...")
    df['temp_id'] = df['Video URL'].apply(get_id_from_url)
    df['Exact Views'] = df['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('view_count', 0))
    df['Likes'] = df['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('like_count', 0))
    df['Comments'] = df['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('comment_count', 0))
    
    # Fix Channel Names
    def fix_channel(row):
        vid = row['temp_id']
        api_channel = metrics_map.get(vid, {}).get('channel_title')
        if api_channel: return api_channel
        return row['Channel']
    df['Channel'] = df.apply(fix_channel, axis=1)

    # 1. Filter for Sleep Company Presence OR "SmartGrid" in Title
    # We include:
    # - Classification is OFFICIAL/OTHER_MENTION
    # - OR Title contains "smartgrid" (case-insensitive)
    print("🔍 Filtering for Sleep Company + SmartGrid...")
    df_sc = df[
        (df['Top SC Type'].isin(['OFFICIAL', 'OTHER_MENTION'])) | 
        (df['Video Title'].astype(str).str.contains(r'smart\s*grid', case=False, regex=True))
    ].copy()
    
    # 2. Group by Video URL to find uniques
    # We aggregate:
    # - Count of Keywords it ranked for
    # - Best Rank achieved
    # - Static fields (Title, Channel, Views, etc.)
    print("🔍 Deduplicating videos...")
    unique_videos = df_sc.groupby(['Video URL', 'Video Title', 'Channel', 'Top SC Type', 'Exact Views', 'Likes', 'Comments']).agg(
        Keywords_Count=('Keyword', 'count'),
        Best_Rank=('Rank', 'min'),
        Avg_Rank=('Rank', 'mean')
    ).reset_index()

    # Sort by Exact Views
    unique_videos = unique_videos.sort_values(by='Exact Views', ascending=False)
    
    # Rename for clarity
    unique_videos = unique_videos.rename(columns={
        'Top SC Type': 'Classification',
        'Exact Views': 'Views',
        'Keywords_Count': 'Keywords Ranked For'
    })
    
    # Reorder
    cols = ['Video Title', 'Channel', 'Views', 'Likes', 'Comments', 'Classification', 'Keywords Ranked For', 'Best_Rank', 'Video URL']
    final_df = unique_videos[cols]

    print(f"✅ Found {len(final_df)} unique videos.")

    # Export
    print(f"💾 Saving to {OUTPUT_XLSX}...")
    with pd.ExcelWriter(OUTPUT_XLSX, engine='openpyxl') as writer:
        final_df.to_excel(writer, sheet_name='Unique Videos', index=False)
        
        ws = writer.book['Unique Videos']
        
        # Styles
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        link_font = Font(color="0563C1", underline="single")
        
        # Header
        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")
            
        # Columns
        url_col = None
        for col_idx, cell in enumerate(ws[1], 1):
             if cell.value == "Video URL": url_col = col_idx

        for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
            # Numbers
            row[2].number_format = '#,##0' # Views
            row[3].number_format = '#,##0' # Likes
            row[4].number_format = '#,##0' # Comments
            
            # Links
            if url_col:
                cell = row[url_col-1]
                if cell.value:
                    cell.hyperlink = cell.value
                    cell.font = link_font

        # Widths
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length: max_length = len(str(cell.value))
                except: pass
            ws.column_dimensions[column_letter].width = min(max_length + 2, 60)

    print("✅ Done!")

if __name__ == "__main__":
    main()
