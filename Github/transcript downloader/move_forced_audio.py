
import csv
import os
import shutil

INPUT_CSV = "aade9f3f-50ea-48b3-b716-8df654691ecd"
SOURCE_DIR = "Clean_Emma_Transcriber/Emma_Audio"
DEST_DIR = "Forced_Audio_Files"

def main():
    if not os.path.exists(INPUT_CSV):
        print(f"Error: {INPUT_CSV} not found.")
        return

    if not os.path.exists(SOURCE_DIR):
        print(f"Error: Source directory {SOURCE_DIR} not found.")
        return

    os.makedirs(DEST_DIR, exist_ok=True)
    
    video_ids = []
    
    with open(INPUT_CSV, 'r', encoding='utf-8') as f:
        reader = csv.reader(f.readlines())
        next(reader, None) # header
        
        for row in reader:
            if not row or len(row) < 2: continue
            
            video_id = ""
            if len(row) > 7 and row[7].strip():
                video_id = row[7].strip()
            elif row[0].strip():
                import re
                match = re.search(r'v=([a-zA-Z0-9_-]{11})', row[0].strip())
                if match:
                    video_id = match.group(1)
                elif "youtu.be/" in url:
                    video_id = url.split("youtu.be/")[1][:11]
            
            if video_id:
                video_ids.append(video_id)

    print(f"Found {len(video_ids)} videos in CSV.")
    
    count = 0
    missing = 0
    
    for vid in video_ids:
        src_file = os.path.join(SOURCE_DIR, f"{vid}.m4a")
        dst_file = os.path.join(DEST_DIR, f"{vid}.m4a")
        
        if os.path.exists(src_file):
            shutil.copy2(src_file, dst_file)
            count += 1
        else:
            # Check mp3
            src_file_mp3 = os.path.join(SOURCE_DIR, f"{vid}.mp3")
            if os.path.exists(src_file_mp3):
                shutil.copy2(src_file_mp3, os.path.join(DEST_DIR, f"{vid}.mp3"))
                count += 1
            else:
                print(f"Missing audio for: {vid}")
                missing += 1

    print(f"Successfully copied {count} files to {DEST_DIR}.")
    print(f"Missing files: {missing}")

if __name__ == "__main__":
    main()
