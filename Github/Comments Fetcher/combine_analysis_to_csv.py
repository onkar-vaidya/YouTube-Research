import json
import os
import csv
import glob
import re
from urllib.parse import urlparse, parse_qs

OUTPUT_DIR = "output"
CSV_INPUT = "sleep_content_opportunities.csv"
CSV_OUTPUT = "final_analysis.csv"

def extract_video_id(url):
    """Extracts video ID from a YouTube URL."""
    try:
        if "v=" in url:
            return parse_qs(urlparse(url).query)['v'][0]
        elif "youtu.be" in url:
            return url.split("/")[-1]
    except:
        return None
    return None

def format_list(item):
    """Formats a list into a readable string (bullet points)."""
    if isinstance(item, list):
        return "\n".join([f"- {i}" for i in item])
    return str(item)

def main():
    # 1. Map Video IDs to Links
    id_to_link = {}
    if os.path.exists(CSV_INPUT):
        print(f"Reading {CSV_INPUT} for link mapping...")
        with open(CSV_INPUT, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                link = row.get("video_link", "")
                vid_id = extract_video_id(link)
                if vid_id:
                    id_to_link[vid_id] = link
    else:
        print(f"Warning: {CSV_INPUT} not found. Links will be missing.")

    # 2. Process Output Files
    analysis_files = glob.glob(os.path.join(OUTPUT_DIR, "*.txt"))
    print(f"Found {len(analysis_files)} analysis files in {OUTPUT_DIR}")

    all_analyses = []

    for file_path in analysis_files:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read().strip()
            
            # --- 1. CLEANUP & SYNTAX FIXES ---
            
            # Handle markdown wrapping
            if content.startswith("```json"):
                content = content.replace("```json", "").replace("```", "").strip()
            elif content.startswith("```"):
                content = content.replace("```", "").strip()
                
            # FIX: Missing closing list bracket before "pain_points" or "exact_quote_examples"
            # Pattern: "string_item" [comma?] [whitespace] "key":
            # We want to remove the comma (if present) and insert `],`
            content = re.sub(r'(\"[^\"]+\")\s*,?(\s+)(\"pain_points\":)', r'\1\n      ],\2\3', content)
            content = re.sub(r'(\"[^\"]+\")\s*,?(\s+)(\"exact_quote_examples\":)', r'\1\n      ],\2\3', content)
            
            # FIX: Invalid "comments": [ wrapper followed by keys (e.g. "comments_count":)
            # We remove "comments": [ line.
            content = re.sub(r'\"comments\":\s*\[\s*\n\s*(\"comments_count\":)', r'\1', content)
            
            # FIX: The lingering closing ] from the invalid wrapper
            # It usually appears as `    ]` followed by `    },`
            # We remove it if it's strictly `\s*]\s*` followed by `\s*},`
            # And to be safe, we check if the previous char was } or " (end of valid value)
            # Actually, in the broken file, previous was "other_insights": "..." so previous is "
            # Strings don't end with ]
            content = re.sub(r'(\"other_insights\":\s*\".*?\")\s*\]\s*(\},)', r'\1\n\2', content, flags=re.DOTALL)

            try:
                data = json.loads(content)
            except json.JSONDecodeError as e:
                print(f"Error decoding JSON in {file_path}: {e}")
                # Fallback: Print snippet around error
                error_idx = e.pos
                start = max(0, error_idx - 50)
                end = min(len(content), error_idx + 50)
                print(f"Context: {content[start:end]}")
                continue
            
            # --- 2. EXTRACT & NORMALIZE DATA ---
            
            for item in data.get("video_analyses", []):
                vid_id = item.get("video_id")
                link = id_to_link.get(vid_id, f"https://www.youtube.com/watch?v={vid_id}")
                
                # Handling Schema Issues (e.g. 'comments' list instead of 'repetitive_questions')
                rep_questions = item.get("repetitive_questions", [])
                if not rep_questions and isinstance(item.get("comments"), list):
                    # Check if it looks like questions (strings)
                    if item.get("comments") and isinstance(item["comments"][0], str):
                        rep_questions = item.get("comments")
                
                # Handling Missing Counts
                count = item.get("comments_count", 0)
                
                analysis_row = {
                    "Video Link": link,
                    "Comments Count": count,
                    "Repetitive Questions": format_list(rep_questions),
                    "Pain Points": format_list(item.get("pain_points", [])),
                    "Exact Quotes": format_list(item.get("exact_quote_examples", [])),
                    "Other Insights": item.get("other_insights", "")
                }
                all_analyses.append(analysis_row)
                
        except Exception as e:
            print(f"Error processing {file_path}: {e}")

    # 3. Write to CSV
    if all_analyses:
        headers = ["Video Link", "Comments Count", "Repetitive Questions", "Pain Points", "Exact Quotes", "Other Insights"]
        
        print(f"Writing {len(all_analyses)} rows to {CSV_OUTPUT}...")
        with open(CSV_OUTPUT, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            writer.writerows(all_analyses)
        
        print("Done.")
    else:
        print("No analysis data found to write.")

if __name__ == "__main__":
    main()
