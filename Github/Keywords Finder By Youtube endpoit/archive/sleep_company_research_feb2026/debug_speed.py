import requests
import time
import random

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
]

url = "https://clients1.google.com/complete/search?client=youtube&gs_ri=youtube&ds=yt&gl=IN&hl=en-IN&q=emma%20mattress"

print(f"Testing URL: {url}")

start = time.time()
try:
    headers = {"User-Agent": random.choice(USER_AGENTS)}
    resp = requests.get(url, headers=headers, timeout=5)
    end = time.time()
    print(f"Status Code: {resp.status_code}")
    print(f"Time Taken: {end - start:.4f} seconds")
    print(f"Content length: {len(resp.text)}")
except Exception as e:
    print(f"Error: {e}")
