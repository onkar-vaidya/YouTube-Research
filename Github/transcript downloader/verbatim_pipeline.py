import os
import time
import shutil
import json
import math
from pydub import AudioSegment
from faster_whisper import WhisperModel

# --- Configuration ---
INPUT_DIR = "audio"
OUTPUT_DIR = "transcripts"
MODEL_SIZE = "medium"
COMPUTE_TYPE = "int8"  # int8_float16 not supported on this CPU backend, fallback to int8
BEAM_SIZE = 6
CPU_THREADS = 8
LONG_FILE_THRESHOLD_MIN = 30   # Files longer than this (in minutes) are treated as "live streams"
CHUNK_LENGTH_MS = 10 * 60 * 1000 # 10 minutes in milliseconds

# Ensure folders exist
os.makedirs(OUTPUT_DIR, exist_ok=True)
tmp_dir = "tmp_chunks"
if os.path.exists(tmp_dir):
    shutil.rmtree(tmp_dir)
os.makedirs(tmp_dir, exist_ok=True)

def get_audio_duration_min(file_path):
    try:
        audio = AudioSegment.from_file(file_path)
        return len(audio) / (1000 * 60)
    except Exception as e:
        print(f"Error reading duration for {file_path}: {e}")
        return 0

def clean_filename(filename):
    return os.path.splitext(os.path.basename(filename))[0]

def transcribe_segment(model, audio_path):
    """Transcribe a single audio file/chunk verbatim."""
    segments, info = model.transcribe(
        audio_path,
        beam_size=BEAM_SIZE,
        vad_filter=True,
        condition_on_previous_text=False, # Critical for verbatim/accuracy in long files
        word_timestamps=True
    )
    
    # Collect results generator
    result_segments = []
    for segment in segments:
        result_segments.append({
            "start": segment.start,
            "end": segment.end,
            "text": segment.text
        })
    return result_segments, info.language

def process_long_file(model, file_path, video_id):
    """Handle long files by splitting into chunks."""
    print(f"[{video_id}] Detected as LONG file. Splitting into {CHUNK_LENGTH_MS/60000} min chunks...")
    
    # Load and split
    audio = AudioSegment.from_file(file_path)
    # Convert to 16kHz mono WAV for consistency/speed
    audio = audio.set_frame_rate(16000).set_channels(1)
    
    chunks = math.ceil(len(audio) / CHUNK_LENGTH_MS)
    all_segments = []
    detected_lang = "unknown"
    
    for i in range(chunks):
        start_ms = i * CHUNK_LENGTH_MS
        end_ms = min((i + 1) * CHUNK_LENGTH_MS, len(audio))
        chunk = audio[start_ms:end_ms]
        
        chunk_path = os.path.join(tmp_dir, f"{video_id}_chunk_{i}.wav")
        chunk.export(chunk_path, format="wav")
        
        print(f"  - Transcribing chunk {i+1}/{chunks}...")
        segments, lang = transcribe_segment(model, chunk_path)
        if i == 0: detected_lang = lang
        
        # Adjust timestamps
        offset_sec = start_ms / 1000
        for seg in segments:
            seg["start"] += offset_sec
            seg["end"] += offset_sec
            all_segments.append(seg)
            
        os.remove(chunk_path) # Cleanup chunk immediately
        
    return all_segments, detected_lang

def main():
    print(f"Loading faster-whisper model '{MODEL_SIZE}' on {COMPUTE_TYPE}...")
    # Run on CPU for M-series usually unless CT2 supports Metal (it works best on CPU with Accelerate backing)
    # or if the user has CoreML support, but standard CT2 is CPU/CUDA. 
    # M4 CPU is extremely fast.
    model = WhisperModel(MODEL_SIZE, device="cpu", compute_type=COMPUTE_TYPE, cpu_threads=CPU_THREADS)
    
    files = [f for f in os.listdir(INPUT_DIR) if not f.startswith(".")]
    total_files = len(files)
    print(f"Found {total_files} files in {INPUT_DIR}/")
    
    processed_count = 0
    start_time = time.time()
    
    for f in files:
        video_id = clean_filename(f)
        file_path = os.path.join(INPUT_DIR, f)
        
        txt_path = os.path.join(OUTPUT_DIR, f"{video_id}.txt")
        json_path = os.path.join(OUTPUT_DIR, f"{video_id}.json")
        
        # if os.path.exists(txt_path) and os.path.getsize(txt_path) > 0:
        #     print(f"[{video_id}] Skipping (Already exists)")
        #     continue
            
        print(f"[{video_id}] Processing...")
        
        try:
            duration = get_audio_duration_min(file_path)
            
            if duration > LONG_FILE_THRESHOLD_MIN:
                segments, lang = process_long_file(model, file_path, video_id)
            else:
                segments, lang = transcribe_segment(model, file_path)
            
            # Save Verbatim Text
            full_text = "".join([s["text"] for s in segments]) # segments usually include spacing
            with open(txt_path, "w", encoding="utf-8") as f_out:
                f_out.write(full_text.strip())
                
            # Save JSON metadata (timestamps)
            with open(json_path, "w", encoding="utf-8") as f_out:
                json.dump({
                    "video_id": video_id,
                    "language": lang,
                    "duration_min": duration,
                    "segments": segments
                }, f_out, indent=2)
                
            print(f"[{video_id}] DONE ({lang})")
            processed_count += 1
            
        except Exception as e:
            print(f"[{video_id}] FAILED: {e}")

    total_time = time.time() - start_time
    print(f"\nPipeline Complete.")
    print(f"Processed: {processed_count}/{total_files}")
    print(f"Total Time: {total_time/60:.2f} minutes")
    
    # Cleanup tmp
    if os.path.exists(tmp_dir):
        shutil.rmtree(tmp_dir)

if __name__ == "__main__":
    main()
