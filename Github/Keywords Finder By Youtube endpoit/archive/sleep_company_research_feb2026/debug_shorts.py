
import requests
import json
import re
from urllib.parse import quote_plus

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
]

def debug_shorts(keyword):
    encoded = quote_plus(keyword)
    url = f"https://www.youtube.com/results?search_query={encoded}&gl=IN&hl=en"

    headers = {
        "User-Agent": USER_AGENTS[0],
        "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    resp = requests.get(url, headers=headers)
    html = resp.text

    match = re.search(r'var ytInitialData\s*=\s*(\{.*?\});\s*</script>', html, re.DOTALL)
    if not match:
        match = re.search(r'ytInitialData\s*=\s*(\{.*?\});', html, re.DOTALL)

    if match:
        data = json.loads(match.group(1))
        # Dump to file
        with open("debug_shorts.json", "w") as f:
            json.dump(data, f, indent=2)
        print("✅ Saved debug_shorts.json")
    else:
        print("❌ Could not parse ytInitialData")

if __name__ == "__main__":
    debug_shorts("100 day trial mattress india")
