# YouTube Contact Scraper

## Standard Operating Procedure (SOP)

**Version**: 2.0 | **Last Updated**: 2026-01-22 | **Platforms**: Windows, Mac, Linux

---

## 📋 Overview & Table of Contents

### Purpose

This SOP defines the complete process for automating the extraction of contact information (emails, phone numbers, social media links) from YouTube channels using the YouTube Data API v3 and Selenium.

### Table of Contents

1. Overview
2. Prerequisites
3. Installation & Setup
4. Folder Structure
5. Workflow Overview
6. Detailed Step-by-Step Process
7. Script Reference
8. Quality Control & Validation
9. Troubleshooting
10. Best Practices

### Output Deliverables

For each scraped channel, generates:
- **Contact Details**: Email addresses, Phone numbers.
- **Social Media**: Instagram, Twitter/X, LinkedIn, Facebook links (categorized).
- **Channel Metrics**: Subscriber count, Last upload date, Total view count.
- **Source**: Whether extracted from "About" page or video descriptions.

---

## ✨ Key Features

1.  **Smart Keyword Expansion**: Automatically expands seed keywords using YouTube Autocomplete (clients1) to find 10-20 related high-intent search terms per keyword.
2.  **Duplicate Prevention**: Utilizes a persistent JSON log (`Output/logs/` and `misc/`) to track all processed channels, ensuring no channel is scraped twice across multiple sessions.
3.  **Advanced Contact Extraction**: Scrapes "About" pages and the latest 3 video descriptions for emails and phone numbers.

---

## 🛠️ Prerequisites

### Hardware Requirements
- Computer with stable internet connection.
- Minimum 4GB RAM (headless browser usage).

