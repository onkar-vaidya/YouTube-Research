import os
import whisper
import warnings
import time
import ssl

# Fix SSL issue on Mac
ssl._create_default_https_context = ssl._create_unverified_context

# Filter warnings
warnings.filterwarnings("ignore")

INPUT_DIR = "audio_downloads"
OUTPUT_DIR = "Excel All Videos Transcript"
MODEL_SIZE = "base"  # Options: tiny, base, small, medium, large

os.makedirs(OUTPUT_DIR, exist_ok=True)

def transcribe_all():
    # Check for m4a files
    audio_files = [f for f in os.listdir(INPUT_DIR) if f.endswith('.m4a')]
    if not audio_files:
        print(f"No .m4a files found in {INPUT_DIR}")
        return

    # Filter out files that already have transcripts
    files_to_transcribe = []
    for audio_file in audio_files:
        video_id = os.path.splitext(audio_file)[0]
        output_path = os.path.join(OUTPUT_DIR, f"{video_id}.txt")
        
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            print(f"[SKIP] {video_id} - Already has transcript")
        else:
            files_to_transcribe.append(audio_file)

    if not files_to_transcribe:
        print("All audio files already have transcripts!")
        return

    print(f"\n{'='*60}")
    print(f"WHISPER TRANSCRIPTION - Processing {len(files_to_transcribe)} audio files")
    print(f"{'='*60}\n")

    print(f"Loading Whisper model '{MODEL_SIZE}'... (This might take a moment if not cached)")
    start_load = time.time()
    model = whisper.load_model(MODEL_SIZE)
    print(f"Model loaded in {time.time() - start_load:.2f}s\n")

    success_count = 0
    
    for i, audio_file in enumerate(files_to_transcribe, 1):
        video_id = os.path.splitext(audio_file)[0]
        output_path = os.path.join(OUTPUT_DIR, f"{video_id}.txt")
        audio_path = os.path.join(INPUT_DIR, audio_file)

        print(f"[{i}/{len(files_to_transcribe)}] Transcribing {video_id}...")
        start_time = time.time()

        try:
            # Transcribe with translation enabled
            result = model.transcribe(audio_path, task="translate")
            segments = result["segments"]
            
            # Write to file in format: "MM:SS Text"
            with open(output_path, "w", encoding="utf-8") as f:
                for segment in segments:
                    start = segment['start']
                    text = segment['text'].strip()
                    
                    # Format timestamp
                    minutes = int(start // 60)
                    seconds = int(start % 60)
                    timestamp = f"{minutes}:{seconds:02d}"
                    
                    f.write(f"{timestamp} {text}\n")
            
            duration = time.time() - start_time
            print(f"   ✓ Done in {duration:.2f}s")
            success_count += 1

        except Exception as e:
            print(f"   ✗ Failed: {e}")

    print(f"\n{'='*60}")
    print(f"✅ RESULTS: {success_count}/{len(files_to_transcribe)} transcriptions completed")
    print(f"{'='*60}")

if __name__ == "__main__":
    transcribe_all()
