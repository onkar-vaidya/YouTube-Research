#!/usr/bin/env python3
"""
Fetch accurate Views, Likes, and Comments using YouTube Data API.
Batches requests 50 at a time for efficiency.
"""

import os
import sys
import time
import requests
import pandas as pd
from math import ceil
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

INPUT_FILE  = 'finance_videos_current.xlsx'
OUTPUT_FILE = 'finance_videos_accurate_stats.xlsx'

def extract_video_id(url):
    if not isinstance(url, str): return None
    if 'watch?v=' in url:
        return url.split('watch?v=')[1].split('&')[0]
    elif '/shorts/' in url:
        return url.split('/shorts/')[1].split('?')[0]
    return None

def style_sheet(ws, df, tab_color="1F6FEB"):
    # Reusing the clean styles from your other scripts
    header_fill = PatternFill("solid", fgColor="1E3A5F")
    alt_fill    = PatternFill("solid", fgColor="EEF4FF")
    header_font = Font(bold=True, color="FFFFFF", size=11, name="Calibri")
    body_font   = Font(size=10, name="Calibri")
    center      = Alignment(horizontal="center", vertical="center", wrap_text=False)
    left        = Alignment(horizontal="left",   vertical="center", wrap_text=False)
    thin        = Side(style="thin", color="C5D3E8")
    border      = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.sheet_properties.tabColor = tab_color

    for col_idx, col_name in enumerate(df.columns, 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.value     = col_name
        cell.font      = header_font
        cell.fill      = header_fill
        cell.alignment = center
        cell.border    = border

    for row_idx, row in enumerate(ws.iter_rows(min_row=2, max_row=ws.max_row+1), 1):
        fill = alt_fill if row_idx % 2 == 0 else None
        for cell in row:
            cell.font   = body_font
            cell.border = border
            if fill: cell.fill = fill
            if isinstance(cell.value, (int, float)): cell.alignment = center
            else: cell.alignment = left

    for col_idx, col_name in enumerate(df.columns, 1):
        col_letter = get_column_letter(col_idx)
        max_len = max(
            len(str(col_name)),
            df.iloc[:, col_idx - 1].astype(str).str.len().max() if len(df) > 0 else 0
        )
        ws.column_dimensions[col_letter].width = min(max_len + 4, 60)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

def main():
    print("=" * 60)
    print("📈 YouTube Data API Stats Fetcher")
    print("=" * 60)

    api_key = "AIzaSyALFo-nmWGq_ddLwzwvhgM98nxvaWVygVg"
    if not api_key:
        print("❌ API Key is required.")
        sys.exit(1)

    if not os.path.exists(INPUT_FILE):
        print(f"❌ Input file not found: {INPUT_FILE}")
        sys.exit(1)

    print(f"📂 Loading {INPUT_FILE}...")
    df = pd.read_excel(INPUT_FILE, sheet_name='Videos')
    
    # Temporarily extract ID to fetch
    df['video_id'] = df['Video Link'].apply(extract_video_id)
    unique_ids = df['video_id'].dropna().unique().tolist()
    
    print(f"🔍 Found {len(unique_ids):,} unique videos to process.")
    
    BATCH_SIZE = 50  # Max permitted by YouTube API
    total_batches = ceil(len(unique_ids) / BATCH_SIZE)
    
    stats_map = {}
    
    print(f"🚀 Fetching in {total_batches} batches of 50...")
    for i in range(total_batches):
        batch = unique_ids[i * BATCH_SIZE : (i + 1) * BATCH_SIZE]
        ids_param = ",".join(batch)
        
        url = f"https://www.googleapis.com/youtube/v3/videos?part=statistics&id={ids_param}&key={api_key}"
        
        try:
            resp = requests.get(url)
            data = resp.json()
            
            if 'error' in data:
                print(f"\n❌ API Error: {data['error']['message']}")
                print("Stopping early. Saving what we have so far...")
                break
                
            for item in data.get('items', []):
                vid = item['id']
                st = item.get('statistics', {})
                stats_map[vid] = {
                    'API Views': int(st.get('viewCount', 0)),
                    'Likes': int(st.get('likeCount', 0)),
                    'Comments': int(st.get('commentCount', 0))
                }
                
        except Exception as e:
            print(f"\n❌ Request failed on batch {i+1}: {e}")
        
        sys.stdout.write(f"\r✅ Batch {i+1}/{total_batches} completed.")
        sys.stdout.flush()
        
        # Small sleep just to be nice to the API rate limit
        time.sleep(0.1)
        
    print("\n\n🧩 Merging new accurate stats with existing data...")
    
    # Map the new data back into the DataFrame
    df['Accurate Views'] = df['video_id'].map(lambda x: stats_map.get(x, {}).get('API Views', None))
    df['Likes']          = df['video_id'].map(lambda x: stats_map.get(x, {}).get('Likes', None))
    df['Comments']       = df['video_id'].map(lambda x: stats_map.get(x, {}).get('Comments', None))
    
    # Drop the temporary column and the old estimated scraped Views
    df.drop(columns=['video_id', 'Views'], inplace=True, errors='ignore')
    
    # Reorder columns slightly so the new stats are together
    cols = ['Rank', 'Video Title', 'Channel', 'Accurate Views', 'Likes', 'Comments', 'Duration', 'Video Link', 'Keyword', 'Content Type']
    df = df[[c for c in cols if c in df.columns]]
    
    # Sort correctly by accurate views instead of old string views
    df.sort_values(by='Accurate Views', ascending=False, inplace=True, na_position='last')
    
    # Re-rank based on new order
    df['Rank'] = range(1, len(df) + 1)

    print(f"💾 Saving clean styled output to {OUTPUT_FILE}...")
    with pd.ExcelWriter(OUTPUT_FILE, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Videos')
        style_sheet(writer.sheets['Videos'], df, tab_color="1F6FEB")
        
    print("✨ All done! Data is fully updated and sorted by accurate API views.")

if __name__ == "__main__":
    main()