### Software Requirements
| Software | Version | Platform Support | Installation |
|----------|---------|------------------|--------------|
| **Python** | 3.10+ | Windows, Mac, Linux | [python.org](https://python.org) |
| **Google Chrome** | Latest | Windows, Mac, Linux | [google.com/chrome](https://google.com/chrome) |
| **Terminal/CMD** | Any | All | Built-in |

### Required Access
- ✅ **Google Cloud Project** with **YouTube Data API v3** enabled.
- ✅ **API Key** (AIzaSy...) from Google Cloud Console.

---

## ⚙️ Installation & Setup

### Step 1: Install Python Libraries
Open your terminal/command prompt and run:
```bash
pip install selenium beautifulsoup4 google-api-python-client python-dotenv webdriver-manager
```

### Step 2: Configure API Key
1.  Navigate to the `Input/` folder.
2.  Open `Config.txt`.
3.  Replace `YOUR_API_KEY_HERE` with your actual YouTube Data API Key.
    ```text
    [API_KEY]
    AIzaSyExampleKey123456
    ```

---

## 📂 Folder Structure & Workflow Overview

### Folder Structure
```
YouTube-Contact-Scraper/
├── YouTube-Filtered-Channels.py    # CORE SCRIPT
├── README.md                       # This SOP
├── .gitignore                      # Git configuration
├── Input/                          # CONFIGURATION CENTER
│   ├── Config.txt                  # API Key & Settings
│   ├── channel_urls.txt            # List of target URLs
│   └── keywords.txt                # Search keywords
├── Output/                         # DATA DESTINATION
│   ├── filtered_channels.csv       # Final scraped data
│   └── logs/                       # Session logs (one per run)
└── misc/                           # ARCHIVES
    └── youtube_contacts.json       # Historical master log
```

### Workflow Diagram
```
┌─────────────┐
│  Input Data │ (Keywords OR Channel URLs)
└──────┬──────┘
       ↓
┌─────────────┐
│  Filtration │ (Check vs. Master Log & Session Logs)
│   System    │ (Prevents Duplicates)
└──────┬──────┘
       ↓
┌─────────────┐
│   Scraping  │ (Selenium Headless Browser)
│    Engine   │ ("About" Page + Video Descriptions)
└──────┬──────┘
       ↓
┌─────────────┐
│    Output   │
│  Generation │ (CSV Export + JSON Logging)
└─────────────┘
```

---

## 📝 Detailed Step-by-Step Process

### PHASE 1: Preparation

#### 1.1 Configure Target Inputs
**Objective**: Define what the scraper should look for.

*   **Option A: Targeted List (Priority)**
    *   Open `Input/channel_urls.txt`.
    *   Paste YouTube Channel URLs (one per line).
*   **Option B: Keyword Search**
    *   Ensure `Input/channel_urls.txt` is **EMPTY**.
    *   Open `Input/keywords.txt`.
    *   Add search terms (e.g., "Real Estate Agent", "Gaming Influencer").

#### 1.2 Adjust Parameters
**Objective**: Set scraping limits.
*   Open `Input/Config.txt`.
*   Set `[MIN_SUBS]` and `[MAX_SUBS]` (e.g., 1000 to 1000000).
*   Set `[OUTPUT_FILENAME]` (e.g., `leads_january.csv`).

---

### PHASE 2: Execution

**Objective**: Run the automation script.

**Command**:
```bash
python3 YouTube-Filtered-Channels.py
```

**Process**:
1.  Script loads API Key and Config.
2.  Connects to YouTube API to find channels (if using keywords).
3.  **Duplicate Check**: Compares found channels against `misc/youtube_contacts.json` and `Output/logs/*.json`. Skips matches.
4.  **Browser Action**: Opens invisible Chrome window, navigates to channel, solves "I agree" popups, extracts data.
5.  **Logging**: Saves progress in real-time.

---

### PHASE 3: Output Review

**Objective**: Verify and utilize scraped data.

1.  **Primary Data**: Open `Output/filtered_channels.csv`.
    *   Columns: Channel Name, URL, Subscribers, Emails, Phones, Instagram, Twitter, LinkedIn, Facebook, Other Links.
2.  **Session Logs**: Check `Output/logs/` for the latest JSON log file (`log_YYYYMMDD_...json`).

3.  **Manual Verification**: If a channel row has no email or phone number:
    *   **Action**: Click the `Channel URL` in the CSV.
    *   **Check**: Visit the "About" tab or look for "Business Enquiries" manually. Some channels hide this behind captchas that bots cannot solve.
    *   **Websites**: Check their official website or Instagram links (scraped in other columns) for contact info.

---

## 📜 Script Reference

| Script | Purpose |
|--------|---------|
| `YouTube-Filtered-Channels.py` | Main executable. Handles API logic, Selenium scraping, and data saving. |

---

## ✅ Quality Control & Validation

### Pre-Run Checklist
- [ ] API Key check in `Input/Config.txt`.
- [ ] `channel_urls.txt` is prepared (or empty for keyword search).
- [ ] Internet connection is stable.

### Post-Run Checklist
- [ ] Check `filtered_channels.csv` for data integrity.
- [ ] Verify that duplicate channels (from previous runs) were skipped.
- [ ] Ensure specific social media columns (IG, Twitter, etc.) are populated correctly.

---

## ❓ Troubleshooting

### Common Issues & Solutions

1.  **"Quota Exceeded"**
    *   **Symptom**: Script stops fetching new channels.
    *   **Solution**: You hit the YouTube API daily limit (10,000 units). Wait 24 hours or switch API keys in `Config.txt`.

2.  **"Element Not Found" / Browser Crashes**
    *   **Symptom**: Selenium errors.
    *   **Solution**: Update Google Chrome. The script uses `webdriver-manager` to auto-match versions, but Chrome must be installed.

3.  **"API Key Invalid"**
    *   **Symptom**: 403 Forbidden error.
    *   **Solution**: Check `Input/Config.txt`. Ensure no extra spaces around the key.

---

## 🌟 Best Practices

*   **Respect Limits**: Do not scrape aggressive amounts (thousands) in a single minute to avoid IP bans.
*   **Clean Inputs**: clear `channel_urls.txt` if you intend to use `keywords.txt`, as the script prioritizes the URL list.
*   **Backup**: Keep your `misc/youtube_contacts.json` safe; it is your long-term memory of extracted channels.
