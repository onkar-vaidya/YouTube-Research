
import os
import json
import re
import difflib
import zipfile
from gtts import gTTS
from pydub import AudioSegment

# Configuration
AUDIO_DIR = 'Forced_Transcripts/Forced_Audio_Files 2'
OTHER_TRANSCRIPTS_FILE = 'other transcripts.json'
NEW_TRANSCRIPTS_DIR = 'got this new 6'
OUTPUT_DIR = 'left_ones_batches'
BATCH_SIZE = 7

def clean_id(s):
    return re.sub(r'[^A-Z0-9]', '', str(s).upper())

def get_mapping_from_new_transcripts():
    target_dir = NEW_TRANSCRIPTS_DIR
    original_files = [f for f in os.listdir(AUDIO_DIR) if f.endswith('.m4a')]
    original_ids = [f.replace('.m4a', '') for f in original_files]
    
    mapping = {}
    for filename in os.listdir(target_dir):
        if filename.endswith('.txt'):
            with open(os.path.join(target_dir, filename), encoding='utf-8') as f:
                content = f.read()
                vid_match = re.search(r'\"video_id\":\s*\"([^\"]+)\"', content)
                if vid_match:
                    mangled_id = vid_match.group(1)
                    cleaned_mangled = clean_id(mangled_id)
                    best_match = None
                    highest_ratio = 0
                    for oid in original_ids:
                        cleaned_oid = clean_id(oid)
                        ratio = difflib.SequenceMatcher(None, cleaned_mangled, cleaned_oid).ratio()
                        if ratio > highest_ratio:
                            highest_ratio = ratio
                            best_match = oid
                    if highest_ratio > 0.6:
                        mapping[best_match] = filename
    return mapping

def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    # 1. Get all 70 original IDs
    temp_files = [f for f in os.listdir(AUDIO_DIR) if f.endswith('.m4a')]
    original_ids = set(f.replace('.m4a', '') for f in temp_files)
    print(f"Total audio files found: {len(original_ids)}")

    # 2. Identify IDs already covered in other transcripts.json
    with open(OTHER_TRANSCRIPTS_FILE, encoding='utf-8') as f:
        text = f.read()
        all_found = re.findall(r'[a-zA-Z0-9_-]{11}', text)
        other_ids = set(vid for vid in all_found if vid in original_ids)
    print(f"IDs already in other transcripts.json: {len(other_ids)}")

    # 3. Identify IDs covered in got this new 6
    new_mapping = get_mapping_from_new_transcripts()
    new_ids = set(new_mapping.keys())
    print(f"IDs already in got this new 6: {len(new_ids)}")

    # 4. Remaining IDs
    remaining_ids = sorted(list(original_ids - other_ids - new_ids))
    print(f"Total remaining IDs: {len(remaining_ids)}")
    print("Remaining IDs:", remaining_ids)

    # 5. Create Batches
    for i in range(0, len(remaining_ids), BATCH_SIZE):
        batch_num = (i // BATCH_SIZE) + 1
        batch_ids = remaining_ids[i : i + BATCH_SIZE]
        batch_name = f"audio_batch_{batch_num + 6}" # Starting from 7
        batch_dir = os.path.join(OUTPUT_DIR, batch_name)
        
        if not os.path.exists(batch_dir):
            os.makedirs(batch_dir)
            
        print(f"Creating {batch_name} with {len(batch_ids)} videos...")
        
        for vid in batch_ids:
            # Generate voiceover
            voiceover_text = f"Video ID, " + ", ".join(list(vid.replace('-', ' dash ').replace('_', ' underscore ')))
            tts = gTTS(text=voiceover_text, lang='en', slow=False)
            temp_prefix = "temp_prefix.mp3"
            tts.save(temp_prefix)
            
            # Merge with audio
            original_audio_path = os.path.join(AUDIO_DIR, f"{vid}.m4a")
            prefix_audio = AudioSegment.from_file(temp_prefix)
            original_audio = AudioSegment.from_file(original_audio_path)
            
            # Add 1 second silence between
            silence = AudioSegment.silent(duration=1000)
            merged = prefix_audio + silence + original_audio
            
            output_path = os.path.join(batch_dir, f"{vid}.m4a")
            # Using mp4 format with aac codec, but extension m4a is fine for ffmpeg if specified
            merged.export(output_path, format="mp4", codec="aac")
            os.remove(temp_prefix)
            print(f" - Processed {vid}")

        # Zip the batch
        zip_path = os.path.join(OUTPUT_DIR, f"{batch_name}.zip")
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(batch_dir):
                for file in files:
                    zipf.write(os.path.join(root, file), file)
        print(f"Zipped {batch_name}.zip")

if __name__ == "__main__":
    main()
