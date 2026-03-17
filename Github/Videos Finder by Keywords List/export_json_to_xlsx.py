#!/usr/bin/env python3
"""
Export Finance Videos & Channels from Browser JSON to XLSX
"""

import json
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import re

INPUT_FILE     = 'finance_browser_raw.json'
OUT_VIDEOS     = 'finance_videos_current.xlsx'
OUT_CHANNELS   = 'finance_channels_current.xlsx'

def parse_views(views_text):
    if not isinstance(views_text, str): return 0
    vt = views_text.lower().replace(',' , '')
    match = re.search(r'([\d\.]+)\s*([km]?)', vt)
    if not match: return 0
    num = float(match.group(1))
    suffix = match.group(2)
    if suffix == 'k': num *= 1_000
    elif suffix == 'm': num *= 1_000_000
    return int(num)

def style_sheet(ws, df, tab_color="1F6FEB"):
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
    print("📊  Finance JSON to XLSX Exporter")
    print("=" * 60)

    try:
        with open(INPUT_FILE, 'r') as f:
            data = json.load(f)
    except Exception as e:
        print(f"❌ Error reading {INPUT_FILE}: {e}")
        return

    print(f"📂  Source: {INPUT_FILE}")
    print(f"    {len(data):,} items loaded")

    df = pd.DataFrame(data)
    if df.empty:
        print("Dataset is empty.")
        return
        
    df['Views Num'] = df['views_text'].apply(parse_views)
    
    # Clean up channel names (remove duplicated text from innerText newlines)
    df['channel'] = df['channel'].astype(str).str.split('\n').str[0].str.strip()

    # 1. VIDEOS XLSX
    print("\n🎬  Building videos sheet...")
    videos = (
        df[['title', 'channel', 'Views Num', 'duration', 'url', 'keyword', 'type', 'video_id']]
        .drop_duplicates(subset='video_id')
        .sort_values('Views Num', ascending=False)
        .reset_index(drop=True)
    )
    videos.drop(columns=['video_id'], inplace=True)
    videos.insert(0, 'Rank', range(1, len(videos) + 1))
    videos.rename(columns={
        'title': 'Video Title', 'channel': 'Channel', 'Views Num': 'Views', 
        'duration': 'Duration', 'url': 'Video Link', 'keyword': 'Keyword', 'type': 'Content Type'
    }, inplace=True)

    print(f"    {len(videos):,} unique videos")
    with pd.ExcelWriter(OUT_VIDEOS, engine='openpyxl') as writer:
        videos.to_excel(writer, index=False, sheet_name='Videos')
        style_sheet(writer.sheets['Videos'], videos, tab_color="1F6FEB")
    print(f"✅  Saved → {OUT_VIDEOS}")

    # 2. CHANNELS XLSX
    print("\n📺  Building channels sheet...")
    # Filter out empty channels (often shorts might not have channel if not scraped properly)
    unique_vids = df.drop_duplicates(subset='video_id')
    unique_vids = unique_vids[unique_vids['channel'].str.strip() != '']
    
    channels = (
        unique_vids
        .groupby('channel', as_index=False)
        .agg(
            Total_Views   = ('Views Num', 'sum'),
            Video_Count   = ('url', 'count'),
            Avg_Views     = ('Views Num', 'mean'),
            Max_Views     = ('Views Num', 'max'),
        )
        .sort_values('Total_Views', ascending=False)
        .reset_index(drop=True)
    )
    channels['Avg_Views'] = channels['Avg_Views'].round(0).astype(int)
    channels.insert(0, 'Rank', range(1, len(channels) + 1))

    channels.rename(columns={
        'channel':     'Channel Name',
        'Total_Views': 'Total Views',
        'Video_Count': 'Video Count',
        'Avg_Views':   'Avg Views per Video',
        'Max_Views':   'Best Video Views',
    }, inplace=True)

    print(f"    {len(channels):,} unique channels")
    with pd.ExcelWriter(OUT_CHANNELS, engine='openpyxl') as writer:
        channels.to_excel(writer, index=False, sheet_name='Channels')
        style_sheet(writer.sheets['Channels'], channels, tab_color="217346")
    print(f"✅  Saved → {OUT_CHANNELS}")

if __name__ == "__main__":
    main()
