
import os
import re
import json
import whisper
import warnings
import sys

# Suppress Whisper warnings
warnings.filterwarnings("ignore")

INPUT_FILE = "transcripts.txt"
TRANSCRIPTS_DIR = "Transcripts"
SINGLE_TRANSCRIPTS_DIR = "Single_Transcripts"
NEW_TRANSCRIPTS_DIR = "New_Transcripts"
AUDIO_DIR = "audio_downloads"
NEW_BATCH_OUTPUT = "new_batch_transcripts.json"

def get_target_ids():
    ids = []
    if os.path.exists(INPUT_FILE):
        with open(INPUT_FILE, 'r') as f:
            for line in f:
                line = line.strip()
                # Extract ID
                m = re.search(r'v=([a-zA-Z0-9_-]{11})', line)
                if m:
                    ids.append(m.group(1))
    return ids

def load_transcript(video_id):
    # 1. Check Transcripts directory (JSON)
    json_path = os.path.join(TRANSCRIPTS_DIR, f"{video_id}_data.json")
    if os.path.exists(json_path):
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("transcript", "")
        except:
            pass

    # 2. Check Single_Transcripts (TXT)
    txt_path = os.path.join(SINGLE_TRANSCRIPTS_DIR, f"{video_id}.txt")
    if os.path.exists(txt_path):
        try:
            with open(txt_path, 'r', encoding='utf-8') as f:
                return f.read()
        except:
             pass
    
    # 3. Check New_Transcripts (TXT) - FOUND HERE
    new_txt_path = os.path.join(NEW_TRANSCRIPTS_DIR, f"{video_id}.txt")
    if os.path.exists(new_txt_path):
        try:
            with open(new_txt_path, 'r', encoding='utf-8') as f:
                return f.read()
        except:
             pass
             
    return None

def transcribe_audio(video_id, model):
    # Check for m4a or webm
    audio_path = os.path.join(AUDIO_DIR, f"{video_id}.m4a")
    if not os.path.exists(audio_path):
        audio_path = os.path.join(AUDIO_DIR, f"{video_id}.webm")
    
    if not os.path.exists(audio_path):
        return None

    print(f"[WHISPER] Transcribing {video_id}...")
    try:
        result = model.transcribe(audio_path, task="translate")
        
        # Format transcript
        lines = []
        for segment in result["segments"]:
            start = segment['start']
            text = segment['text'].strip()
            minutes = int(start // 60)
            seconds = int(start % 60)
            lines.append(f"{minutes}:{seconds:02d} {text}")
        
        transcript_text = "\n".join(lines)
        
        # Save to Single_Transcripts for future use
        os.makedirs(SINGLE_TRANSCRIPTS_DIR, exist_ok=True)
        with open(os.path.join(SINGLE_TRANSCRIPTS_DIR, f"{video_id}.txt"), 'w', encoding='utf-8') as f:
            f.write(transcript_text)
            
        return transcript_text
    except Exception as e:
        print(f"[ERROR] Failed to transcribe {video_id}: {e}")
        return None

def main():
    target_ids = get_target_ids()
    print(f"Target Videos: {len(target_ids)}")
    
    final_data = []
    
    # Load model only if needed (lazy load later? No, let's load if we detect missing transcripts but present audio)
    # Check what we have first
    presentation_list = [] # (id, status)
    
    ids_to_transcribe = []
    
    for vid in target_ids:
        trans = load_transcript(vid)
        if trans:
            final_data.append({"video_id": vid, "transcript": trans})
        else:
            # Check if audio exists
            if os.path.exists(os.path.join(AUDIO_DIR, f"{vid}.m4a")) or \
               os.path.exists(os.path.join(AUDIO_DIR, f"{vid}.webm")):
                ids_to_transcribe.append(vid)
            else:
                print(f"[MISSING] No audio or transcript for {vid}")

    print(f"Found Transcripts: {len(final_data)}")
    print(f"Need Transcription (Audio exists): {len(ids_to_transcribe)}")
    
    if ids_to_transcribe:
        print(f"Loading Whisper model to process {len(ids_to_transcribe)} files...")
        model = whisper.load_model("base")
        
        for vid in ids_to_transcribe:
            trans = transcribe_audio(vid, model)
            if trans:
                final_data.append({"video_id": vid, "transcript": trans})
                
    # Save Final Batch
    with open(NEW_BATCH_OUTPUT, 'w', encoding='utf-8') as f:
        json.dump(final_data, f, indent=2, ensure_ascii=False)
        
    print("-" * 40)
    print(f"Total Transcripts Collected: {len(final_data)}")
    print(f"Saved to {NEW_BATCH_OUTPUT}")

if __name__ == "__main__":
    main()
