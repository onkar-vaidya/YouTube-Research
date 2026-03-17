#!/usr/bin/env python3
"""
Master Report Builder
1. Reads the current exported videos.
2. Uses YouTube Data API to fetch EXACT Views, Likes, Comments, Channel Names, and Channel IDs for all videos.
3. Uses YouTube Data API to fetch Subscriber Counts for those channels.
4. Builds a pristine, perfectly formatted Master Excel file with clickable links, no missing channel names, and accurate stats.
"""

import os
import sys
import time
import json
import urllib.parse
import requests
import pandas as pd
from math import ceil
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
import concurrent.futures


INPUT_VIDEOS = 'finance_videos_current.xlsx'
INPUT_JSON   = 'finance_browser_raw.json'
OUTPUT_FILE  = 'Finance_Master_Report.xlsx'
API_KEY      = "AIzaSyALFo-nmWGq_ddLwzwvhgM98nxvaWVygVg"

def extract_video_id(url):
    if not isinstance(url, str): return None
    if 'watch?v=' in url:
        return url.split('watch?v=')[1].split('&')[0]
    elif '/shorts/' in url:
        return url.split('/shorts/')[1].split('?')[0]
    return None

def apply_clean_style(ws, freeze_top=True):
    header_font = Font(bold=True, color="FFFFFF", size=11, name="Calibri")
    header_fill = PatternFill("solid", fgColor="1E3A5F")
    thin_border = Border(
        left=Side(style='thin', color='CCCCCC'), 
        right=Side(style='thin', color='CCCCCC'), 
        top=Side(style='thin', color='CCCCCC'), 
        bottom=Side(style='thin', color='CCCCCC')
    )
    
    if ws.max_row > 0:
        if freeze_top:
            ws.auto_filter.ref = ws.dimensions
            ws.freeze_panes = "A2"
            
        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")
            
        for row_idx, row in enumerate(ws.iter_rows(min_row=2)):
            fill = PatternFill("solid", fgColor="EEF4FF") if row_idx % 2 == 1 else None
            for cell in row:
                cell.border = thin_border
                if fill:
                    cell.fill = fill
                if isinstance(cell.value, (int, float)):
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                elif isinstance(cell.value, str) and cell.value.startswith('=HYPERLINK'):
                    cell.font = Font(color='0563C1', underline='single', name="Calibri", size=10)
                    cell.alignment = Alignment(horizontal="left", vertical="center")
                else:
                    cell.font = Font(name="Calibri", size=10)
                    cell.alignment = Alignment(horizontal="left", vertical="center")
                    
    # Auto-fit columns
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if cell.row > 100:
                    break
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 60)
        ws.column_dimensions[column].width = adjusted_width

