# Audio Downloader Instructions

## Setup
1.  **Install Python**: Ensure Python 3 is installed on the machine.
2.  **Internet Connection**: Ensure you have an active internet connection.

## How to Run
1.  Open a terminal or command prompt.
2.  Navigate to this folder (`portable_download`).
3.  Run the script:
    ```bash
    python run_downloads.py
    ```
    (Or `python3 run_downloads.py` depending on your system)

## What it does
- It will automatically install `yt-dlp` if it's not already installed.
- It reads the 60 video IDs from `video_ids.txt`.
- It downloads the audio for each video into the `audio_downloads` folder within this directory.

## Output
- The downloaded audio files will be in the `audio_downloads` folder.
- You can copy this folder back to your main machine when finished.
