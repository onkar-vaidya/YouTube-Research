import subprocess
import os
import glob

video_url = "https://www.youtube.com/watch?v=O7yNFZyaYzI"
video_id = "O7yNFZyaYzI"
temp_base = f"debug_{video_id}"

print(f"Testing extraction for {video_id}...")

# Clean up previous
for f in glob.glob(f"{temp_base}*"):
    os.remove(f)

cmd = [
    'yt-dlp',
    '--write-info-json',
    '--write-comments', '--max-comments', '20',
    '--write-auto-sub', '--sub-lang', 'en',
    '--skip-download',
    '--output', temp_base,
    video_url
]

print(f"Running command: {' '.join(cmd)}")
result = subprocess.run(cmd, capture_output=True, text=True)

print("Return Code:", result.returncode)
if result.stderr:
    print("STDERR:", result.stderr[:500])

print("\nFiles created:")
files = glob.glob(f"{temp_base}*")
for f in files:
    print(f" - {f} ({os.path.getsize(f)} bytes)")