def main():
    print("=" * 60)
    print("🚀 Master YouTube API Fetcher & Report Builder")
    print("=" * 60)

    if not os.path.exists(INPUT_VIDEOS):
        print(f"❌ Input file not found: {INPUT_VIDEOS}")
        sys.exit(1)

    print(f"📂 Loading videos from {INPUT_VIDEOS}...")
    df = pd.read_excel(INPUT_VIDEOS, sheet_name='Videos')
    df['video_id'] = df['Video Link'].apply(extract_video_id)
    unique_ids = df['video_id'].dropna().unique().tolist()
    
    print(f"🔍 Found {len(unique_ids):,} unique videos. Fetching API stats...")
    
    BATCH_SIZE = 50
    total_batches = ceil(len(unique_ids) / BATCH_SIZE)
    
    video_api_data = {}
    channel_ids = set()
    
    video_batches = [unique_ids[i * BATCH_SIZE : (i + 1) * BATCH_SIZE] for i in range(total_batches)]
    
    def fetch_video_batch(batch):
        ids_param = ",".join(batch)
        url = f"https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics&id={ids_param}&key={API_KEY}"
        try:
            resp = requests.get(url)
            return resp.json().get('items', [])
        except:
            return []

    print(f"🚀 Fetching {len(unique_ids):,} videos concurrently (batches of 50)...")
    completed_vids = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=15) as executor:
        for items in executor.map(fetch_video_batch, video_batches):
            completed_vids += 1
            sys.stdout.write(f"\r✅ Videos: Batch {completed_vids}/{total_batches} completed.")
            sys.stdout.flush()
            for item in items:
                vid = item['id']
                st = item.get('statistics', {})
                sn = item.get('snippet', {})
                cid = sn.get('channelId', '')
                video_api_data[vid] = {
                    'Views': int(st.get('viewCount', 0)),
                    'Likes': int(st.get('likeCount', 0)),
                    'Comments': int(st.get('commentCount', 0)),
                    'Channel Title': sn.get('channelTitle', ''),
                    'Channel ID': cid
                }
                if cid:
                    channel_ids.add(cid)

    print(f"\n\n🔍 Found {len(channel_ids):,} unique channels. Fetching Subscriber counts concurrently...")
    channel_ids = list(channel_ids)
    total_chan_batches = ceil(len(channel_ids) / BATCH_SIZE)
    channel_api_data = {}
    
    channel_batches = [channel_ids[i * BATCH_SIZE : (i + 1) * BATCH_SIZE] for i in range(total_chan_batches)]

    def fetch_channel_batch(batch):
        ids_param = ",".join(batch)
        url = f"https://www.googleapis.com/youtube/v3/channels?part=statistics&id={ids_param}&key={API_KEY}"
        try:
            resp = requests.get(url)
            return resp.json().get('items', [])
        except:
            return []

    completed_chans = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=15) as executor:
        for items in executor.map(fetch_channel_batch, channel_batches):
            completed_chans += 1
            sys.stdout.write(f"\r✅ Channels: Batch {completed_chans}/{total_chan_batches} completed.")
            sys.stdout.flush()
            for item in items:
                cid = item['id']
                st = item.get('statistics', {})
                channel_api_data[cid] = {
                    'Subscribers': int(st.get('subscriberCount', 0)),
                    'Total Channel Views': int(st.get('viewCount', 0))
                }

    print("\n\n🧩 Merging all data together...")
    
    # Merge Video data
    df['Accurate Views'] = df['video_id'].map(lambda x: video_api_data.get(x, {}).get('Views', 0))
    df['Likes']          = df['video_id'].map(lambda x: video_api_data.get(x, {}).get('Likes', 0))
    df['Comments']       = df['video_id'].map(lambda x: video_api_data.get(x, {}).get('Comments', 0))
    
    # Overwrite Channel Name with highly accurate API Channel Title
    df['API Channel'] = df['video_id'].map(lambda x: video_api_data.get(x, {}).get('Channel Title', ''))
    # Fill in blanks in original channel col with API col
    df['Channel'] = df.apply(lambda row: row['API Channel'] if pd.notna(row['API Channel']) and str(row['API Channel']).strip() != '' else row['Channel'], axis=1)
    
    # Channel ID & Link
    df['Channel ID'] = df['video_id'].map(lambda x: video_api_data.get(x, {}).get('Channel ID', ''))
    df['Channel Link'] = df['Channel ID'].apply(lambda cid: f'=HYPERLINK("https://www.youtube.com/channel/{cid}", "View Channel")' if str(cid).strip() != '' else '')
    
    # Subscribers & Total Channel Views
    df['Subscribers'] = df['Channel ID'].map(lambda cid: channel_api_data.get(cid, {}).get('Subscribers', 0))
    df['Total Channel Views'] = df['Channel ID'].map(lambda cid: channel_api_data.get(cid, {}).get('Total Channel Views', 0))

    # Keywords Mapping
    print("📂 Loading raw json to build keyword mappings...")
    try:
        with open(INPUT_JSON, 'r') as f:
            raw_data = json.load(f)
    except:
        raw_data = []

    video_to_keywords = defaultdict(set)
    channel_to_keywords = defaultdict(set)
    for item in raw_data:
        vid = item.get('video_id')
        kw = item.get('keyword')
        if vid and kw:
            video_to_keywords[vid].add(kw)
            
    df['All Searched Keywords'] = df['video_id'].apply(lambda v: ", ".join(list(video_to_keywords.get(v, []))))
    df['Keyword Trigger Count'] = df['video_id'].apply(lambda v: len(video_to_keywords.get(v, [])))

    # Process Channels
    for _, row in df.iterrows():
        cid = row['Channel ID']
        if cid and str(cid).strip() != '':
            for kw in video_to_keywords.get(row['video_id'], []):
                channel_to_keywords[cid].add(kw)

    # ── Channel Aggregation ──
    vids_with_channel = df[df['Channel ID'].str.strip() != '']
    channels_df = vids_with_channel.groupby(['Channel ID', 'Channel'], as_index=False).agg(
        Ranked_Videos_Total_Views=('Accurate Views', 'sum'),
        Video_Count=('video_id', 'count'),
        Avg_Views=('Accurate Views', 'mean'),
        Subscribers=('Subscribers', 'first'),
        Total_Channel_Views=('Total Channel Views', 'first')
    )
    channels_df['Avg_Views'] = channels_df['Avg_Views'].fillna(0).round(0).astype(int)
    channels_df['Unique Keywords Reached'] = channels_df['Channel ID'].apply(lambda cid: len(channel_to_keywords.get(cid, [])))
    channels_df['Channel Link'] = channels_df['Channel ID'].apply(lambda cid: f'=HYPERLINK("https://www.youtube.com/channel/{cid}", "View Channel")')
    
    channels_df = channels_df.sort_values(by='Ranked_Videos_Total_Views', ascending=False).reset_index(drop=True)
    channels_df.insert(0, 'Rank', range(1, len(channels_df) + 1))
    channels_df.rename(columns={
        'Ranked_Videos_Total_Views': 'Ranked Video Views (from Scrape)',
        'Total_Channel_Views': 'Total Channel Views (All Time)',
        'Video_Count': 'Number of Videos Ranked',
        'Avg_Views': 'Avg Views per Video'
    }, inplace=True)
    channels_df.drop(columns=['Channel ID'], inplace=True, errors='ignore')

    # Calculate Keyword Views
    kw_agg = defaultdict(lambda: {'views': 0, 'video_count': 0})
    for vid, kws in video_to_keywords.items():
        v = video_api_data.get(vid, {}).get('Views', 0)
        for kw in kws:
            kw_agg[kw]['views'] += v
            kw_agg[kw]['video_count'] += 1
            
    kw_df = pd.DataFrame([
        {'Keyword': k, 'Total Views (from Videos)': v['views'], 'Video Count': v['video_count']}
        for k, v in kw_agg.items()
    ])
    kw_df = kw_df.sort_values(by='Total Views (from Videos)', ascending=False).reset_index(drop=True)
    kw_df.insert(0, 'Rank', range(1, len(kw_df) + 1))

    # Clean Video df
    df['Video Link'] = df['Video Link'].apply(lambda x: f'=HYPERLINK("{x}", "Watch Video")' if pd.notna(x) else '')
    df.drop(columns=['video_id', 'Keyword', 'Views', 'Rank', 'API Channel', 'Channel ID'], inplace=True, errors='ignore')
    df = df.sort_values(by='Accurate Views', ascending=False).reset_index(drop=True)
    df.insert(0, 'Rank', range(1, len(df) + 1))
    
    # Re-order Video columns
    cols = ['Rank', 'Video Title', 'Channel', 'Subscribers', 'Total Channel Views', 'Accurate Views', 'Likes', 'Comments', 'Duration', 'Content Type', 'Video Link', 'Channel Link', 'Keyword Trigger Count', 'All Searched Keywords']
    df = df[[c for c in cols if c in df.columns]]

    # ── BUILD EXCEL ──
    print(f"💾 Saving clean styled output to {OUTPUT_FILE}...")
    wb = Workbook()
    
    ws_over = wb.active
    ws_over.title = "Overview"
    
    ws_over.append(["GLOBAL SUMMARY"])
    ws_over.append(["Total Unique Videos", len(df)])
    ws_over.append(["Total Unique Channels", len(channels_df)])
    ws_over.append(["Total Views across all tracked videos", float(df['Accurate Views'].sum())])
    ws_over.append([])
    
    for r in range(1, 4):
        ws_over.cell(row=r, column=1).font = Font(bold=True)
    
    ws_over.append(["TOP 50 KEYWORDS BY TOTAL VIEWS"])
    for r in dataframe_to_rows(kw_df.head(50), index=False, header=True):
        ws_over.append(r)
    ws_over.append([])
    ws_over.append(["TOP 50 VIDEOS BY VIEWS"])
    for r in dataframe_to_rows(df.head(50), index=False, header=True):
        ws_over.append(r)
        
    apply_clean_style(ws_over, freeze_top=False)
    
    ws_vid = wb.create_sheet(title="All Videos")
    for r in dataframe_to_rows(df, index=False, header=True): ws_vid.append(r)
    apply_clean_style(ws_vid)
    
    ws_chan = wb.create_sheet(title="All Channels")
    for r in dataframe_to_rows(channels_df, index=False, header=True): ws_chan.append(r)
    apply_clean_style(ws_chan)
    
    ws_kw = wb.create_sheet(title="All Keywords")
    for r in dataframe_to_rows(kw_df, index=False, header=True): ws_kw.append(r)
    apply_clean_style(ws_kw)
    
    wb.save(OUTPUT_FILE)
    print(f"✨ All done! Perfect master file saved to: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
