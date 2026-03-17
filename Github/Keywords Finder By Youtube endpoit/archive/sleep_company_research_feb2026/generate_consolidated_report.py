
import json
import pandas as pd
import os

INPUT_JSON = "youtube_search_full_log.json"
OUTPUT_CSV = "sleep_company_consolidated_report.csv"

def main():
    if not os.path.exists(INPUT_JSON):
        print(f"❌ Input file {INPUT_JSON} not found.")
        return

    print(f"📂 Loading {INPUT_JSON}...")
    try:
        with open(INPUT_JSON, "r") as f:
            data = json.load(f)
    except Exception as e:
        print(f"❌ Error reading JSON: {e}")
        return

    print(f"🔍 Processing {len(data)} keywords...")
    
    rows = []
    
    for keyword, info in data.items():
        results = info.get("results", [])
        
        for r in results:
            # Classification logic check
            classification = r.get("classification", "UNRELATED")
            
            # Determine if Short
            is_short = "Yes" if ("/shorts/" in r.get("url", "") or r.get("classification") == "SHORTS") else "No"
            
            row = {
                "Keyword": keyword,
                "Rank": r.get("rank"),
                "Video Title": r.get("title", ""),
                "Channel": r.get("channel_name", ""),
                "Views String": r.get("views", ""),
                "Published": r.get("published", ""),
                "Video URL": r.get("url", ""),
                "Video ID": r.get("video_id") or r.get("id", ""),
                "Classification": classification,
                "Is Short": is_short,
                "Top SC Rank": r.get("rank") if classification in ("OFFICIAL", "OTHER_MENTION") else "", # Keep for compatibility/filtering
                "Top SC Type": classification if classification in ("OFFICIAL", "OTHER_MENTION") else ""
            }
            rows.append(row)

    # Create DataFrame
    print(f"📊 Creating DataFrame with {len(rows)} rows...")
    df = pd.DataFrame(rows)
    
    # Sort: Keyword, then Rank
    df = df.sort_values(by=["Keyword", "Rank"])
    
    print(f"💾 Saving to {OUTPUT_CSV}...")
    df.to_csv(OUTPUT_CSV, index=False)
    print("✅ Done!")

if __name__ == "__main__":
    main()
