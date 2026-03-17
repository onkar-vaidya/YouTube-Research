
import json
import pandas as pd
import os
import shutil

INPUT_JSON = "youtube_search_full_log.json"
OUTPUT_CSV = "all_keywords_all_videos.csv"

def main():
    print(f"🚀 Exporting ALL video rankings from {INPUT_JSON}...")
    
    # Snapshot to safely read while other script is running
    snapshot_file = "temp_snapshot_export.json"
    if os.path.exists(INPUT_JSON):
        shutil.copy(INPUT_JSON, snapshot_file)
    else:
        print(f"❌ {INPUT_JSON} not found!")
        return

    try:
        with open(snapshot_file, "r") as f:
            data = json.load(f)

        rows = []
        print(f"📊 Processing {len(data)} keywords...")

        for keyword, info in data.items():
            results = info.get("results", [])
            
            # If no results found for a keyword, add a placeholder row? 
            # Or just skip? User asked for "all videos 1 to 20".
            if not results:
                rows.append({
                    "Keyword": keyword,
                    "Rank": "",
                    "Video Title": "No results found",
                    "Channel": "",
                    "Views": "",
                    "Short?": "",
                    "Sleep Company Type": "",
                    "Video URL": ""
                })
                continue

            for result in results:
                is_short = result.get("url", "").find("/shorts/") != -1
                
                rows.append({
                    "Keyword": keyword,
                    "Rank": result.get("rank", ""),
                    "Video Title": result.get("title", ""),
                    "Channel": result.get("channel_name", ""),
                    "Views": result.get("views", ""),
                    "Short?": "Yes" if is_short else "No",
                    "Sleep Company Type": result.get("classification", ""),
                    "Video URL": result.get("url", "")
                })

        # Create DataFrame
        df = pd.DataFrame(rows)
        
        # Save to CSV
        print(f"💾 Saving {len(df)} rows to {OUTPUT_CSV}...")
        df.to_csv(OUTPUT_CSV, index=False)
        print("✅ Done!")

    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        if os.path.exists(snapshot_file):
            os.remove(snapshot_file)

if __name__ == "__main__":
    main()
