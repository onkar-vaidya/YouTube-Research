
import os
import subprocess
import shutil

AUDIO_DIR = "Forced_Audio_V2"
TEMP_PREFIX = "temp_prefix.aiff"
TEMP_MERGED = "temp_merged.m4a"

def main():
    if not os.path.exists(AUDIO_DIR):
        print(f"Error: {AUDIO_DIR} not found.")
        return

    files = [f for f in os.listdir(AUDIO_DIR) if f.endswith('.m4a') or f.endswith('.mp3')]
    total = len(files)
    print(f"Adding voiceover to {total} files in '{AUDIO_DIR}'...")

    for i, filename in enumerate(files, 1):
        filepath = os.path.join(AUDIO_DIR, filename)
        video_id = os.path.splitext(filename)[0]

        id_chars = []
        for char in video_id:
            if char == '-':
                id_chars.append("dash")
            elif char == '_':
                id_chars.append("underscore")
            else:
                id_chars.append(char)
        
        spoken_id = " ".join(id_chars)
        spoken_text = f"Video I D, {spoken_id}"
        print(f"[{i}/{total}] Processing {video_id} ('{spoken_text}')...")
        
        try:
            subprocess.run(["say", spoken_text, "-o", TEMP_PREFIX], check=True)
        except Exception as e:
            print(f"  Error generating speech: {e}")
            continue

        # 2. Merge with Original Audio using ffmpeg
        # Input 0: prefix (audio)
        # Input 1: original (audio)
        # Filter: concat
        # Output: temp file
        
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-i", TEMP_PREFIX,
            "-i", filepath,
            "-filter_complex", "[0:0][1:0]concat=n=2:v=0:a=1[out]",
            "-map", "[out]",
            TEMP_MERGED
        ]
        
        try:
            subprocess.run(cmd, check=True)
            
            # 3. Replace Original
            shutil.move(TEMP_MERGED, filepath)
            print(f"  -> Added '{spoken_text}' prefix.")
            
        except subprocess.CalledProcessError as e:
            print(f"  Error processing content: {e}")
        finally:
            if os.path.exists(TEMP_PREFIX):
                os.remove(TEMP_PREFIX)
            if os.path.exists(TEMP_MERGED):
                os.remove(TEMP_MERGED)

    print("\nVoiceover addition complete.")

if __name__ == "__main__":
    main()
