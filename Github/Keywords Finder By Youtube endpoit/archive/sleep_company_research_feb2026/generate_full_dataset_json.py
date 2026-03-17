import pandas as pd
import json
import os

INPUT_CSV = "sleep_company_consolidated_report.csv"
INPUT_METRICS = "video_metrics.json"
OUTPUT_JSON = "The_Sleep_Company_Full_Dataset_Fixed.json"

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
    print("🚀 Generating Full Dataset JSON with Metadata...")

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
    df_all['Exact Views'] = df_all['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('view_count', 0))
    df_all['Likes'] = df_all['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('like_count', 0))
    df_all['Comments'] = df_all['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('comment_count', 0))
    df_all['Published At'] = df_all['temp_id'].apply(lambda x: metrics_map.get(x, {}).get('published_at', '').split('T')[0])

    # 2. Fix Channel Names
    def fix_channel(row):
        vid = row['temp_id']
        api_channel = metrics_map.get(vid, {}).get('channel_title')
        if api_channel: return api_channel.strip()
        # Fallback to existing channel if API is missing
        return str(row['Channel']).strip()

    df_all['Channel'] = df_all.apply(fix_channel, axis=1)

    # Clean up temp cols
    df_all.drop(columns=['temp_id'], inplace=True)
    
    # Fill NaN values with None (null in JSON) or empty strings for cleaner JSON
    df_all = df_all.where(pd.notnull(df_all), None)

    # 3. Create JSON Structure
    
    field_metadata = {
        "Keyword": "The specific search term used on YouTube.",
        "Rank": "The position (1-20) where this video appeared in search results for the keyword.",
        "Video Title": "The title of the video.",
        "Channel": "The name of the channel that uploaded the video (Corrected using API data).",
        "Views String": "The human-readable view count string found initially (e.g., '2.2 lakh views').",
        "Published": "Approximate publish date string (e.g., '1 year ago').",
        "Video URL": "Direct link to the YouTube video.",
        "Video ID": "Unique identifier for the video extracted from the URL.",
        "Classification": "Category of the video content (e.g., Brand Mention, Competitor, Unrelated).",
        "Is Short": "Indicates if the video is a YouTube Short ('Yes'/'No').",
        "Top SC Rank": "The highest rank 'The Sleep Company' (official or mention) achieved for this keyword.",
        "Top SC Type": "The type of the best ranking SC content (OFFICIAL, OTHER_MENTION, NONE).",
        "Exact Views": "Precise integer view count fetched from YouTube API.",
        "Likes": "Total number of likes on the video.",
        "Comments": "Total number of comments on the video.",
        "Published At": "Exact publication date (YYYY-MM-DD) from YouTube API."
    }

    print("📦 Formatting JSON...")
    
    records = df_all.to_dict(orient='records')
    
    final_output = {
        "description": "Full dataset of YouTube search rankings for 'The Sleep Company' keywords.",
        "generated_at": pd.Timestamp.now().isoformat(),
        "field_definitions": field_metadata,
        "data_count": len(records),
        "data": records
    }

    # 4. Save to JSON
    print(f"💾 Saving to {OUTPUT_JSON}...")
    with open(OUTPUT_JSON, "w", encoding='utf-8') as f:
        json.dump(final_output, f, indent=4, default=str)

    print("✅ Done!")

if __name__ == "__main__":
    main()
