"""
Prepare data for Google AI Studio Gap Analysis
This script combines Pain Points, Solutions, and Video data into a format suitable for AI analysis
"""

import pandas as pd
import json

# File paths
HOME_DECOR_PAIN_POINTS = "Analyze /Home Decor Research YT - Pain Points.csv"
HOME_DECOR_SOLUTIONS = "Analyze /Home Decor Research YT - Problems And Solutions.csv"
HOME_DECOR_VIDEOS = "Analyze /Home Decor Research YT - Top Videos Of These Channels.csv"

SLEEP_PAIN_POINTS = "Analyze /Sleep and Posture Research YT - Pain Points.csv"
SLEEP_SOLUTIONS = "Analyze /Sleep and Posture Research YT - Problems and solutions.csv"
SLEEP_VIDEOS = "Analyze /sleep_posture_all_videos.csv"

def prepare_gap_analysis_data(pain_points_file, solutions_file, videos_file, niche_name):
    """
    Prepare gap analysis data by combining pain points, solutions, and video data
    """
    # Read pain points
    pain_df = pd.read_csv(pain_points_file)
    pain_points_list = pain_df.iloc[:, 0].dropna().tolist()
    
    # Read solutions 
    solutions_df = pd.read_csv(solutions_file)
    solutions_list = []
    
    for idx, row in solutions_df.iterrows():
        if pd.notna(row.iloc[0]) and pd.notna(row.iloc[1]):
            solutions_list.append({
                "problem": str(row.iloc[0]),
                "solutions": str(row.iloc[1])
            })
    
    # Read video data
    videos_df = pd.read_csv(videos_file)
    videos_list = []
    
    # Determine which columns to use based on the CSV structure
    if 'Video Title' in videos_df.columns:
        title_col = 'Video Title'
        url_col = 'Video Link'
        views_col = 'Views'
    else:
        # Use first few columns if headers not matched
        title_col = videos_df.columns[0]
        url_col = videos_df.columns[3] if len(videos_df.columns) > 3 else videos_df.columns[1]
        views_col = videos_df.columns[2] if len(videos_df.columns) > 2 else None
    
    for idx, row in videos_df.iterrows():
        if pd.notna(row.get(title_col)) and pd.notna(row.get(url_col)):
            video_entry = {
                "title": str(row.get(title_col)),
                "url": str(row.get(url_col))
            }
            if views_col and pd.notna(row.get(views_col)):
                video_entry["views"] = str(row.get(views_col))
            videos_list.append(video_entry)
    
    # Create final JSON structure
    output_data = {
        "niche": niche_name,
        "pain_points": pain_points_list,
        "existing_solutions": solutions_list,
        "all_videos": videos_list
    }
    
    return output_data, len(pain_points_list), len(solutions_list), len(videos_list)

# Process Home Decor
print("🔄 Preparing data for Gap Analysis...\n")
print("📦 Processing Home Decor data...")
home_decor_data, hd_pain_count, hd_sol_count, hd_video_count = prepare_gap_analysis_data(
    HOME_DECOR_PAIN_POINTS, 
    HOME_DECOR_SOLUTIONS,
    HOME_DECOR_VIDEOS,
    "Home Decor"
)

# Process Sleep & Posture
print("😴 Processing Sleep & Posture data...")
sleep_data, sp_pain_count, sp_sol_count, sp_video_count = prepare_gap_analysis_data(
    SLEEP_PAIN_POINTS, 
    SLEEP_SOLUTIONS,
    SLEEP_VIDEOS,
    "Sleep & Posture"
)

# Write to JSON files
with open("home_decor_gap_analysis_input.json", "w", encoding="utf-8") as f:
    json.dump(home_decor_data, f, indent=2, ensure_ascii=False)
print(f"✅ Created: home_decor_gap_analysis_input.json")
print(f"   - Pain Points: {hd_pain_count}")
print(f"   - Solutions: {hd_sol_count}")
print(f"   - All Videos: {hd_video_count}")


with open("sleep_posture_gap_analysis_input.json", "w", encoding="utf-8") as f:
    json.dump(sleep_data, f, indent=2, ensure_ascii=False)
print(f"✅ Created: sleep_posture_gap_analysis_input.json")
print(f"   - Pain Points: {sp_pain_count}")
print(f"   - Solutions: {sp_sol_count}")
print(f"   - All Videos: {sp_video_count}")


# Print summary statistics
print("\n" + "="*60)
print("📊 SUMMARY STATISTICS")
print("="*60 + "\n")

print(f"🏠 HOME DECOR:")
print(f"   Total Pain Points: {hd_pain_count}")
print(f"   Total Solution Videos: {hd_sol_count}")
print(f"   Total Videos in Database: {hd_video_count}")
print(f"   Ratio: 1 solution per {hd_pain_count/hd_sol_count:.1f} pain points")

print(f"\n😴 SLEEP & POSTURE:")
print(f"   Total Pain Points: {sp_pain_count}")
print(f"   Total Solution Videos: {sp_sol_count}")
print(f"   Total Videos in Database: {sp_video_count}")
print(f"   Ratio: 1 solution per {sp_pain_count/sp_sol_count:.1f} pain points")

print("\n" + "="*60)
print("✅ Data preparation complete!")
print("="*60 + "\n")

print("📋 NEXT STEPS:")
print("1. Open Google AI Studio (https://aistudio.google.com)")
print("2. Create a new prompt")
print("3. Copy the prompt from the niche-specific prompt file")
print("4. Upload the corresponding JSON file")
print("5. Run the analysis and save the CSV output!")
