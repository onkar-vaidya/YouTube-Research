import pandas as pd
import json
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

INPUT_CSV = "sleep_company_consolidated_report.csv"
INPUT_METRICS = "video_metrics.json"
OUTPUT_XLSX = "The_Sleep_Company_Top_500_Non_Official_Keywords.xlsx"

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
    print("🚀 Generating Top 500 Non-Official Keywords Report...")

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
    
    # Enrich Views and Channel Name
    df_all['Exact Views'] = df_all['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('view_count', 0))
    
    def fix_channel(row):
        vid = row['temp_id']
        api_channel = metrics_map.get(vid, {}).get('channel_title')
        if api_channel: return api_channel.strip()
        return str(row['Channel']).strip()

    df_all['Fixed Channel'] = df_all.apply(fix_channel, axis=1)

    # --- FILTERING LOGIC ---
    print("🔍 Filtering Data...")
    
    # 1. Broad Relevance Filter (Official OR Mention OR 'SmartGrid' intent)
    # We want keywords where the brand appears, so we look for rows that ARE brand relevant.
    mask_relevant = (
        (df_all['Top SC Type'].isin(['OFFICIAL', 'OTHER_MENTION'])) | 
        (df_all['Video Title'].astype(str).str.contains(r'smart\s*grid', case=False, regex=True))
    )
    df_relevant = df_all[mask_relevant].copy()
    
    # 2. STRICTLY EXCLUDE Official Channel
    # We remove any row where the channel IS 'The Sleep Company'
    df_mentions_only = df_relevant[~df_relevant['Fixed Channel'].str.lower().eq("the sleep company")].copy()
    
    print(f"   - Total Relevant Rows: {len(df_relevant)}")
    print(f"   - Non-Official Rows:   {len(df_mentions_only)}")

    # --- AGGREGATION ---
    print("∑ Aggregating Views per Keyword...")
    
    # 1. Calculate Total Keyword Views (Official + Mentions)
    df_keyword_total_views = df_relevant.groupby('Keyword')['Exact Views'].sum().reset_index()
    df_keyword_total_views.rename(columns={'Exact Views': 'Total_Keyword_Views_Incl_Official'}, inplace=True)
    
    # 2. Aggregating Mentions Only Data
    # We want to identify the "Best" video for each keyword among the mentions to show as an example
    # First, sort by views descending so the first item is the best
    df_mentions_only = df_mentions_only.sort_values(by='Exact Views', ascending=False)
    
    # Group by Keyword
    df_grouped = df_mentions_only.groupby('Keyword').agg(
        Total_Mentions_Views=('Exact Views', 'sum'),
        Unique_Videos_Count=('Video URL', 'nunique'),
        Top_Video_Title=('Video Title', 'first'),
        Top_Video_Channel=('Fixed Channel', 'first'),
        Top_Video_Views=('Exact Views', 'first'),
        Top_Video_URL=('Video URL', 'first')
    ).reset_index()
    
    # 3. Merge Total Keyword Views
    df_final = pd.merge(df_grouped, df_keyword_total_views, on='Keyword', how='left')
    
    # 4. Calculate Official Channel Views Difference
    df_final['Official_Channel_Views'] = df_final['Total_Keyword_Views_Incl_Official'] - df_final['Total_Mentions_Views']
    
    # Sort by Total Mentions Views Descending
    df_top_500 = df_final.sort_values(by='Total_Mentions_Views', ascending=False).head(500)
    
    # --- MERGE WITH WAKEFIT (VidIQ) DATA ---
    WAKEFIT_DIR = "WakeFit"
    if os.path.exists(WAKEFIT_DIR):
        print(f"🔄 Merging VidIQ data from {WAKEFIT_DIR}...")
        vidiq_frames = []
        for file in os.listdir(WAKEFIT_DIR):
            if file.endswith(".csv"):
                try:
                    vf = pd.read_csv(os.path.join(WAKEFIT_DIR, file))
                    vidiq_frames.append(vf)
                except Exception as e:
                    print(f"⚠️ Skipped {file}: {e}")
        
        if vidiq_frames:
            df_vidiq = pd.concat(vidiq_frames, ignore_index=True)
            # Normalize keywords for merging
            df_vidiq['Keyword'] = df_vidiq['Keyword'].astype(str).str.strip()
            # Keep only relevant columns
            cols_to_keep = ['Keyword', 'Search volume', 'Competition', 'Overall']
            # Check if columns exist before keeping
            existing_cols = [c for c in cols_to_keep if c in df_vidiq.columns]
            df_vidiq = df_vidiq[existing_cols]
            
            # Deduplicate (take first occurrence)
            df_vidiq = df_vidiq.drop_duplicates(subset=['Keyword'])
            
            # Merge (Inner join to keep only keywords WITH VidIQ data)
            df_top_500 = pd.merge(df_top_500, df_vidiq, on='Keyword', how='inner')
            print(f"✅ Merged VidIQ data. {len(df_top_500)} rows retained (Only those with VidIQ data).")
        else:
            print("⚠️ No valid CSV files found in WakeFit directory.")
            # If no VidIQ data at all, we might end up with empty dataframe if we strictly require it
            # But specific request is "remove that videos", implying if we have data, filter it.
            # If we fail to load ANY VidIQ data, we probably shouldn't return an empty file, but for now assuming data exists.
            print("⚠️ No VidIQ data found to filter by. Returning original list.")
    else:
        print(f"⚠️ Directory {WAKEFIT_DIR} not found. Skipping VidIQ merge.")

    # Reorder Columns for better readability
    cols = [
        'Keyword', 
        'Total_Mentions_Views', 
        'Official_Channel_Views', 
        'Total_Keyword_Views_Incl_Official', 
        'Unique_Videos_Count',
        'Top_Video_Title', 'Top_Video_Channel', 'Top_Video_Views', 'Top_Video_URL'
    ]
    
    # Add VidIQ columns if they exist
    vidiq_cols = ['Search volume', 'Competition', 'Overall']
    for c in vidiq_cols:
        if c in df_top_500.columns:
            cols.append(c)
            
    df_top_500 = df_top_500[cols]
    
    # --- COMPETITOR ANALYSIS (New Sheet) ---
    print("📊 Generating Competitor Analysis Sheet...")
    
    # We need Channel IDs to create URLs. 
    # The CSV doesn't have Channel ID, so we need to load the full log JSON or just use a search URL fallback.
    # Loading 190MB JSON might be slow but it's the most accurate way.
    INPUT_FULL_LOG = "youtube_search_full_log.json"
    channel_url_map = {}
    
    if os.path.exists(INPUT_FULL_LOG):
        print("   - Loading full search log to extract Channel IDs...")
        try:
            with open(INPUT_FULL_LOG, "r") as f:
                full_log = json.load(f)
                
            # Iterate through log to build Channel -> ID map
            # Structure: {Keyword: {"results": [ {channel_name: ..., channel_id: ...}, ... ]}}
            for kw, data in full_log.items():
                results = data.get('results', [])
                if not isinstance(results, list): continue
                
                for res in results:
                    # Log uses snake_case keys based on inspection
                    c_name = res.get('channel_name') or res.get('channelTitle')
                    c_id = res.get('channel_id') or res.get('channelId')
                    
                    if c_name and c_id:
                        # We use the raw channel name from log as key
                        channel_url_map[c_name.strip()] = f"https://www.youtube.com/channel/{c_id}"
                        
            print(f"   - Extracted {len(channel_url_map)} channel URLs.")
        except Exception as e:
            print(f"⚠️ Error reading full log: {e}")
    
    # Calculate Competitor Share of Voice
    # We use df_relevant (Validation Set) but exclude Official Channel
    df_competitors = df_mentions_only.copy()
    
    # Group by Channel
    df_comp_analysis = df_competitors['Fixed Channel'].value_counts().reset_index()
    df_comp_analysis.columns = ['Channel Name', 'Total Appearances (Share of Voice)']
    
    # Add URL Column
    def get_channel_url(c_name):
        # Try exact match
        url = channel_url_map.get(c_name)
        if url: return url
        # Fallback: Search URL
        return f"https://www.youtube.com/results?search_query={c_name.replace(' ', '+')}"

    df_comp_analysis['URL'] = df_comp_analysis['Channel Name'].apply(get_channel_url)
    
    # Take Top 500 Competitors
    df_comp_analysis = df_comp_analysis.head(500)

    # --- OUTPUT TO EXCEL (Update existing writer block) ---
    print(f"💾 Saving Top 500 & Competitors to {OUTPUT_XLSX}...")
    
    with pd.ExcelWriter(OUTPUT_XLSX, engine='openpyxl') as writer:
        # Sheet 1: Top 500 Keywords
        df_top_500.to_excel(writer, sheet_name='Top 500 Keywords', index=False)
        
        # Sheet 2: Competitor Analysis
        # Reorder for Excel too? User asked for CSV but let's keep excel useful.
        # However, user's image showed URL last in Excel but user request says "just ad the url in front of them" for CSV.
        # I'll keep excel standard (Name, Count, URL) and CSV custom (Channel Name, Count, URL). Wait user asked for "Channel Name Total Appearances URL" in text request too.
        # "give me one csv with three heading only these things Channel Name Total Appearances (Share of Voice) URL"
        # Wait, the LAST request says: "Channel Name Total Appearances URL". The previous one said "add the url in front".
        # Let's look at the FINAL request text: "Channel Name Total Appearances (Share of Voice) URL".
        # Okay, the user pasted the headers they want. Order: Name, Appearances, URL.
        # So URL is LAST.
        # "add the url in front of them" might have been the previous thought, but the pasted headers show URL last.
        # Actually, looking at the user request text again:
        # "give me one csv with this data just ad the url in front of them" -> This implies URL first.
        # But then they pasted headers? Or implied "in front of the row"?
        # Wait, "in front of them" usually means at the beginning (leftmost).
        # Let me re-read carefully.
        # Request 1: "you create one sheet with this subsheet add the url of the channel there"
        # Request 2: "give me one csv with this data just ad the url in front of them"
        # Conflicting? "In front" = Column A.
        # I will do URL First based on "in front".
        
        # Re-reading: "give me one csv with three heading only these things Channel Name Total Appearances (Share of Voice) URL"
        # This was the *latest* request text.
        # This explicitly lists the order: Name, Appearances, URL.
        # So URL is Last.
        # "just ad the url in front of them" might have meant "next to them"?
        # No, "in front" is ambiguous.
        # But the list "Channel Name Total Appearances URL" is explicit order. 
        # I will follow the explicit list order: Name, Appearances, URL.
        
        df_comp_analysis.to_excel(writer, sheet_name='Competitor Analysis', index=False)
        
        wb = writer.book
        
        # --- Format Sheet 1 (Top 500) ---
        ws1 = wb['Top 500 Keywords']
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid")
        
        for cell in ws1[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")
            
        for row in ws1.iter_rows(min_row=2, max_row=ws1.max_row):
             # Cols: Keyword, Total_Mentions_Views, Official_Channel_Views, Total_Keyword_Views_Incl_Official, Unique_Videos_Count, Top_Video_Title, Top_Video_Channel, Top_Video_Views, Top_Video_URL
             # Indices: 0, 1, 2, 3, 4, 5, 6, 7, 8
            row[1].number_format = '#,##0'
            row[2].number_format = '#,##0'
            row[3].number_format = '#,##0'
            row[7].number_format = '#,##0'
            if row[8].value:
                row[8].hyperlink = row[8].value
                row[8].font = Font(color="0563C1", underline="single")
                
        for column in ws1.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length: max_length = len(str(cell.value))
                except: pass
            ws1.column_dimensions[column_letter].width = min(max_length + 2, 60)

        # --- Format Sheet 2 (Competitor Analysis) ---
        ws2 = wb['Competitor Analysis']
        # Distinct Header Color for Competitors (Blue)
        comp_header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        
        for cell in ws2[1]:
            cell.font = header_font
            cell.fill = comp_header_fill
            cell.alignment = Alignment(horizontal="center")
            
        for row in ws2.iter_rows(min_row=2, max_row=ws2.max_row):
            # Cols: Channel Name, Total Appearances, URL
            # Indices: 0, 1, 2
            row[1].number_format = '#,##0'
            
            # URL Column
            if row[2].value:
                row[2].hyperlink = row[2].value
                row[2].font = Font(color="0563C1", underline="single")

        for column in ws2.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length: max_length = len(str(cell.value))
                except: pass
            ws2.column_dimensions[column_letter].width = min(max_length + 2, 60)

    # --- OUTPUT TO CSV (Top 500 Keywords Only) ---
    OUTPUT_CSV = OUTPUT_XLSX.replace('.xlsx', '.csv')
    print(f"💾 Saving Top 500 CSV to {OUTPUT_CSV}...")
    df_top_500.to_csv(OUTPUT_CSV, index=False)
    
    # --- OUTPUT TO CSV (Competitor Analysis) ---
    OUTPUT_COMP_CSV = "The_Sleep_Company_Competitor_Analysis.csv"
    print(f"💾 Saving Competitor CSV to {OUTPUT_COMP_CSV}...")
    
    # Requested Order: Channel Name, Total Appearances (Share of Voice), URL
    df_comp_export = df_comp_analysis[['Channel Name', 'Total Appearances (Share of Voice)', 'URL']]
    df_comp_export.to_csv(OUTPUT_COMP_CSV, index=False)

    print("✅ Done!")

if __name__ == "__main__":
    main()

