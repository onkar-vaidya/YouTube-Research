
import os
import torch
from transformers import pipeline

# Video ID: OrDIjuAMa34
# Language: ta (Tamil)
# Expected Model: vasista22/whisper-tamil-large-v2

AUDIO_FILE = "/Users/onkar/Development/Python/Github/transcript downloader/Clean_Emma_Transcriber/Emma_Audio/OrDIjuAMa34.m4a"
MODEL_ID = "vasista22/whisper-tamil-large-v2"

def test_transcribe():
    if not os.path.exists(AUDIO_FILE):
        print(f"Error: {AUDIO_FILE} not found.")
        return

    print(f"Loading model: {MODEL_ID}")
    
    # Check GPU availability
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    print(f"Using device: {device}")

    try:
        pipe = pipeline(
            "automatic-speech-recognition",
            model=MODEL_ID,
            device=device,
            chunk_length_s=30, # Helps with long usage
        )
    except Exception as e:
        print(f"Error loading pipeline: {e}")
        return

    print(f"Transcribing {AUDIO_FILE}...")
    try:
        # Generate kwargs for language and task
        result = pipe(
            AUDIO_FILE,
            generate_kwargs={"language": "tamil", "task": "transcribe"},
            return_timestamps=True
        )
        
        print("\nTranscription Result:")
        text = result["text"]
        print(text[:500] + "..." if len(text) > 500 else text)
        
        # Save to file specifically for inspection
        with open("test_indic_transcript.txt", "w", encoding="utf-8") as f:
            f.write(text)
            
    except Exception as e:
        print(f"Transcription failed: {e}")

if __name__ == "__main__":
    test_transcribe()
