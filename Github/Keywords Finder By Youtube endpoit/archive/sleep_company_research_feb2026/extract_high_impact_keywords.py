
import pandas as pd
import json
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

INPUT_CSV = "sleep_company_consolidated_report.csv"
INPUT_METRICS = "video_metrics.json"
OUTPUT_XLSX = "high_impact_sleep_company_keywords.xlsx"
MIN_VIEWS = 5000 
MAX_RANK = 5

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
    
    # Enrich with Metrics
    print("✨ Enriching with View/Like/Comment counts...")
    df['temp_id'] = df['Video URL'].apply(get_id_from_url)
    df['Exact Views'] = df['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('view_count', 0))
    df['Likes'] = df['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('like_count', 0))
    df['Comments'] = df['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('comment_count', 0))
    
    # Fix Channel Names
    def fix_channel(row):
        vid = row['temp_id']
        api_channel = metrics_map.get(vid, {}).get('channel_title')
        if api_channel:
            return api_channel
        return row['Channel']
    
    df['Channel'] = df.apply(fix_channel, axis=1)
    
    # Filter
    df_sc = df[
        (df['Top SC Type'].isin(['OFFICIAL', 'OTHER_MENTION'])) &
        (df['Rank'] <= MAX_RANK) &
        (df['Exact Views'] >= MIN_VIEWS)
    ].copy()

    # Sort
    df_sc = df_sc.sort_values(by='Exact Views', ascending=False)
    
    # Select Columns
    columns = ['Keyword', 'Rank', 'Exact Views', 'Likes', 'Comments', 'Video Title', 'Channel', 'Video URL', 'Top SC Type']
    final_df = df_sc[columns]
    
    print(f"✅ Found {len(final_df)} high-impact keywords.")

    # Export to Excel with Formatting
    print(f"💾 Saving to {OUTPUT_XLSX}...")
    with pd.ExcelWriter(OUTPUT_XLSX, engine='openpyxl') as writer:
        final_df.to_excel(writer, sheet_name='High Impact Keywords', index=False)
        
        ws = writer.book['High Impact Keywords']
        
        # Styles
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        link_font = Font(color="0563C1", underline="single")
        
        # Format Header
        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")
            
        # Format Columns
        url_col_idx = None
        for col_idx, cell in enumerate(ws[1], 1):
             if cell.value == "Video URL":
                 url_col_idx = col_idx

        for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
            # Format numbers
            row[2].number_format = '#,##0' # Views
            row[3].number_format = '#,##0' # Likes
            row[4].number_format = '#,##0' # Comments
            
            # Format Link
            if url_col_idx:
                cell = row[url_col_idx-1]
                if cell.value:
                    cell.hyperlink = cell.value
                    cell.font = link_font
        
        # Auto-width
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
