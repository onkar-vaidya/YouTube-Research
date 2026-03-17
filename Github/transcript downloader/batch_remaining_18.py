
import os
import subprocess
import shutil
import zipfile
import math

AUDIO_DIR = "remaining_18_audio"
OUTPUT_DIR = "remaining_18_batches"
TEMP_PREFIX = "temp_prefix.aiff"
TEMP_MERGED = "temp_merged.m4a"
NUM_BATCHES = 3  # 18 files / 3 = 6 per batch

def add_voiceover_prefix():
    files = [f for f in os.listdir(AUDIO_DIR) if f.endswith('.m4a') or f.endswith('.mp3')]
    total = len(files)
    print(f"=== Step 1: Adding voiceover prefix to {total} files ===\n")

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
        print(f"[{i}/{total}] {video_id} -> '{spoken_text}'")
        
        try:
            subprocess.run(["say", spoken_text, "-o", TEMP_PREFIX], check=True)
        except Exception as e:
            print(f"  Error generating speech: {e}")
            continue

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
            shutil.move(TEMP_MERGED, filepath)
            print(f"  -> Done")
        except subprocess.CalledProcessError as e:
            print(f"  Error: {e}")
        finally:
            if os.path.exists(TEMP_PREFIX):
                os.remove(TEMP_PREFIX)
            if os.path.exists(TEMP_MERGED):
                os.remove(TEMP_MERGED)

    print(f"\nVoiceover prefix complete.\n")

def create_zip_batches():
    files = sorted([f for f in os.listdir(AUDIO_DIR) if f.endswith('.m4a') or f.endswith('.mp3')])
    total_files = len(files)
    batch_size = math.ceil(total_files / NUM_BATCHES)
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    print(f"=== Step 2: Creating {NUM_BATCHES} zip batches ({batch_size} files each) ===\n")

    for i in range(NUM_BATCHES):
        start_idx = i * batch_size
        end_idx = min((i + 1) * batch_size, total_files)
        
        if start_idx >= total_files:
            break
            
        batch_files = files[start_idx:end_idx]
        zip_name = f"remaining_batch_{i+1}.zip"
        zip_path = os.path.join(OUTPUT_DIR, zip_name)
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file in batch_files:
                file_path = os.path.join(AUDIO_DIR, file)
                zipf.write(file_path, arcname=file)
        
        print(f"  Batch {i+1}: {len(batch_files)} files -> {zip_name}")
        for f in batch_files:
            print(f"    - {f}")

    print(f"\nAll batches saved to '{OUTPUT_DIR}/'.")

if __name__ == "__main__":
    add_voiceover_prefix()
    create_zip_batches()
