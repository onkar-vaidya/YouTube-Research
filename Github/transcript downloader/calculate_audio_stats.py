import os
import subprocess
import statistics

AUDIO_DIR = "audio"

def get_duration(file_path):
    cmd = [
        "ffprobe", 
        "-v", "error", 
        "-show_entries", "format=duration", 
        "-of", "default=noprint_wrappers=1:nokey=1", 
        file_path
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        return float(result.stdout.strip())
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return None

def main():
    if not os.path.exists(AUDIO_DIR):
        print(f"Directory {AUDIO_DIR} not found.")
        return

    files = [os.path.join(AUDIO_DIR, f) for f in os.listdir(AUDIO_DIR) if not f.startswith(".")]
    print(f"Scanning {len(files)} files...")
    
    durations = []
    for i, f in enumerate(files):
        d = get_duration(f)
        if d is not None:
            durations.append(d)
        if i % 50 == 0:
            print(f"Processed {i}/{len(files)}...")

    if not durations:
        print("No valid durations found.")
        return

    avg_sec = statistics.mean(durations)
    median_sec = statistics.median(durations)
    
    print(f"\n--- Results ({len(durations)} files) ---")
    print(f"Average Duration: {avg_sec/60:.2f} minutes")
    print(f"Median Duration:  {median_sec/60:.2f} minutes")
    print(f"Total Duration:   {sum(durations)/3600:.2f} hours")
    print(f"Min Duration:     {min(durations)/60:.2f} minutes")
    print(f"Max Duration:     {max(durations)/60:.2f} minutes")

if __name__ == "__main__":
    main()
