import pandas as pd
import json
import urllib.parse
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from collections import defaultdict

def apply_clean_style(ws):
    header_font = Font(bold=True)
    thin_border = Border(
        left=Side(style='thin', color='CCCCCC'), 
        right=Side(style='thin', color='CCCCCC'), 
        top=Side(style='thin', color='CCCCCC'), 
        bottom=Side(style='thin', color='CCCCCC')
    )
    
    # Style header if it exists
    if ws.max_row > 0:
        # Try to find headers (Overview sheet might have them scattered, but let's apply to generic)
        ws.auto_filter.ref = ws.dimensions
        
        for cell in ws[1]:
            cell.font = header_font
            
        for row in ws.iter_rows():
            for cell in row:
                cell.border = thin_border
                if isinstance(cell.value, str) and cell.value.startswith('=HYPERLINK'):
                    cell.font = Font(color='0563C1', underline='single')
            
    # Auto-fit columns
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                # Limit checking to first 100 rows for speed and to avoid massive columns
                if cell.row > 100:
                    break
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 70)
        ws.column_dimensions[column].width = adjusted_width

def extract_video_id(url):
    if not isinstance(url, str): return None
    if 'watch?v=' in url:
        return url.split('watch?v=')[1].split('&')[0]
    elif '/shorts/' in url:
        return url.split('/shorts/')[1].split('?')[0]
    return None

