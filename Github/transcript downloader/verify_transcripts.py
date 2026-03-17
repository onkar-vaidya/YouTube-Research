import os

TRANSCRIPT_DIR = "Emma_Transcripts"
INVALID_FILES_LOG = "invalid_transcripts.txt"

def verify_transcripts():
    print(f"Verifying transcripts in {TRANSCRIPT_DIR}...")
    
    if not os.path.exists(TRANSCRIPT_DIR):
        print(f"Error: Directory {TRANSCRIPT_DIR} not found.")
        return

    total_files = 0
    valid_files = 0
    invalid_files = []

    for filename in os.listdir(TRANSCRIPT_DIR):
        if filename.endswith(".txt"):
            total_files += 1
            filepath = os.path.join(TRANSCRIPT_DIR, filename)
            
            # Check 1: File size (empty files)
            if os.path.getsize(filepath) < 100:  # Arbitrary small size for "Video ID:..." header only
                invalid_files.append((filename, "Too small / Empty"))
                continue

            # Check 2: Content validation
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # detailed check
                has_metadata = "Video ID:" in content and "Title:" in content
                has_separator = "="*80 in content
                
                # Check if there is actual text after the separator
                parts = content.split("="*80)
                has_transcript_text = len(parts) > 1 and len(parts[1].strip()) > 20
                
                if not has_metadata:
                    invalid_files.append((filename, "Missing Metadata"))
                elif not has_transcript_text:
                    invalid_files.append((filename, "No Transcript Text"))
                else:
                    valid_files += 1
                    
            except Exception as e:
                invalid_files.append((filename, f"Read Error: {str(e)}"))

    print("-" * 40)
    print(f"Total Scanned: {total_files}")
    print(f"Valid: {valid_files}")
    print(f"Invalid: {len(invalid_files)}")
    print("-" * 40)

    if invalid_files:
        print("Invalid Files found:")
        with open(INVALID_FILES_LOG, 'w', encoding='utf-8') as f:
            for fname, reason in invalid_files:
                print(f" - {fname}: {reason}")
                f.write(f"{fname}\t{reason}\n")
        print(f"\nList saved to {INVALID_FILES_LOG}")
    else:
        print("All transcripts appear valid!")

if __name__ == "__main__":
    verify_transcripts()
