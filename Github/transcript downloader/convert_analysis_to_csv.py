
import json
import csv
import os

INPUT_FILE = "1.txt"
OUTPUT_JSON = "final_video_analysis.json"
OUTPUT_CSV = "final_video_analysis.csv"

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found.")
        return

    try:
        # Load AI Output
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            ai_data = json.load(f)
            
        print(f"Loaded {len(ai_data)} items from {INPUT_FILE}")
        
        # Save as proper JSON (Formatted)
        with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
            json.dump(ai_data, f, indent=2, ensure_ascii=False)
        
        # Save as CSV
        with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            # Header
            writer.writerow(["Video Link", "Title", "Topic", "Problem Solved", "Key Solutions"])
            
            for item in ai_data:
                # Direct Video ID from JSON
                vid = item.get("video_id")
                if vid:
                    video_url = f"https://www.youtube.com/watch?v={vid}"
                else:
                    video_url = "UNKNOWN_ID"
                
                # Format list as bullet points string
                solutions = item.get("key_solutions", [])
                if isinstance(solutions, list):
                    solutions = "\n".join([f"- {s}" for s in solutions])
                else:
                    solutions = str(solutions)
                
                writer.writerow([
                    video_url,
                    item.get("title"),
                    item.get("topic"),
                    item.get("problem_solved"),
                    solutions
                ])
                
        print(f"Success! Created {OUTPUT_CSV} from JSON input")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
