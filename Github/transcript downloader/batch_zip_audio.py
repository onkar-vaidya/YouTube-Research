
import os
import zipfile
import math
import shutil

SOURCE_DIR = "Forced_Audio_V2"
OUTPUT_DIR = "Forced_Audio_Batches_V2"

def main():
    if not os.path.exists(SOURCE_DIR):
        print(f"Error: {SOURCE_DIR} not found.")
        return

    # Get list of audio files
    files = [f for f in os.listdir(SOURCE_DIR) if f.endswith('.m4a') or f.endswith('.mp3')]
    files.sort() # Ensure deterministic order
    
    total_files = len(files)
    print(f"Found {total_files} audio files.")
    
    if total_files == 0:
        print("No audio files found to zip.")
        return

    num_batches = 6
    batch_size = math.ceil(total_files / num_batches)
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    print(f"Creating {num_batches} batches of approx {batch_size} files each...")

    for i in range(num_batches):
        start_idx = i * batch_size
        end_idx = min((i + 1) * batch_size, total_files)
        
        if start_idx >= total_files:
            break
            
        batch_files = files[start_idx:end_idx]
        zip_name = f"audio_batch_{i+1}.zip"
        zip_path = os.path.join(OUTPUT_DIR, zip_name)
        
        print(f"  Batch {i+1}: {len(batch_files)} files -> {zip_name}")
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file in batch_files:
                file_path = os.path.join(SOURCE_DIR, file)
                zipf.write(file_path, arcname=file)
                
    print(f"\nSuccessfully created {num_batches} zip files in '{OUTPUT_DIR}'.")

if __name__ == "__main__":
    main()
