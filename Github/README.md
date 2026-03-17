# YouTube Research & Automation Tools

This repository contains a collection of Python tools for YouTube data analysis, keyword research, transcript downloading, and comment sentiment analysis.

## 🛠 Prerequisites

- **Python 3.8+**
- **pip** (Python package manager)
- **API Keys**:
    - **Google Gemini API Key**: Required for sentiment analysis / content ideas.
    - **Google Service Account JSON**: Required for uploading keyword data to Google Sheets.

### 🔐 Security Note
Sensitive files (API keys, secrets) are **gitignored**.
1. Create a `Comments Analyzer/api_keys.txt` file and paste your Gemini API keys (one per line).
2. Place your Google Service Account JSON key in `Keywords Finder By Youtube endpoit/`.

---

## 📂 Modules & Scripts

### 1. Comments Fetcher
**Directory:** `Comments Fetcher`
**Main Script:** `main.py`

Fetches video metadata and top comments for a list of videos.
- **Input**: List of video URLs or IDs (configured in script or separate input file).
- **Process**: Uses `yt-dlp` to download metadata (Title, Keywords, Comment Count) and top comments.
- **Output**: Generates a CSV file with the fetched data.

**Usage:**
```bash
cd "Comments Fetcher"
python3 main.py
```

### 2. Comments Analyzer
**Directory:** `Comments Analyzer`
**Main Script:** `analyze_comments.py`

Analyzes fetched comments using Google's Gemini Pro/Flash models to generate content ideas and insights.
- **Input**: CSV/TSV file from the "Comments Fetcher" or similar source.
- **Features**:
    - Groups comments by video.
    - Uses multithreading to process batches.
    - Supports multiple API keys for higher throughput (rotating keys).
- **Output**: `content_ideas.json` (or similar) containing pain points, content suggestions, and reasoning.

**Usage:**
```bash
cd "Comments Analyzer"
# Ensure api_keys.txt exists
python3 analyze_comments.py
```

### 3. Keywords Finder (YouTube Endpoint)
**Directory:** `Keywords Finder By Youtube endpoit`
**Main Script:** `script-2.py`

Performs deep keyword research using YouTube's official autocomplete API.
- **Input**: Seed keywords list (defined in `script-2.py`).
- **Features**:
    - Generates a "Keyword Tree" by recursively fetching suggestions.
    - Filters unwanted keywords (NSFW, etc.).
    - checks search volume (approximate or via proxy metrics).
    - Can upload results directly to Google Sheets (requires service account).
- **Output**: `youtube_keywords.csv`, `keyword_tree.csv`, and Google Sheets update.

**Usage:**
```bash
cd "Keywords Finder By Youtube endpoit"
python3 script-2.py
```

### 4. Videos Finder by Keywords
**Directory:** `Videos Finder by Keywords List`
**Main Script:** `Base.py`

Finds relevant videos for a specific list of keywords.
- **Input**: `keywords.txt` (List of target keywords).
- **Process**: Searches YouTube for each keyword and extracts video URLs appearing in search results.
- **Output**: `scraped_videos_fast.csv` (Contains Keyword, Video Title, Video URL).

**Usage:**
```bash
cd "Videos Finder by Keywords List"
python3 Base.py
```

### 5. Transcript Downloader
**Directory:** `transcript downloader`
**Main Script:** `browser_scraper.py`

 robust transcript downloader using Playwright (Headless Browser).
- **Input**: List of Video IDs or URLs.
- **Process**: Launches a headless browser to visit each video and extract the transcript text directly from the UI (useful if API/subtitles are unavailable).
- **Output**: Saves individual `.txt` files for each video transcript in `Excel All Videos Transcript/`.

**Usage:**
```bash
cd "transcript downloader"
python3 browser_scraper.py
```

---

## 📝 License
Proprietary / Private Use.
