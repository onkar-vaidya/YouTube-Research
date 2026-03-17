
import pandas as pd
import json
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

INPUT_JSON = "youtube_search_full_log.json"
INPUT_CSV = "sleep_company_consolidated_report.csv"
INPUT_METRICS = "video_metrics.json"
OUTPUT_XLSX = "The_Sleep_Company_Search_Analysis_Enriched.xlsx"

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
    print("🚀 Generating The Best Excel Report...")

    # 1. Load Data
    if not os.path.exists(INPUT_CSV):
        print(f"❌ Input CSV {INPUT_CSV} not found.")
        return
    
    print("📊 Reading CSV...")
    df_all = pd.read_csv(INPUT_CSV)
    metrics_map = load_metrics()

    # --- Enrich Dataframe ---
    print("✨ Enriching with API Metrics...")
    df_all['temp_id'] = df_all['Video URL'].apply(get_id_from_url)
    df_all['Exact Views'] = df_all['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('view_count', 0))
    df_all['Likes'] = df_all['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('like_count', 0))
    df_all['Comments'] = df_all['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('comment_count', 0))
    df_all['Published At'] = df_all['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('published_at', '').split('T')[0])
    
    # Fix Channel Names
    def fix_channel(row):
        vid = row['temp_id']
        api_channel = metrics_map.get(vid, {}).get('channel_title')
        if api_channel: return api_channel
        return row['Channel']
    df_all['Channel'] = df_all.apply(fix_channel, axis=1)

    # Clean up temp cols
    df_all.drop(columns=['temp_id'], inplace=True)

    # ==========================================
    # SHEET GENERATION LOGIC
    # ==========================================

    # 1. SC Ranking (Detailed)
    # Filter: Official / Mention OR Title contains SmartGrid
    print("🔍 Filtering SC Rankings (including SmartGrid)...")
    mask_sc = (
        (df_all['Top SC Type'].isin(['OFFICIAL', 'OTHER_MENTION'])) | 
        (df_all['Video Title'].astype(str).str.contains(r'smart\s*grid', case=False, regex=True))
    )
    df_sc_ranking = df_all[mask_sc].copy()
    
    # 2. SC Presence (Keyword Summary)
    # One row per keyword where SC is present
    df_sc_presence = df_sc_ranking.sort_values('Rank').groupby('Keyword').first().reset_index()
    df_sc_presence = df_sc_presence[['Keyword', 'Rank', 'Video Title', 'Video URL', 'Channel', 'Top SC Type']]
    df_sc_presence.rename(columns={'Rank': 'Best Rank'}, inplace=True)

    # 3. Content Gaps
    all_keywords = df_all['Keyword'].unique()
    sc_keywords = df_sc_presence['Keyword'].unique()
    gap_keywords = list(set(all_keywords) - set(sc_keywords))
    
    # Calculate Potential (Avg views of top 3)
    df_gaps_top3 = df_all[(df_all['Keyword'].isin(gap_keywords)) & (df_all['Rank'] <= 3)]
    df_content_gaps = df_gaps_top3.groupby('Keyword').agg(
        Avg_Top3_Views=('Exact Views', 'mean'),
        Top_Video_Example=('Video Title', 'first')
    ).reset_index().sort_values(by='Avg_Top3_Views', ascending=False)
    df_content_gaps.columns = ['Keyword', 'Market Potential (Avg Views)', 'Top Ranking Video Title']

    # 4. Unique Videos (All SC Videos)
    print("🔍 Deduplicating Unique Videos...")
    df_unique = df_sc_ranking.groupby(['Video URL', 'Video Title', 'Channel', 'Top SC Type', 'Exact Views', 'Likes', 'Comments']).agg(
        Keywords_Ranked_For=('Keyword', 'count'),
        Best_Rank=('Rank', 'min')
    ).reset_index().sort_values(by='Exact Views', ascending=False)
    
    # Reorder cols
    df_unique = df_unique[['Video Title', 'Channel', 'Exact Views', 'Likes', 'Comments', 'Keywords_Ranked_For', 'Best_Rank', 'Video URL', 'Top SC Type']]

    # 5. Top Videos (High Impact)
    # Rank <= 5 AND Views >= 5000
    print("🔍 Filtering Top Videos (High Impact)...")
    df_top_videos = df_unique[
        (df_unique['Best_Rank'] <= 5) & 
        (df_unique['Exact Views'] >= 5000)
    ].copy()

    # 6. Competitor Analysis
    print("🔍 Analyzing Competitors...")
    df_competitors = df_all[~mask_sc].copy() # Non-SC rows
    top_competitors = df_competitors['Channel'].value_counts().reset_index()
    top_competitors.columns = ['Channel Name', 'Total Appearances (Share of Voice)']
    top_competitors = top_competitors.head(200)

    # 7. Executive Summary
    total_keywords_cnt = 10232
    if os.path.exists(INPUT_JSON):
        try:
            with open(INPUT_JSON, "r") as f: total_keywords_cnt = len(json.load(f))
        except: pass
        
    stats = [
        ("Metric", "Value", "Description"),
        ("Total Keywords Checked", total_keywords_cnt, "Total unique keywords processed."),
        ("Keywords with Sleep Company", len(sc_keywords), "Keywords where brand appears in Top 50."),
        ("Content Gaps (Missed)", len(gap_keywords), "Keywords where brand is NOT present."),
        ("Coverage %", f"{(len(sc_keywords)/total_keywords_cnt)*100:.1f}%", "Percentage of keywords with brand presence."),
        ("Total Video Results", len(df_all), "Total analyzed ranking positions."),
        ("Whole Dataset", "See 'Sleep Company Rankings'", "Full dataset of all rankings.")
    ]
    df_exec_summary = pd.DataFrame(stats[1:], columns=stats[0])

    # ==========================================
    # EXCEL WRITING
    # ==========================================
    print(f"💾 Saving to {OUTPUT_XLSX}...")
    with pd.ExcelWriter(OUTPUT_XLSX, engine='openpyxl') as writer:
        df_exec_summary.to_excel(writer, sheet_name='Executive Summary', index=False)
        df_sc_presence.to_excel(writer, sheet_name='Sleep Company Presence', index=False)
        df_sc_ranking.to_excel(writer, sheet_name='Sleep Company Ranking', index=False)
        df_top_videos.to_excel(writer, sheet_name='Top Videos', index=False)
        df_unique.to_excel(writer, sheet_name='Unique Videos', index=False)
        df_content_gaps.to_excel(writer, sheet_name='Content Gaps', index=False)
        top_competitors.to_excel(writer, sheet_name='Competitor Analysis', index=False)
        
        # Formatting
        wb = writer.book
        
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        link_font = Font(color="0563C1", underline="single")

        def format_sheet(ws_name):
            if ws_name not in wb.sheetnames: return
            ws = wb[ws_name]
            
            # Header
            for cell in ws[1]:
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center")
            
            # Columns
            url_col_idx = None
            for col_idx, cell in enumerate(ws[1], 1):
                if "URL" in str(cell.value): url_col_idx = col_idx
            
            for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
                # Number formats for Views/Likes/Comments
                for cell in row:
                    if isinstance(cell.value, (int, float)) and cell.value > 1000:
                         cell.number_format = '#,##0'
                
                # Links
                if url_col_idx:
                    cell = row[url_col_idx-1]
                    if cell.value and "http" in str(cell.value):
                        cell.hyperlink = str(cell.value)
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

        for sheet in wb.sheetnames:
            format_sheet(sheet)

    print("✅ Done!")

if __name__ == "__main__":
    main()
