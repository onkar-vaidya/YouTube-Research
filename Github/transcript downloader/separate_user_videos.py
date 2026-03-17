
import csv
import os
import shutil

INPUT_CSV = "aade9f3f-50ea-48b3-b716-8df654691ecd"
FRIEND_DIR = "Forced_Audio_Files 2"
USER_DIR = "Forced_Audio_Files_User"
SOURCE_DIR = "Clean_Emma_Transcriber/Emma_Audio" # Original source

def main():
    if not os.path.exists(FRIEND_DIR):
        print(f"Error: {FRIEND_DIR} not found.")
        return

    # 1. Get List of all 159 IDs from CSV
    all_target_ids = set()
    videos_metadata = {} # id -> title/link
    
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
            
            if video_id:
                all_target_ids.add(video_id)
                videos_metadata[video_id] = {
                    "url": f"https://www.youtube.com/watch?v={video_id}",
                    "lang": row[1].strip() if len(row) > 1 else "Unknown"
                }

    print(f"Total Target Videos from CSV: {len(all_target_ids)}")

    # 2. Get List of IDs Friend is doing
    friend_ids = set()
    for filename in os.listdir(FRIEND_DIR):
        if filename.endswith(".m4a") or filename.endswith(".mp3"):
            vid = os.path.splitext(filename)[0]
            friend_ids.add(vid)
            
    print(f"Friend is doing: {len(friend_ids)}")
    
    # 3. Calculate Remainder
    user_ids = all_target_ids - friend_ids
    print(f"Remaining for User: {len(user_ids)}")
    
    # 4. Create User Folder and Copy
    os.makedirs(USER_DIR, exist_ok=True)
    copied_count = 0
    missing_audio = 0
    
    readme_path = os.path.join(USER_DIR, "videos_to_process.txt")
    with open(readme_path, 'w') as f:
        f.write(f"List of {len(user_ids)} videos for you to process:\n\n")
        
        for vid in user_ids:
            # Copy Audio
            src_m4a = os.path.join(SOURCE_DIR, f"{vid}.m4a")
            src_mp3 = os.path.join(SOURCE_DIR, f"{vid}.mp3")
            
            if os.path.exists(src_m4a):
                shutil.copy2(src_m4a, os.path.join(USER_DIR, f"{vid}.m4a"))
                copied_count += 1
            elif os.path.exists(src_mp3):
                shutil.copy2(src_mp3, os.path.join(USER_DIR, f"{vid}.mp3"))
                copied_count += 1
            else:
                print(f"Warning: Audio missing for {vid}")
                missing_audio += 1
            
            # Write to list
            meta = videos_metadata.get(vid, {})
            f.write(f"{vid} | {meta.get('lang')} | {meta.get('url')}\n")

    print(f"\nSuccessfully copied {copied_count} audio files to '{USER_DIR}'.")
    print(f"List of videos saved to '{readme_path}'.")

if __name__ == "__main__":
    main()
