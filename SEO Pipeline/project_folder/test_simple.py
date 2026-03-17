"""Simple API test with timeout."""
#!/usr/bin/env python3
import os
import time
import concurrent.futures
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
keys = os.getenv("GEMINI_API_KEYS", "").split(",")
if not keys:
    print("No keys found")
    exit(1)

key = keys[0].strip()
print(f"Using key: {key[:10]}...")

genai.configure(api_key=key)
model = genai.GenerativeModel("gemini-2.5-flash")

# Very short prompt for quick test
prompt = "Say 'Hello' in JSON format: {\"greeting\": \"...\"}"

print(f"Sending short prompt...")
start = time.time()

def call_api():
    return model.generate_content(prompt)

# Use ThreadPoolExecutor with 30-second timeout
with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
    future = executor.submit(call_api)
    try:
        resp = future.result(timeout=30)
        print(f"Success! Time: {time.time() - start:.2f}s")
        print(f"Response: {resp.text[:200] if resp.text else 'No text'}")
    except concurrent.futures.TimeoutError:
        print(f"Timeout after 30 seconds!")
    except Exception as e:
        print(f"Error: {e}")
