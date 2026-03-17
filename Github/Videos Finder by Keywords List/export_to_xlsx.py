#!/usr/bin/env python3
"""
Export Finance Videos & Channels to XLSX
Generates two files:
  1. finance_videos_all.xlsx   — All unique videos, sorted by views (desc)
  2. finance_channels_all.xlsx — All unique channels, aggregated by total views
"""

import glob
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

INPUT_PATTERN  = 'finance_videos_*.csv'
OUT_VIDEOS     = 'finance_videos_all.xlsx'
OUT_CHANNELS   = 'finance_channels_all.xlsx'

# ── Helpers ───────────────────────────────────────────────────────────────────

def style_sheet(ws, df, tab_color="1F6FEB"):
    """Apply clean professional styling to a worksheet."""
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

    for row_idx, row in enumerate(ws.iter_rows(min_row=2, max_row=ws.max_row), 1):
        fill = alt_fill if row_idx % 2 == 0 else None
        for cell in row:
            cell.font   = body_font
            cell.border = border
            if fill:
                cell.fill = fill
            if isinstance(cell.value, (int, float)):
                cell.alignment = center
            else:
                cell.alignment = left

    # Auto-fit column widths (capped at 60)
    for col_idx, col_name in enumerate(df.columns, 1):
        col_letter = get_column_letter(col_idx)
        max_len = max(
            len(str(col_name)),
            df.iloc[:, col_idx - 1].astype(str).str.len().max() if len(df) > 0 else 0
        )
        ws.column_dimensions[col_letter].width = min(max_len + 4, 60)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def find_latest():
    files = sorted(glob.glob(INPUT_PATTERN), reverse=True)
    return files[0] if files else None


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("📊  Finance XLSX Exporter")
    print("=" * 60)

    src = find_latest()
    if not src:
        print(f"❌  No file matching '{INPUT_PATTERN}' found."); return

    print(f"📂  Source: {src}")
    df = pd.read_csv(src)
    print(f"    {len(df):,} rows loaded")

    df['Views'] = pd.to_numeric(df['Views'], errors='coerce').fillna(0).astype(int)

    # ── 1. VIDEOS XLSX ────────────────────────────────────────────────────────
    print("\n🎬  Building videos sheet...")
    videos = (
        df[['Video Title', 'Channel', 'Channel URL', 'Views', 'Duration', 'Video Link', 'Keyword']]
        .drop_duplicates(subset='Video Link')
        .sort_values('Views', ascending=False)
        .reset_index(drop=True)
    )
    videos.insert(0, 'Rank', range(1, len(videos) + 1))

    print(f"    {len(videos):,} unique videos")
    with pd.ExcelWriter(OUT_VIDEOS, engine='openpyxl') as writer:
        videos.to_excel(writer, index=False, sheet_name='Videos')
        style_sheet(writer.sheets['Videos'], videos, tab_color="1F6FEB")

    print(f"✅  Saved → {OUT_VIDEOS}")

    # ── 2. CHANNELS XLSX ──────────────────────────────────────────────────────
    print("\n📺  Building channels sheet...")
    unique_vids = df.drop_duplicates(subset='Video Link')

    channels = (
        unique_vids
        .groupby('Channel', as_index=False)
        .agg(
            Channel_URL   = ('Channel URL', 'first'),
            Total_Views   = ('Views', 'sum'),
            Video_Count   = ('Video Link', 'count'),
            Avg_Views     = ('Views', 'mean'),
            Max_Views     = ('Views', 'max'),
        )
        .sort_values('Total_Views', ascending=False)
        .reset_index(drop=True)
    )
    channels['Avg_Views'] = channels['Avg_Views'].round(0).astype(int)
    channels.insert(0, 'Rank', range(1, len(channels) + 1))

    # Rename columns nicely
    channels.rename(columns={
        'Channel':     'Channel Name',
        'Channel_URL': 'Channel URL',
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

    print("\n" + "=" * 60)
    print(f"🎬  Videos:   {len(videos):,}  →  {OUT_VIDEOS}")
    print(f"📺  Channels: {len(channels):,}  →  {OUT_CHANNELS}")
    print("=" * 60)
    print("✨  Done!")


if __name__ == "__main__":
    main()
