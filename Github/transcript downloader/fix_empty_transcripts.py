import os
import subprocess
import whisper
import ssl

ssl._create_default_https_context = ssl._create_unverified_context

def fix_transcripts():
    ids_to_fix = [
        "miiOlfJmxVI", "cPfx3u1kH2s", "raE9GviCHTI", "fR-3td6SmgY", 
        "8ukT3hIRPBE", "kTrUE3gzY2k", "h4o2s-6iSfo", "rIEHdn7QuLI", 
        "bM5w6M1PyJs"
    ]
    
    print(f"Fixing {len(ids_to_fix)} empty transcripts...")
    
    # Load model once
    model = whisper.load_model("base")
    
    for vid in ids_to_fix:
        audio_path = f"audio_downloads/{vid}.m4a"
        output_path = f"Excel All Videos Transcript/{vid}.txt"
        
        # 1. Ensure audio exists
        if not os.path.exists(audio_path) or os.path.getsize(audio_path) == 0:
            print(f"[{vid}] Audio missing or empty. Downloading...")
            url = f"https://www.youtube.com/watch?v={vid}"
            cmd = [
                "yt-dlp", "-f", "bestaudio[ext=m4a]/bestaudio", 
                "-o", audio_path, "--no-playlist", "--quiet", url
            ]
            subprocess.run(cmd, check=True)
            print(f"[{vid}] Downloaded.")
        
        # 2. Transcribe
        print(f"[{vid}] Transcribing...")
        try:
            result = model.transcribe(audio_path, task="translate")
            segments = result["segments"]
            
            if not segments:
                print(f"[{vid}] WARNING: No segments found. Writing placeholder.")
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write("[No speech detected]\n")
            else:
                with open(output_path, "w", encoding="utf-8") as f:
                    for segment in segments:
                        start = segment['start']
                        timestamp = f"{int(start//60)}:{int(start%60):02d}"
                        text = segment['text'].strip()
                        f.write(f"{timestamp} {text}\n")
            
            # Verify write
            if os.path.getsize(output_path) > 0:
                print(f"[{vid}] Fixed! Size: {os.path.getsize(output_path)} bytes")
            else:
                print(f"[{vid}] FAILED: Output file is still empty")
                
        except Exception as e:
            print(f"[{vid}] Error: {e}")

if __name__ == "__main__":
    fix_transcripts()
