#!/usr/bin/env python3
"""
Finance Niche — Top Videos & Channels Analyzer
Reads the fetched finance_videos_*.csv and outputs:
  1. Top 100 highest-viewed VIDEOS
  2. Top 100 highest-viewed CHANNELS (by total views across all their videos)
"""

import os
import glob
import pandas as pd

# ── CONFIG ────────────────────────────────────────────────────────────────────
INPUT_PATTERN = 'finance_videos_*.csv'   # matches all fetched output files
TOP_N = 100
OUTPUT_VIDEOS   = 'finance_top_videos.csv'
OUTPUT_CHANNELS = 'finance_top_channels.csv'
# ─────────────────────────────────────────────────────────────────────────────

def find_latest_file():
    files = sorted(glob.glob(INPUT_PATTERN), reverse=True)
    if not files:
        return None
    return files[0]   # most recent

def main():
    print("=" * 60)
    print("📊  Finance Niche — Top Videos & Channels")
    print("=" * 60)

    input_file = find_latest_file()
    if not input_file:
        print(f"❌  No file matching '{INPUT_PATTERN}' found.")
        print("    Run fetch_videos_by_keywords.py first.")
        return

    print(f"📂  Reading: {input_file}")
    df = pd.read_csv(input_file)
    print(f"    Loaded {len(df):,} rows, {df['Video Title'].nunique():,} unique videos")

    # Normalise views column (may be 0 or missing)
    df['Views'] = pd.to_numeric(df['Views'], errors='coerce').fillna(0).astype(int)

    # ── 1. TOP VIDEOS ─────────────────────────────────────────────────────────
    top_videos = (
        df[['Video Title', 'Channel', 'Views', 'Video Link', 'Duration', 'Keyword']]
        .drop_duplicates(subset='Video Link')
        .sort_values('Views', ascending=False)
        .head(TOP_N)
        .reset_index(drop=True)
    )
    top_videos.index += 1   # rank starts at 1
    top_videos.index.name = 'Rank'
    top_videos.to_csv(OUTPUT_VIDEOS)
    print(f"\n🏆  Top {TOP_N} Videos saved → {OUTPUT_VIDEOS}")
    print(top_videos[['Video Title', 'Channel', 'Views']].head(10).to_string())

    # ── 2. TOP CHANNELS ───────────────────────────────────────────────────────
    top_channels = (
        df.drop_duplicates(subset='Video Link')
          .groupby('Channel', as_index=False)
          .agg(
              Total_Views=('Views', 'sum'),
              Video_Count=('Video Link', 'count'),
              Avg_Views=('Views', 'mean'),
          )
          .sort_values('Total_Views', ascending=False)
          .head(TOP_N)
          .reset_index(drop=True)
    )
    top_channels['Avg_Views'] = top_channels['Avg_Views'].round(0).astype(int)
    top_channels.index += 1
    top_channels.index.name = 'Rank'
    top_channels.to_csv(OUTPUT_CHANNELS)
    print(f"\n🏆  Top {TOP_N} Channels saved → {OUTPUT_CHANNELS}")
    print(top_channels[['Channel', 'Total_Views', 'Video_Count', 'Avg_Views']].head(10).to_string())

    print("\n✅  Done!")

if __name__ == "__main__":
    main()
