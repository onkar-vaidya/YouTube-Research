import pandas as pd
import json
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

INPUT_CSV = "sleep_company_consolidated_report.csv"
INPUT_METRICS = "video_metrics.json"
OUTPUT_XLSX = "The_Sleep_Company_Full_Dataset_Fixed.xlsx"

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
    print("🚀 Generating Full Dataset Excel with Fixed Channel Names...")

    # 1. Load Data
    if not os.path.exists(INPUT_CSV):
        print(f"❌ Input CSV {INPUT_CSV} not found.")
        return
    
    print("📊 Reading CSV...")
    df_all = pd.read_csv(INPUT_CSV)
    metrics_map = load_metrics()

    # --- Enrich Dataframe ---
    print("✨ Enriching with API Metrics & Fixing Channels...")
    
    # Pre-calculate IDs
    df_all['temp_id'] = df_all['Video URL'].apply(get_id_from_url)
    
    # 1. Enrich Metrics (Views, Likes, Comments, Published At)
    # We prioritize API data over CSV data if available
    df_all['Exact Views'] = df_all['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('view_count', 0))
    df_all['Likes'] = df_all['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('like_count', 0))
    df_all['Comments'] = df_all['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('comment_count', 0))
    df_all['Published At'] = df_all['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('published_at', '').split('T')[0])

    # 2. Fix Channel Names (The Core Request)
    def fix_channel(row):
        vid = row['temp_id']
        api_channel = metrics_map.get(vid, {}).get('channel_title')
        if api_channel: return api_channel.strip()
        # Fallback to existing channel if API is missing
        return str(row['Channel']).strip()

    df_all['Channel'] = df_all.apply(fix_channel, axis=1)

    # Clean up temp cols
    df_all.drop(columns=['temp_id'], inplace=True)

    # 3. Save to Excel
    print(f"💾 Saving to {OUTPUT_XLSX}...")
    with pd.ExcelWriter(OUTPUT_XLSX, engine='openpyxl') as writer:
        df_all.to_excel(writer, sheet_name='Full Data', index=False)
        
        # Formatting
        wb = writer.book
        ws = wb['Full Data']
        
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        
        # Header Styling
        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")
        
        # Auto-width
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length: max_length = len(str(cell.value))
                except: pass
            adjusted_width = (max_length + 2)
            ws.column_dimensions[column_letter].width = min(adjusted_width, 60)

    print("✅ Done!")

if __name__ == "__main__":
    main()
