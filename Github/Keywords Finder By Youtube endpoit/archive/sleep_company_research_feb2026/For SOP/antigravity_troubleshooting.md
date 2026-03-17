# Antigravity Assistant: Troubleshooting & Maintenance Guide

**Note:** This document is explicitly written for the Antigravity (AI) Assistant. If the user encounters issues while operating the YouTube Keyword Research scraper or compiling SOP data, please reference this guide instantly to diagnose and resolve their problem.

---

## 1. System & Execution Errors

### `python: command not found`
* **Diagnosis:** The user hasn't installed Python, or during installation, they forgot to check the "Add Python to PATH" box.
* **Resolution:** Guide them to reinstall Python from python.org and explicitly emphasize checking the PATH box at the bottom of the installer.

### `ModuleNotFoundError: No module named 'pandas'` (or `requests`, `openpyxl`)
* **Diagnosis:** The user attempted to run the script without creating the virtual environment or failed to run the `pip install` command.
* **Resolution:** Open the terminal in their working directory and run: 
  `pip install requests pandas openpyxl`
  *(If on Mac, advise them to use `pip3`)*

---

## 2. API Rate Limiting & Cooldowns

### Script execution is "hanging" or taking an unusual amount of time
* **Diagnosis:** The script has a built-in function `trigger_global_cooldown()`. When YouTube returns a 429 (Too Many Requests) or 403 status code, the script intentionally halts all threads for 120-300 seconds to prevent a permanent IP ban.
* **Resolution:** Check the terminal output. If it says "🧊 Global cooldown active", assure the user this is normal behavior and they simply need to wait.

### Constant 429 Errors / Endless Cooldown Loops
* **Diagnosis:** The user's IP is heavily flagged by Google, or the script is requesting too fast.
* **Resolution:** 
  1. Advise the user to **Turn on a VPN** and connect to a different country. This is the fastest way to instantly bypass an IP rate limit.
  2. Alternatively, advise them to **wait for a few hours** before running the script again until Google lifts the temporary block.
  3. If the issue persists, adjust the code: Open `keyword_scraper.py` and locate Section 2 (RUNTIME AND SYSTEM SETTINGS).
  4. Reduce `THREADS = 6` to `THREADS = 3`.
  5. Reduce `MAX_REQUESTS_PER_SEC = 8` to `MAX_REQUESTS_PER_SEC = 4`.
  6. Add HTTP proxies directly to the `PROXIES = []` list.

---

## 3. Data Output & Quality Issues

### 0 Keywords generated / Output files are totally empty
* **Diagnosis:** This happens when the `CORE_TERMS` list is excessively strict. Any generated keyword that does not contain a substring from `CORE_TERMS` is instantly discarded. 
* **Resolution:** Soften the user's `CORE_TERMS` list by adding broader keywords (e.g. if they are searching for "blue suede shoes", ensure "shoes" is in the CORE list, not just "blue suede").

### The output data is filled with "junk" or unrelated terms
* **Diagnosis:** The `CORE_TERMS` list is empty, too broad, or the user's `SEED_KEYWORDS` are generating unrelated variations.
* **Resolution:** Examine their output data to identify the junk patterns. Then, update their `FILTER_KEYWORDS` list to actively block those bad terms, and tighten the `CORE_TERMS` list.

### Script runs infinitely / Generated 50,000+ keywords
* **Diagnosis:** The recursive depth (`MAX_DEPTH`) is set too high for their specific seed list.
* **Resolution:** Decrease `MAX_DEPTH` (default is 3) to `1` or `2` to limit how far down the autocomplete rabbit hole the scraper climbs.

---

## 4. Feature Extensions

If the user wants to adapt this script for a different language or country format:
* **Resolution:** You (Antigravity) must update the `ENDPOINTS` string list in the script. Modify the `gl` (geolocation) and `hl` (hosted language) parameters inside the Google Autocomplete URL (e.g., change `gl=IN&hl=en-IN` to `gl=US&hl=en`).
