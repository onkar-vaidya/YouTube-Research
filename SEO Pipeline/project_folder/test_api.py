import os
import time
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
keys = os.getenv("GEMINI_API_KEYS", "").split(",")
if not keys:
    print("No keys found")
    exit(1)

key = keys[0]
print(f"Using key: {key[:5]}...")
genai.configure(api_key=key)

model = genai.GenerativeModel("gemini-2.5-flash")

# Create 15k char prompt
prompt = "Repeat this text: " + "A" * 15000

print(f"Sending prompt of length {len(prompt)}...")
start = time.time()
try:
    resp = model.generate_content(prompt)
    print(f"Success! Time: {time.time() - start:.2f}s")
    print(f"Response length: {len(resp.text)}")
except Exception as e:
    print(f"Error: {e}")
