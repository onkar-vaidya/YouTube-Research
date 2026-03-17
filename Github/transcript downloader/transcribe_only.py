
import os
import whisper
import warnings

warnings.filterwarnings("ignore")

VIDEO_ID = "GxshNY1Ixac"
AUDIO_DIR = "audio_downloads"
TRANSCRIPT_DIR = "Single_Transcripts"
AUDIO_PATH = f"{AUDIO_DIR}/{VIDEO_ID}.webm"
OUTPUT_PATH = f"{TRANSCRIPT_DIR}/{VIDEO_ID}.txt"

os.makedirs(TRANSCRIPT_DIR, exist_ok=True)

def transcribe():
    if not os.path.exists(AUDIO_PATH):
        print(f"[ERROR] file not found: {AUDIO_PATH}")
        # Search in current dir just in case
        if os.path.exists(f"{VIDEO_ID}.m4a"):
            print(f"[INFO] Found in root, moving to {AUDIO_DIR}")
            os.rename(f"{VIDEO_ID}.m4a", AUDIO_PATH)
        else:
            return

    print(f"[WHISPER] Loading model...")
    model = whisper.load_model("base")
    
    print(f"[WHISPER] Transcribing {VIDEO_ID}...")
    result = model.transcribe(AUDIO_PATH, task="translate")
    
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        for segment in result["segments"]:
            start = segment['start']
            text = segment['text'].strip()
            minutes = int(start // 60)
            seconds = int(start % 60)
            f.write(f"{minutes}:{seconds:02d} {text}\n")
            
    print(f"[SUCCESS] Transcript saved to {OUTPUT_PATH}")

if __name__ == "__main__":
    transcribe()
