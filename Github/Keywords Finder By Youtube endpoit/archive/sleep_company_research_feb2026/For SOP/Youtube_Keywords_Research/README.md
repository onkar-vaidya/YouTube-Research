# YouTube Keyword Research (SOP)

## Overview & Table of Contents

**Purpose**
This SOP defines the direct, automated process for extracting long-tail YouTube autocomplete suggestions using a Python scraper.

### Table of Contents
1. [Overview](#1-overview)
2. [Installation & Setup](#2-installation--setup)
3. [Folder Structure](#3-folder-structure)
4. [Workflow Overview](#4-workflow-overview)
5. [Detailed Step-by-Step Process](#5-detailed-step-by-step-process)
6. [Script Reference](#6-script-reference)
7. [Quality Control & Validation](#7-quality-control--validation)
8. [Best Practices](#8-best-practices)
9. [Appendix](#9-appendix)

---

## 1. Overview
Keyword research is the foundation of YouTube SEO. A **keyword** is an exact phrase a user types into YouTube when looking for content. If your video tags, titles, and descriptions match these exact queries, your visibility increases.

## 2. Installation & Setup
To run the automated scraper, Python and external libraries are required.

### 3.1 Install Python
**Windows:**
1. Download Python from the [Official Python Downloads Page](https://www.python.org/downloads/).
2. Open the installer.
3. **CRITICAL:** Check the box that says **"Add Python to PATH"** at the bottom of the window.
4. Click "Install Now".

**macOS:**
1. Open Terminal (`Cmd + Space` -> "Terminal").
2. Check if Python is installed: type `python3 --version`.
3. If not, download and install from the [Official Python Downloads Page](https://www.python.org/downloads/).

### 3.2 Install Dependencies
1. Open your Command Prompt (Windows) or Terminal (macOS).
2. Install required Python packages by running:
   ```bash
   pip install requests pandas openpyxl
   ```
   *(Mac users: use `pip3` if `pip` returns an error).*

## 3. Folder Structure
Ensure your working directory is clean and organized. Create a dedicated folder for your research before running any scripts.

```text
📁 YouTube_Keyword_Research/
├── 📄 keyword_scraper.py      (The automation script)
├── 📄 output_keywords.csv     (Generated raw keywords list)
├── 📄 output_keywords.xlsx    (Generated Excel version)
├── 📄 keyword_tree.csv        (Generated parent-child relationship map)
└── 📄 keywords_by_seed.csv    (Generated tracking of which seed spawned what)
```

## 4. Workflow Overview
The complete process flows sequentially as follows:
1. **Brainstorming:** Manually identify broad seed keywords.
2. **Configuration:** Inject seeds and constraints into the script.
3. **Execution:** Run the scraper to generate thousands of variations.
4. **Validation:** Review output and eliminate low-relevance queries.
5. **Implementation:** Integrate final keywords into YouTube metadata.

## 5. Detailed Step-by-Step Process

### Phase 1: Finding Seed & Long-Tail Keywords
Do not assume you know what users search for. "Seed Keywords" form the foundation the script will build upon. You can gather these manually or by using SEO tools like [VidIQ](https://vidiq.com/).

**Method A: Using VidIQ (Recommended)**
1. **Keyword Inspector:** Login to your [VidIQ Dashboard](https://app.vidiq.com/) or open the VidIQ Chrome extension, and navigate to the "Keyword Inspector".
2. **Search Core Terms:** Type in your broadest product name (e.g., "mattress").
3. **Filter by Search Volume/Competition:** Look for keywords that have a decent search volume (e.g., >1,000/month) but a "Low" or "Medium" competition score.
4. **Extract Long-Tail Variations:** A long-tail keyword is longer and more specific (e.g., "best memory foam mattress for back pain" instead of just "mattress"). These are easier to rank for. Copy the top 20-30 long-tail phrases VidIQ suggests.
5. **Analyze Top Videos:** Use VidIQ to inspect the tags of the top 3 ranking videos for your topic. Export their highest-performing tags to add to your seed list.

**Method B: Manual Brainstorming & YouTube Native**
1. **Identify the Core:** What is the product called? (e.g., *mattress, bed, sleep*).
2. **Identify Pain Points:** What problem does it solve? (e.g., *back pain, neck ache, insomnia*).
3. **YouTube Autocomplete Preview:** Start typing your core product into the regular YouTube search bar and see what suggestions drop down.
4. **Compile List:** Combine the results from VidIQ and manual brainstorming to gather 50-100 broad and long-tail terms.

### Phase 2: Script Configuration
Ask the **Antigravity Assistant** to modify the **"1. USER CONFIGURATION"** section in `keyword_scraper.py` for you, or open the file manually:
1. **`SEED_KEYWORDS = []`**: Paste your 50-100 seeds here.
2. **`APPEND_MODIFIERS = []`**: Words to tag onto the end (e.g., `"review"`, `"in 2025"`).
3. **`PREPEND_MODIFIERS = []`**: Words to tag onto the beginning (e.g., `"best"`, `"how to"`).
4. **`CORE_TERMS = []`**: **Crucial.** A list of mandatory words (brand names, core product words). If an output keyword lacks at least one of these words, the script deletes it.
5. **`FILTER_KEYWORDS = []`**: "Negative" keywords to ban immediately (e.g., `"porn"`, `"free"`, `"torrent"`).

### Phase 3: Script Execution
1. Open Command Prompt/Terminal.
2. Navigate to your folder using the `cd` command (e.g., `cd Desktop/YouTube_Keyword_Research`).
3. Run the script:
   ```bash
   python keyword_scraper.py
   ```
   *(Mac users: use `python3`)*
4. Allow the script to run until it displays "Scraping complete." 

## 6. Script Reference
The `keyword_scraper.py` file operates via several core mechanisms:
* **Word Trimming Strategy:** Progressively removes words from long seeds to discover underlying sub-seeds.
* **Contextual Modifiers:** Applies Append and Prepend lists only to root seeds to prevent chaotic exponential scaling.
* **Rate Limiting (Global Cooldown):** Automatically detects `429 Too Many Requests` bans from YouTube and pauses all threads, rotating User-Agents dynamically to mask the bot.

## 7. Quality Control & Validation
Once the script generates `output_keywords.xlsx`, you must manually clean the data. Validate using the **4 Pillars**:
1. **Relevance (Most Important):** Does this phrase accurately describe your specific video/product? Delete it if not.
2. **Search Volume:** Use the [VidIQ Keyword Inspector](https://app.vidiq.com/keywords) to bulk-check search volumes.
3. **Intent:** Does the searcher want a solution/to buy? (High intent) or are they just browsing? (Low intent).
4. **Competition Level:** Avoid keywords dominated by channels with 10M+ subscribers.

**Final Action:** Select your top 10-20 highly relevant, long-tail keywords for your video.

## 8. Best Practices
* **Don't skip manual seeds:** Automations are only as good as the input. Spend 15 minutes finding quality seeds.
* **Use highly specific CORE_TERMS:** This is the best defense against "junk" data. If selling a "blue wig", ensure "wig" and "hair" are in `CORE_TERMS`.
* **Keep threads at 6:** The script is optimized to run at `THREADS = 6`. Increasing this will result in immediate API bans from YouTube.

## 9. Appendix
* **YouTube Autocomplete Endpoints Used:** `clients1.google.com/complete/search`
* **Further Tool Integration:** Output files are formatted to be easily copy-pasted back into the [VidIQ Keyword Inspector](https://app.vidiq.com/keywords) bulk tools to rapidly fetch exact monthly search volume limits and competition scores for the thousands of keywords you just scraped.
