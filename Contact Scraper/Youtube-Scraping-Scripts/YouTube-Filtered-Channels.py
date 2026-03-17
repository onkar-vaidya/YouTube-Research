from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from bs4 import BeautifulSoup
from googleapiclient.discovery import build
import csv, re, time, os, json
from datetime import datetime, timedelta

import csv, re, time, os, json
from datetime import datetime, timedelta
import requests

# === CONFIGURATION LOADING ===
CONFIG_FILE = "Input/Config.txt"

def get_google_suggestions(seed_keyword):
    """Fetches related keywords from YouTube Autocomplete (clients1)."""
    suggestions = set()
    
    endpoints = [
        f"https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=en-IN&q={seed_keyword}",
        f"https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=hi&q={seed_keyword}"
    ]
    
    for url in endpoints:
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                # content usually comes as window.google.ac.h(["query",[...]]) or just ["query",[...]]
                # We try to extract the JSON list part
                text = response.text
                
                # Check for JSONP wrapper
                if "window.google.ac.h(" in text:
                    text = text.replace("window.google.ac.h(", "")[:-1] # Remove wrapper
                
                try:
                    data = json.loads(text)
                    if len(data) > 1 and isinstance(data[1], list):
                        for item in data[1]:
                            if isinstance(item, list) and len(item) > 0:
                                suggestions.add(item[0]) # ["suggestion", 0, [indexes]]
                            elif isinstance(item, str):
                                suggestions.add(item)
                except json.JSONDecodeError:
                    pass     
        except Exception as e:
            print(f"[!] Error getting suggestions from {url}: {e}")
            
    return list(suggestions)

def load_config():
    config = {
        "API_KEY": "",
        "MIN_SUBS": 1000,
        "MAX_SUBS": 200000000,
        "OUTPUT_FILENAME": "filtered_channels.csv",
        "FETCH_ONLY": False
    }
    
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                content = f.read()
            
            # specific parsing for the requested format [HEADER]\nvalue
            if "[API_KEY]" in content:
                 path_part = content.split("[API_KEY]")[1].split("[")[0].strip()
                 config["API_KEY"] = path_part.splitlines()[0].strip()

            if "[MIN_SUBS]" in content:
                path_part = content.split("[MIN_SUBS]")[1].split("[")[0].strip()
                config["MIN_SUBS"] = int(re.sub(r"[^\d]", "", path_part.splitlines()[0]))
                
            if "[MAX_SUBS]" in content:
                path_part = content.split("[MAX_SUBS]")[1].split("[")[0].strip()
                config["MAX_SUBS"] = int(re.sub(r"[^\d]", "", path_part.splitlines()[0]))
                
            if "[OUTPUT_FILENAME]" in content:
                path_part = content.split("[OUTPUT_FILENAME]")[1].split("[")[0].strip()
                filename = path_part.splitlines()[0].strip()
                if filename:
                    config["OUTPUT_FILENAME"] = filename

            if "[FETCH_ONLY_MODE]" in content:
                 path_part = content.split("[FETCH_ONLY_MODE]")[1].split("[")[0].strip()
                 val = path_part.splitlines()[0].strip().lower()
                 if val == "true":
                     config["FETCH_ONLY"] = True
                    
            print(f"[•] Loaded configuration from {CONFIG_FILE}")
        except Exception as e:
            print(f"[!] Error loading {CONFIG_FILE}: {e}. Using defaults.")
    
    return config

config = load_config()

# === CONFIG ===
API_KEY = config["API_KEY"]
if not API_KEY:
    print("[!] API KEY is missing in Config.txt. Please add it under [API_KEY].")
    exit()

KEYWORDS_FILE = "Input/keywords.txt"
MIN_SUBS = config["MIN_SUBS"]
MAX_SUBS = config["MAX_SUBS"]

# Prepend Output/ to the CSV filename
CSV_FILENAME = os.path.join("Output", config["OUTPUT_FILENAME"])
ARCHIVE_LOG_FILE = "misc/youtube_contacts.json"
LOG_DIR = "Output/logs"
URLS_FILE = "Input/channel_urls.txt"

