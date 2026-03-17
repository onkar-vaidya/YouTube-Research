
import os
import sys
import whisper
import warnings
import time
import subprocess
from download_audio_robust import download_audio_robust

# Filter warnings
warnings.filterwarnings("ignore")

VIDEO_ID = "GxshNY1Ixac"
AUDIO_DIR = "audio_downloads"
TRANSCRIPT_DIR = "Single_Transcripts"

os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(TRANSCRIPT_DIR, exist_ok=True)

def transcribe_file(video_id):
    audio_path = f"{AUDIO_DIR}/{video_id}.m4a"
    output_path = f"{TRANSCRIPT_DIR}/{video_id}.txt"
    
    if not os.path.exists(audio_path):
        print(f"Audio file not found: {audio_path}")
        return False
        
    print(f"[WHISPER] Loading model...")
    model = whisper.load_model("base")
    
    print(f"[WHISPER] Transcribing {video_id}...")
    try:
        result = model.transcribe(audio_path, task="translate")
        
        with open(output_path, "w", encoding="utf-8") as f:
            for segment in result["segments"]:
                start = segment['start']
                text = segment['text'].strip()
                minutes = int(start // 60)
                seconds = int(start % 60)
                f.write(f"{minutes}:{seconds:02d} {text}\n")
                
        print(f"[SUCCESS] Transcript saved to {output_path}")
        return True
    except Exception as e:
        print(f"[ERROR] Transcription failed: {e}")
        return False

def download_with_retry(video_id):
    url = f"https://www.youtube.com/watch?v={video_id}"
    output = f"{AUDIO_DIR}/{video_id}.m4a"
    
    # 1. Try with Cookies + Cache Clear (Web Client)
    print(f"[ATTEMPT 1] Web Client + Cookies + Clear Cache")
    cmd1 = [
        sys.executable, "-m", "yt_dlp",
        "-f", "bestaudio[ext=m4a]/bestaudio",
        "-o", output,
        "--no-playlist",
        "--rm-cache-dir",  # Crucial for n-challenge fix
        "--cookies", "www.youtube.com_cookies.txt",
        "--referer", "https://www.google.com/",
        url
    ]
    if run_process(cmd1): return True
    
    # 2. Try iOS Client (No Cookies - anonymous)
    print(f"\n[ATTEMPT 2] iOS Client (No Cookies)")
    cmd2 = [
        sys.executable, "-m", "yt_dlp",
        "-f", "bestaudio[ext=m4a]/bestaudio",
        "-o", output,
        "--extractor-args", "youtube:player_client=ios",
        url
    ]
    if run_process(cmd2): return True

    return False

def run_process(cmd):
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if res.returncode == 0:
            print("[SUCCESS] Downloaded.")
            return True
        else:
            print(f"[FAIL] {res.stderr[:200]}...")
            time.sleep(5)
            return False
    except Exception as e:
        print(f"[ERR] {e}")
        return False

def main():
    print(f"Attempting to process video: {VIDEO_ID}")
    
    # 1. Download
    print("-" * 40)
    # Using local function instead of import for granular control
    import subprocess
    success = download_with_retry(VIDEO_ID)
    
    if success:
        # 2. Transcribe
        print("-" * 40)
        transcribe_file(VIDEO_ID)
    else:
        print("\n[FAIL] All download attempts failed.")

if __name__ == "__main__":
    main()