def main():
    print("=" * 60)
    print("📄 Generating Clean Final Report...")
    print("=" * 60)
    
    print("📂 Loading accurate stats...")
    videos_df = pd.read_excel('finance_videos_accurate_stats.xlsx', sheet_name='Videos')
    
    print("📂 Loading raw json to build keyword mappings...")
    with open('finance_browser_raw.json', 'r') as f:
        raw_data = json.load(f)
        
    video_to_keywords = defaultdict(set)
    channel_to_keywords = defaultdict(set)
    
    # Deduplicate Videos again just to be strictly 100% sure
    videos_df['video_id'] = videos_df['Video Link'].apply(extract_video_id)
    videos_df = videos_df.drop_duplicates(subset=['video_id']).copy()
    
    vid_to_views = dict(zip(videos_df['video_id'], videos_df['Accurate Views']))
    vid_to_channel = dict(zip(videos_df['video_id'], videos_df['Channel']))
    
    for item in raw_data:
        vid = item.get('video_id')
        kw = item.get('keyword')
        chan = item.get('channel')
        
        # If scraper didn't catch channel in raw, try to use the one compiled in xlsx
        if not chan or str(chan).strip() == '':
            chan = vid_to_channel.get(vid, '')
        else:
            chan = str(chan).split('\n')[0].strip()
            
        if vid and kw:
            video_to_keywords[vid].add(kw)
        if chan and kw:
            channel_to_keywords[chan].add(kw)

    # Calculate Keyword Views
    kw_agg = defaultdict(lambda: {'views': 0, 'video_count': 0})
    for vid, kws in video_to_keywords.items():
        v = vid_to_views.get(vid)
        if pd.isna(v) or v is None: v = 0
        for kw in kws:
            kw_agg[kw]['views'] += v
            kw_agg[kw]['video_count'] += 1
            
    kw_df = pd.DataFrame([
        {'Keyword': k, 'Total Views (from Videos)': v['views'], 'Video Count': v['video_count']}
        for k, v in kw_agg.items()
    ])
    kw_df = kw_df.sort_values(by='Total Views (from Videos)', ascending=False).reset_index(drop=True)
    kw_df.insert(0, 'Rank', range(1, len(kw_df) + 1))
    
    # Update Videos DataFrame with Keyword Counts
    videos_df['All Searched Keywords'] = videos_df['video_id'].apply(lambda v: ", ".join(list(video_to_keywords.get(v, []))))
    videos_df['Keyword Trigger Count'] = videos_df['video_id'].apply(lambda v: len(video_to_keywords.get(v, [])))
    
    # Excel Clickable formula for Videos
    videos_df['Video Link'] = videos_df['Video Link'].apply(lambda x: f'=HYPERLINK("{x}", "{x}")')
    
    # ── Channels ──
    vids_with_channel = videos_df[videos_df['Channel'].str.strip() != '']
    channels_df = vids_with_channel.groupby('Channel', as_index=False).agg(
        Total_Views=('Accurate Views', 'sum'),
        Video_Count=('video_id', 'count'),
        Avg_Views=('Accurate Views', 'mean'),
    )
    channels_df['Avg_Views'] = channels_df['Avg_Views'].fillna(0).round(0).astype(int)
    
    channels_df['Unique Keywords Reached'] = channels_df['Channel'].apply(lambda c: len(channel_to_keywords.get(c, [])))
    channels_df['Search Channel Link'] = channels_df['Channel'].apply(
        lambda c: f'=HYPERLINK("https://www.youtube.com/results?search_query={urllib.parse.quote(c)}", "Click to Search Channel")'
    )
    
    channels_df = channels_df.sort_values(by='Total_Views', ascending=False).reset_index(drop=True)
    channels_df.insert(0, 'Rank', range(1, len(channels_df) + 1))
    channels_df.rename(columns={
        'Total_Views': 'Total Video Views',
        'Video_Count': 'Number of Videos Ranked',
        'Avg_Views': 'Avg Views per Video'
    }, inplace=True)
    
    # Clean up Video DataFrame structure
    videos_df.drop(columns=['video_id', 'Keyword'], inplace=True, errors='ignore')
    videos_df = videos_df.sort_values(by='Accurate Views', ascending=False).reset_index(drop=True)
    videos_df['Rank'] = range(1, len(videos_df) + 1)
    
    # Re-order Video columns to make it pretty
    cols = ['Rank', 'Video Title', 'Channel', 'Accurate Views', 'Likes', 'Comments', 'Duration', 'Content Type', 'Video Link', 'Keyword Trigger Count', 'All Searched Keywords']
    videos_df = videos_df[[c for c in cols if c in videos_df.columns]]
    
    # ── Overview Sheet ──
    wb = Workbook()
    
    ws_over = wb.active
    ws_over.title = "Overview"
    
    # Summary Table
    ws_over.append(["GLOBAL SUMMARY"])
    ws_over.append(["Total Unique Videos", len(videos_df)])
    ws_over.append(["Total Unique Channels", len(channels_df)])
    ws_over.append(["Total Views across all tracked videos", float(videos_df['Accurate Views'].sum())])
    ws_over.append([])
    
    # Style the summary rows
    for r in range(1, 4):
        ws_over.cell(row=r, column=1).font = Font(bold=True)
    
    ws_over.append(["TOP 50 KEYWORDS BY TOTAL VIEWS"])
    for r in dataframe_to_rows(kw_df.head(50), index=False, header=True):
        ws_over.append(r)
        
    ws_over.append([])
    ws_over.append(["TOP 50 VIDEOS BY VIEWS"])
    for r in dataframe_to_rows(videos_df.head(50), index=False, header=True):
        ws_over.append(r)
        
    # Auto-fit columns in Overview
    for col in ws_over.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except: pass
        ws_over.column_dimensions[column].width = min(max_length + 2, 70)
        
    # Add other sheets
    print("🎬 Adding All Videos sheet...")
    ws_vid = wb.create_sheet(title="All Videos")
    for r in dataframe_to_rows(videos_df, index=False, header=True):
        ws_vid.append(r)
    apply_clean_style(ws_vid)
    
    print("📺 Adding All Channels sheet...")
    ws_chan = wb.create_sheet(title="All Channels")
    for r in dataframe_to_rows(channels_df, index=False, header=True):
        ws_chan.append(r)
    apply_clean_style(ws_chan)
    
    print("🔑 Adding All Keywords sheet...")
    ws_kw = wb.create_sheet(title="All Keywords")
    for r in dataframe_to_rows(kw_df, index=False, header=True):
        ws_kw.append(r)
    apply_clean_style(ws_kw)
    
    output_name = 'Finance_Final_Report_Clean.xlsx'
    wb.save(output_name)
    print(f"✨ Success! Saved final pristine report to: {output_name}")

if __name__ == '__main__':
    main()
