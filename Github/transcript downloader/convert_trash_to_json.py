import os
import json
import glob

SOURCE_DIR = "/Users/onkar/Development/Python/Github/transcript downloader/Excel All Videos Transcript Trash"
DEST_DIR = "/Users/onkar/Development/Python/Github/transcript downloader/Excel All Videos Transcript Json"

def ensure_dir(d):
    if not os.path.exists(d):
        os.makedirs(d)

def parse_time(t_str):
    # Normalize time string if needed, e.g., 0:00 -> 00:00
    # If it is H:MM:SS, keep it. If M:SS, pad to MM:SS
    parts = t_str.split(':')
    if len(parts) == 2:
        return f"{int(parts[0]):02d}:{int(parts[1]):02d}"
    elif len(parts) == 3:
         return f"{int(parts[0]):02d}:{int(parts[1]):02d}:{int(parts[2]):02d}"
    return t_str

def process_file(filepath):
    filename = os.path.basename(filepath)
    video_id = os.path.splitext(filename)[0]
    
    raw_transcript = []
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Basic parsing: split by first space
            parts = line.split(' ', 1)
            if len(parts) == 2:
                time_str = parts[0]
                text = parts[1]
                
                # optional validation: is time_str looking like a time?
                # It usually contains ':'
                if ':' in time_str:
                    raw_transcript.append({
                        "time": parse_time(time_str),
                        "text": text
                    })
                else:
                    # Fallback: handle lines that don't start with timestamp
                    # For now we ignore them based on the strict format seen so far
                    pass
            elif len(parts) == 1:
                # Maybe just time or just text? 
                # If it looks like time, treat as time with empty text
                if ':' in parts[0]:
                     raw_transcript.append({
                        "time": parse_time(parts[0]),
                        "text": ""
                    })
        
        output_data = {
            "video_id": video_id,
            "raw_transcript": raw_transcript
        }
        
        output_path = os.path.join(DEST_DIR, f"{video_id}.json")
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        # print(f"Processed {video_id}")
        
    except Exception as e:
        print(f"Error processing {filename}: {e}")

def main():
    ensure_dir(DEST_DIR)
    files = glob.glob(os.path.join(SOURCE_DIR, "*.txt"))
    print(f"Found {len(files)} files.")
    
    count = 0
    for f in files:
        process_file(f)
        count += 1
        
    print(f"Successfully processed {count} files.")

if __name__ == "__main__":
    main()