# Ensure directories exist
os.makedirs("Output", exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

# Generate session-specific log file
SESSION_LOG_FILE = os.path.join(LOG_DIR, f"log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")

CHANNEL_URLS = []
KEYWORDS = [] # Will be loaded if needed

# Load URLs from text file if it exists
if os.path.exists(URLS_FILE):
    with open(URLS_FILE, "r", encoding="utf-8") as f:
        CHANNEL_URLS = [line.strip() for line in f if line.strip()]
    if CHANNEL_URLS:
        print(f"[•] Loaded {len(CHANNEL_URLS)} URLs from {URLS_FILE}")

# ====== LOGGING & CSV SETUP ======
def get_existing_channels():
    existing_urls = set()
    
    # Check CSV
    if os.path.exists(CSV_FILENAME):
        try:
            with open(CSV_FILENAME, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                next(reader, None) # Skip header
                for row in reader:
                    if len(row) > 1:
                        existing_urls.add(row[1]) # Channel URL is at index 1
            print(f"[•] Loaded {len(existing_urls)} existing channels from {CSV_FILENAME}")
        except Exception as e:
            print(f"[!] Error reading existing CSV: {e}")

    # Check Archived Log
    log_count = 0
    if os.path.exists(ARCHIVE_LOG_FILE):
        try:
            with open(ARCHIVE_LOG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    for entry in data:
                        if "channel_url" in entry:
                            existing_urls.add(entry["channel_url"])
                            log_count += 1
            print(f"[•] Loaded {log_count} channels from archive log {ARCHIVE_LOG_FILE}")
        except Exception as e:
            print(f"[!] Error reading archive log: {e}")
            
    # Check Session Logs in Output/logs/
    session_log_count = 0
    try:
        if os.path.exists(LOG_DIR):
            for filename in os.listdir(LOG_DIR):
                if filename.endswith(".json"):
                    filepath = os.path.join(LOG_DIR, filename)
                    try:
                        with open(filepath, "r", encoding="utf-8") as f:
                            data = json.load(f)
                            if isinstance(data, list):
                                for entry in data:
                                    if "channel_url" in entry:
                                        existing_urls.add(entry["channel_url"])
                                        session_log_count += 1
                    except Exception as e:
                        print(f"[!] Error reading session log {filename}: {e}")
        print(f"[•] Loaded {session_log_count} channels from {len(os.listdir(LOG_DIR))} session logs")
    except Exception as e:
        print(f"[!] Error processing session logs: {e}")

    return existing_urls

def save_to_log(data):
    """Appends data to the current session's JSON log file."""
    log_data = []
    
    # Initialize file if it doesn't exist
    if not os.path.exists(SESSION_LOG_FILE):
        with open(SESSION_LOG_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)
            
    # Read existing data (though typically empty at start, needed for appends)
    try:
        with open(SESSION_LOG_FILE, "r", encoding="utf-8") as f:
            content = f.read()
            if content.strip():
                log_data = json.loads(content)
    except Exception as e:
        print(f"[!] Error reading session log for append: {e}")

    # Prepare log entry structure
    entry = {
        "timestamp": datetime.now().isoformat(),
        "channel_url": data["channel_url"],
        "channel_name": data["channel_name"],
        "emails": data.get("emails", "").split(", ") if data.get("emails") != "-" else [],
        "phones": data.get("phones", "").split(", ") if data.get("phones") != "-" else [],
        "official_website": data.get("official_website", "-"),
        "instagram": data.get("instagram", "-"),
        "twitter": data.get("twitter", "-"),
        "linkedin": data.get("linkedin", "-"),
        "facebook": data.get("facebook", "-"),
        "other_links": data.get("other_links", "").split(", ") if data.get("other_links") != "-" else [],
        "subscribers": data.get("subscribers", ""),
        "last_upload": data.get("last_upload", ""),
        "status": "success"
    }
    
    log_data.append(entry)
    
    try:
        with open(SESSION_LOG_FILE, "w", encoding="utf-8") as f:
            json.dump(log_data, f, indent=2)
    except Exception as e:
        print(f"[!] Error saving to session log: {e}")

def extract_contacts(text):
    """Extracts emails and phone numbers from text."""
    if not text:
        return set(), set()
    emails = set(re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text))
    phones = set(re.findall(r"(?:\+91[-\s]?|0)?[6-9]\d{9}", text))
    return emails, phones

def save_to_csv(data):
    file_exists = os.path.isfile(CSV_FILENAME)
    with open(CSV_FILENAME, mode='a', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        if not file_exists:
            writer.writerow([
                "Channel Name", "Channel URL", "Subscribers",
                "Emails", "Phones", "Official Website", 
                "Instagram", "Twitter", "LinkedIn", "Facebook", "Other External Links",
                "Last Upload Date"
            ])
        
        writer.writerow([
            data["channel_name"],
            data["channel_url"],
            data["subscribers"],
            data["emails"],
            data["phones"],
            data["official_website"],
            data.get("instagram", "-"),
            data.get("twitter", "-"),
            data.get("linkedin", "-"),
            data.get("facebook", "-"),
            data["other_links"],
            data["last_upload"]
        ])

print("[•] Initializing CSV...")
EXISTING_CHANNELS = get_existing_channels()

# ====== SELENIUM SETUP ======
from webdriver_manager.chrome import ChromeDriverManager

options = webdriver.ChromeOptions()
# options.binary_location = BRAVE_PATH # Commenting out Brave path
options.add_argument("--headless=new")

# Automatically install and use the correct ChromeDriver
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=options)

youtube = build("youtube", "v3", developerKey=API_KEY)

def get_channel_info_from_urls(urls):
    print("[+] Processing provided channel URLs...")
    channel_data = []
    
    for url in urls:
        # Check if channel already scraped
        if url in EXISTING_CHANNELS:
            print(f"[!] Skipping existing channel: {url}")
            continue

        try:
            channel_id = None
            if "/channel/" in url:
                channel_id = url.split("/channel/")[1].split("/")[0].split("?")[0]
            elif "youtube.com/" in url and "@" in url:
                username = url.split("@")[1].split("/")[0].split("?")[0]
                channel_id = get_channel_id_from_username(username)
            elif "youtube.com/" in url:
                path_part = url.split("youtube.com/")[1].split("?")[0]
                username = path_part.split("/")[0]
                if username and username not in ["channel", "c", "user", ""] and not username.startswith("@"):
                    possible_usernames = [
                        username,
                        f"{username} official",
                        f"{username} channel",
                        f"{username} official channel"
                    ]
                    
                    for uname in possible_usernames:
                        channel_id = get_channel_id_from_username(uname)
                        if channel_id:
                            print(f"[•] Found channel ID for {username} as '{uname}'")
                            break
            
            if not channel_id:
                print(f"[!] Could not extract channel ID from URL: {url}")
                continue
            
            # Re-construct full URL to ensure consistency in check
            full_channel_url = f"https://www.youtube.com/channel/{channel_id}"
            if full_channel_url in EXISTING_CHANNELS:
                 print(f"[!] Skipping existing channel (by ID): {full_channel_url}")
                 continue

            request = youtube.channels().list(
                part="snippet,statistics,contentDetails",
                id=channel_id,
                maxResults=1
            )
            response = request.execute()
            
            if not response.get("items"):
                print(f"[!] No channel found for ID: {channel_id}")
                continue
                
            item = response["items"][0]
            subs = int(item["statistics"].get("subscriberCount", 0))
            
            last_upload = "Not checked"
            video_text = ""
            
            try:
                uploads_playlist_id = item["contentDetails"]["relatedPlaylists"].get("uploads")
                if uploads_playlist_id:
                    playlist_items = youtube.playlistItems().list(
                        part="snippet",
                        playlistId=uploads_playlist_id,
                        maxResults=3  # Fetch latest 3 videos
                    ).execute()
                    
                    if playlist_items.get("items"):
                        # Get last upload date from the first video
                        last_upload = playlist_items["items"][0]["snippet"]["publishedAt"]
                        
                        # Concatenate title and description for all fetched videos
                        for vid_item in playlist_items["items"]:
                            snippet = vid_item["snippet"]
                            video_text += f" {snippet['title']} {snippet['description']}"

            except Exception as e:
                print(f"[!] Could not get uploads for {item['snippet']['title']}: {str(e).split('when')[0]}")
            
            channel_data.append((
                full_channel_url,
                item["snippet"]["title"],
                subs,
                last_upload,
                video_text
            ))
            
        except Exception as e:
            print(f"[!] Error processing URL {url}: {str(e)}")
            continue
            
    return channel_data

def get_channel_id_from_username(username):
    try:
        request = youtube.search().list(
            part="snippet",
            q=username,
            type="channel",
            maxResults=1
        )
        response = request.execute()
        
        if response.get("items"):
            return response["items"][0]["snippet"]["channelId"]
    except Exception as e:
        print(f"[!] Error getting channel ID for username {username}: {str(e)}")
    return None

def get_channel_urls_from_api(keyword, max_pages=10):
    print(f"[+] Fetching channel URLs from YouTube Data API (max {max_pages} pages)...")
    channel_links = []
    next_page_token = None
    processed_channels = set()
    
    for page in range(max_pages):
        try:
            search_params = {
                'q': keyword,
                'part': 'snippet',
                'type': 'channel',
                'maxResults': 50,
                'pageToken': next_page_token if next_page_token else ''
            }
            
            search_response = youtube.search().list(**search_params).execute()
            
            channel_ids = [item["snippet"]["channelId"] for item in search_response.get("items", [])]
            if not channel_ids:
                print("[!] No more channels found in search results")
                break
                
            print(f"[•] Processing page {page + 1} - Found {len(channel_ids)} channels")
            
            for i in range(0, len(channel_ids), 50):
                batch_ids = channel_ids[i:i+50]
                
                channels_response = youtube.channels().list(
                    part="snippet,statistics,contentDetails",
                    id=",".join(batch_ids),
                    maxResults=50
                ).execute()
                
                for item in channels_response.get("items", []):
                    channel_id = item["id"]
                    channel_url = f"https://www.youtube.com/channel/{channel_id}"

                    if channel_id in processed_channels:
                        continue
                    
                    if channel_url in EXISTING_CHANNELS:
                        continue 

                    processed_channels.add(channel_id)
                    subs = int(item["statistics"].get("subscriberCount", 0))
                    
                    if MIN_SUBS <= subs <= MAX_SUBS:
                        uploads_playlist_id = item["contentDetails"]["relatedPlaylists"]["uploads"]
                        
                        try:
                            playlist_items = youtube.playlistItems().list(
                                part="snippet",
                                playlistId=uploads_playlist_id,
                                maxResults=3  # Fetch latest 3 videos
                            ).execute()
                            
                            last_upload = "No uploads"
                            video_text = ""
                            
                            if playlist_items.get("items"):
                                last_upload = playlist_items["items"][0]["snippet"]["publishedAt"]
                                
                                # Concatenate title and description for all fetched videos
                                for vid_item in playlist_items["items"]:
                                    snippet = vid_item["snippet"]
                                    video_text += f" {snippet['title']} {snippet['description']}"
                            
                            channel_links.append((channel_url, item["snippet"]["title"], subs, last_upload, video_text))
                            
                        except Exception as e:
                            print(f"[!] Error checking uploads for channel {item['snippet']['title']}: {str(e)}")
                            continue
            
            next_page_token = search_response.get("nextPageToken")
            if not next_page_token:
                print("[•] No more pages in search results")
                break
                
            time.sleep(1)
                
        except Exception as e:
            print(f"[!] Error during pagination (page {page + 1}): {str(e)}")
            if "quota" in str(e).lower():
                print("[!] YouTube API quota may have been exceeded")
                break
            continue
    
    new_channels = len(channel_links)
    skipped = len(processed_channels) - new_channels # Approximation if we tracked total processed
    print(f"[•] Found {new_channels} unique NEW channels matching criteria")
    return channel_links

def extract_about_info(channel_url):
    try:
        about_url = channel_url.rstrip("/") + "/about"
        driver.get(about_url)
        time.sleep(3)
        soup = BeautifulSoup(driver.page_source, "html.parser")
        text = soup.get_text(separator="\n")

        title_tag = soup.find("title")
        channel_name = title_tag.text.replace(" - YouTube", "").strip() if title_tag else "Unknown"

        emails = set(re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text))
        phones = set(re.findall(r"(?:\+91[-\s]?|0)?[6-9]\d{9}", text))

        official_website = "-"
        external_links = set()
        
        # Social Media Links
        instagram = "-"
        twitter = "-"
        linkedin = "-"
        facebook = "-"

        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith("/"):
                href = "https://www.youtube.com" + href
            
            # Logic to extract social media links
            lower_href = href.lower()
            if "instagram.com" in lower_href:
                instagram = href
            elif "twitter.com" in lower_href or "x.com" in lower_href:
                twitter = href
            elif "linkedin.com" in lower_href:
                linkedin = href
            elif "facebook.com" in lower_href:
                facebook = href
            elif href.startswith("http") and not any(kw in href for kw in [
                "youtube.com", "accounts.google.com", "/hashtag/", "/watch?", "/shorts/", "/playlist?"
            ]):
                external_links.add(href)
                if "Website" in a.get_text(strip=True) or "Visit" in a.get_text(strip=True):
                    official_website = href

        return {
            "channel_url": channel_url,
            "channel_name": channel_name,
            "emails": list(emails),
            "phones": list(phones),
            "official_website": official_website,
            "instagram": instagram,
            "twitter": twitter,
            "linkedin": linkedin,
            "facebook": facebook,
            "other_links": list(external_links - {official_website, instagram, twitter, linkedin, facebook})
        }

    except Exception as e:
        return {
            "channel_url": channel_url,
            "channel_name": "Error",
            "error": str(e),
            "emails": [],
            "phones": [],
            "official_website": "-",
            "instagram": "-",
            "twitter": "-",
            "linkedin": "-",
            "facebook": "-",
            "other_links": []
        }

# === Run ===
# Check if we have direct URLs to process
if CHANNEL_URLS:
    print(f"[•] Found {len(CHANNEL_URLS)} channel URLs to process")
    channel_data = get_channel_info_from_urls(CHANNEL_URLS)
    print(f"[✔] Retrieved info for {len(channel_data)} channels. Starting scraping...\n")
else:
    # Fall back to keyword search if no direct URLs provided
    print("[•] No direct channel URLs provided, checking keywords.txt...")
    
    if os.path.exists(KEYWORDS_FILE):
        with open(KEYWORDS_FILE, "r", encoding="utf-8") as f:
            KEYWORDS = [line.strip() for line in f if line.strip()]
            
    if not KEYWORDS:
        print("[!] No keywords found in keywords.txt. Please add keywords.")
        driver.quit()
        exit()
        
    print(f"[•] Found {len(KEYWORDS)} keywords to process")

    # Expand keywords using Google Suggestions
    ALL_KEYWORDS = set()
    for kw in KEYWORDS:
        ALL_KEYWORDS.add(kw)
        print(f"[+] Expanding keyword: '{kw}'")
        suggestions = get_google_suggestions(kw)
        if suggestions:
            print(f"    -> Found {len(suggestions)} related keywords")
            for s in suggestions:
                ALL_KEYWORDS.add(s)
    
    KEYWORDS = list(ALL_KEYWORDS)
    print(f"[•] Total keywords after expansion: {len(KEYWORDS)}")

    channel_data = [] # Initialize channel_data for keyword loop
    processed_keywords = 0
    for kw in KEYWORDS:
        processed_keywords += 1
        print(f"\n[>>>] Searching for keyword: {kw} ({processed_keywords}/{len(KEYWORDS)})")
        found_channels = get_channel_urls_from_api(kw, max_pages=10)
        channel_data.extend(found_channels)
        
    print(f"\n[✔] Total unique channels found across all keywords: {len(channel_data)}. Starting scraping...\n")

for channel_url, name, subs, last_upload, video_text in channel_data:
    
    if config["FETCH_ONLY"]:
        print(f"[+] Processing {name} (Fetch Only Mode - No Scraping)")
        save_to_csv({
            "channel_name": name,
            "channel_url": channel_url,
            "subscribers": f"{subs:,}",
            "emails": "-",
            "phones": "-",
            "official_website": "-",
            "instagram": "-",
            "twitter": "-",
            "linkedin": "-",
            "facebook": "-",
            "other_links": "-",
            "last_upload": last_upload.split('T')[0] if 'T' in last_upload else last_upload
        })
        
        save_to_log({
            "channel_name": name,
            "channel_url": channel_url,
            "subscribers": f"{subs:,}",
            "emails": "-",
            "phones": "-",
            "official_website": "-",
            "instagram": "-",
            "twitter": "-",
            "linkedin": "-",
            "facebook": "-",
            "other_links": "-",
            "last_upload": last_upload.split('T')[0] if 'T' in last_upload else last_upload,
            "status": "skipped_scraping"
        })
        continue

    print(f"[+] Scraping {name}")
    info = extract_about_info(channel_url)
    
    # Extract contacts from video text
    vid_emails, vid_phones = extract_contacts(video_text)
    
    # Merge with About page contacts
    all_emails = set(info["emails"]) | vid_emails
    all_phones = set(info["phones"]) | vid_phones

    save_to_csv({
        "channel_name": info["channel_name"],
        "channel_url": info["channel_url"],
        "subscribers": f"{subs:,}",
        "emails": ", ".join(all_emails) or "-",
        "phones": ", ".join(all_phones) or "-",
        "official_website": info["official_website"],
        "instagram": info["instagram"],
        "twitter": info["twitter"],
        "linkedin": info["linkedin"],
        "facebook": info["facebook"],
        "other_links": ", ".join(info["other_links"]) or "-",
        "last_upload": last_upload.split('T')[0] if 'T' in last_upload else last_upload
    })
    
    # Save to JSON Log
    save_to_log({
        "channel_name": info["channel_name"],
        "channel_url": info["channel_url"],
        "subscribers": f"{subs:,}",
        "emails": ", ".join(all_emails) or "-",
        "phones": ", ".join(all_phones) or "-",
        "official_website": info["official_website"],
        "instagram": info["instagram"],
        "twitter": info["twitter"],
        "linkedin": info["linkedin"],
        "facebook": info["facebook"],
        "other_links": ", ".join(info["other_links"]) or "-",
        "last_upload": last_upload.split('T')[0] if 'T' in last_upload else last_upload
    })

print("\n[✔] Scraping complete. Data saved to CSV file.")
driver.quit()
