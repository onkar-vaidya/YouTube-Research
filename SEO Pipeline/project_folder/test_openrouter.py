#!/usr/bin/env python3
"""Test OpenRouter API with Amazon Nova model."""
import os
import time
import httpx
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
MODEL = os.environ.get("LLM_MODEL", "amazon/nova-2-lite-v1:free")

print(f"Using API key: {OPENROUTER_API_KEY[:20]}...")
print(f"Using model: {MODEL}")

url = "https://openrouter.ai/api/v1/chat/completions"

headers = {
    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
    "Content-Type": "application/json",
    "HTTP-Referer": "https://github.com/seo-pipeline",
    "X-Title": "SEO Pipeline Test"
}

payload = {
    "model": MODEL,
    "messages": [
        {"role": "user", "content": "Say 'Hello World' in JSON format: {\"greeting\": \"...\"}"}
    ],
    "temperature": 0.7,
    "max_tokens": 100,
    "response_format": {"type": "json_object"}
}

print("Sending request...")
start = time.time()

with httpx.Client(timeout=60.0) as client:
    response = client.post(url, headers=headers, json=payload)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Time: {time.time() - start:.2f}s")
        
        if "choices" in data and data["choices"]:
            text = data["choices"][0]["message"]["content"]
            print(f"Response: {text}")
        else:
            print(f"Unexpected response: {data}")
    else:
        print(f"Error: {response.text}")
