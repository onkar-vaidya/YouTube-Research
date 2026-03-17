
import os
import csv
import torch
import json
import time
from transformers import pipeline

# Configuration
INPUT_CSV = "aade9f3f-50ea-48b3-b716-8df654691ecd"
AUDIO_DIR = "Forced_Audio_Files_User"
OUTPUT_DIR = "Forced_Transcripts_Indic"

# Language -> Model Mapping (Fine-tuned for Indian Languages)
LANGUAGE_MODEL_MAP = {
    # Tamil - Using vasista22's medium fine-tune (Faster download)
    "ta": "vasista22/whisper-tamil-medium",
    # Hindi - Using vasista22's medium fine-tune
    "hi": "vasista22/whisper-hindi-medium",
    # Malayalam - Standard large-v3 for best accuracy (no direct vasista22 medium found)
    "ml": "openai/whisper-large-v3", 
    "te": "openai/whisper-large-v3",
    "kn": "openai/whisper-large-v3",
    # Default fallback
    "default": "openai/whisper-large-v3" 
}

# CSV Language -> ISO Code Mapping
LANGUAGE_CODE_MAP = {
    "Tamil": "ta",
    "Malayalam": "ml",
    "Telugu": "te",
    "Marathi": "mr",
    "Hindi": "hi",
    "Kannada": "kn",
    "English": "en",
    "Danish": "da",
    "Tagalog": "tl",
    "Bengali": "bn",
    "Gujarati": "gu",
    "Urdu": "ur",
    "Punjabi": "pa",
    "English/Indian": "en", 
    "English/Marathi": "mr",
    "Tagalog/English": "tl",
    "English/Hindi": "hi",
    "English/Tamil": "ta",
    "English/Mixed": "en",
    "Marathi/Hindi": "mr",
}

def get_iso_language(csv_lang):
    if not csv_lang: return "en"
    clean_lang = csv_lang.strip()
    if clean_lang in LANGUAGE_CODE_MAP: return LANGUAGE_CODE_MAP[clean_lang]
    for key, val in LANGUAGE_CODE_MAP.items():
        if key.lower() == clean_lang.lower(): return val
    if "/" in clean_lang:
        parts = clean_lang.split("/")
        for part in parts:
            p = part.strip()
            if p != "English" and p in LANGUAGE_CODE_MAP: return LANGUAGE_CODE_MAP[p]
        if parts[0].strip() in LANGUAGE_CODE_MAP: return LANGUAGE_CODE_MAP[parts[0].strip()]
    return "en"

def format_timestamp(seconds):
    if seconds is None: return "00:00:00,000"
    millis = int((seconds - int(seconds)) * 1000)
    seconds = int(seconds)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"

def transcribe_video_with_pipe(pipe, video_id, language_code, title=""):
    audio_path = os.path.join(AUDIO_DIR, f"{video_id}.m4a")
    output_path_txt = os.path.join(OUTPUT_DIR, f"{video_id}.txt")
    output_path_json = os.path.join(OUTPUT_DIR, f"{video_id}.json")
    
    # Check for mp3 if m4a doesn't exist
    if not os.path.exists(audio_path):
        audio_path_mp3 = os.path.join(AUDIO_DIR, f"{video_id}.mp3")
        if os.path.exists(audio_path_mp3):
            audio_path = audio_path_mp3
        else:
            return ('fail', 'no_audio')

    if os.path.exists(output_path_txt) and os.path.getsize(output_path_txt) > 0:
        return ('skip', 'exists')

    print(f"  Transcribing {video_id} ({language_code})...")
    
    try:
        generate_kwargs = {"task": "transcribe", "language": language_code}
        
        # Disable timestamps as requested by user to avoid config issues
        result = pipe(
            audio_path,
            return_timestamps=False,
            generate_kwargs=generate_kwargs
        )
        
        text = result["text"].strip()
        
        if text:
            # Save Raw Text (No Timestamps)
            with open(output_path_txt, 'w', encoding='utf-8') as f:
                f.write(f"Language: {language_code}\n")
                f.write(f"Model: {pipe.model.config._name_or_path}\n\n")
                f.write(text)

            # Save JSON
            with open(output_path_json, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)

            return ('success', len(text))
        else:
            return ('fail', 'empty_transcript')

    except Exception as e:
        return ('fail', str(e)[:150])

def main():
    if not os.path.exists(INPUT_CSV):
        print(f"Error: CSV file {INPUT_CSV} not found.")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    videos_to_process = []
    
    with open(INPUT_CSV, 'r', encoding='utf-8') as f:
        reader = csv.reader(f.readlines())
        next(reader, None) # header
        
        for row in reader:
            if not row or len(row) < 2: continue
            
            video_id = ""
            lang_str = ""
            title = ""
            
            if len(row) > 7 and row[7].strip(): video_id = row[7].strip()
            elif row[0].strip():
                import re
                match = re.search(r'v=([a-zA-Z0-9_-]{11})', row[0].strip())
                if match: video_id = match.group(1)
            
            if len(row) > 1: lang_str = row[1].strip()
            if len(row) > 2: title = row[2].strip()

            if video_id:
                # Filter: Include only if audio exists
                audio_path = os.path.join(AUDIO_DIR, f"{video_id}.m4a")
                audio_path_mp3 = os.path.join(AUDIO_DIR, f"{video_id}.mp3")
                
                if os.path.exists(audio_path) or os.path.exists(audio_path_mp3):
                    videos_to_process.append({
                        "id": video_id,
                        "lang_raw": lang_str,
                        "lang_code": get_iso_language(lang_str),
                        "title": title
                    })

    print(f"Found {len(videos_to_process)} videos to process.")
    
    # Group by Language Code
    videos_by_lang = {}
    for vid in videos_to_process:
        code = vid['lang_code']
        if code not in videos_by_lang:
            videos_by_lang[code] = []
        videos_by_lang[code].append(vid)
    
    stats = {'success': 0, 'failed': 0, 'skipped': 0}
    start_time = time.time()
    
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    print(f"Using device: {device}")

    for lang_code, videos in videos_by_lang.items():
        if not videos: continue
        
        model_id = LANGUAGE_MODEL_MAP.get(lang_code, LANGUAGE_MODEL_MAP["default"])
        print(f"\nTraining Batch for Language '{lang_code}' ({len(videos)} videos) using model: {model_id}")
        
        try:
            print(f"Loading model {model_id}...")
            pipe = pipeline(
                "automatic-speech-recognition",
                model=model_id,
                device=device,
                chunk_length_s=30,
            )
        except Exception as e:
            print(f"Failed to load model {model_id}: {e}")
            stats['failed'] += len(videos)
            continue
            
        for i, item in enumerate(videos, 1):
            vid = item['id']
            print(f"[{i}/{len(videos)}] Processing {vid}")
            status, msg = transcribe_video_with_pipe(pipe, vid, lang_code, item['title'])
            
            if status == 'success':
                print(f"  -> Success ({msg} chars)")
                stats['success'] += 1
            elif status == 'skip':
                print(f"  -> Skipped (Exists)")
                stats['skipped'] += 1
            else:
                print(f"  -> Failed: {msg}")
                stats['failed'] += 1
        
        # Explicitly delete pipe to free VRAM for next model if possible
        del pipe
        torch.mps.empty_cache()

    total_time = time.time() - start_time
    print(f"\nProcessing Complete in {total_time/60:.1f} minutes.")
    print(f"Success: {stats['success']}, Skipped: {stats['skipped']}, Failed: {stats['failed']}")

if __name__ == "__main__":
    main()
