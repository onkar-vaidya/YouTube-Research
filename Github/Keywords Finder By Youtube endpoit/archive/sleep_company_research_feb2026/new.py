import json
import csv
import os

INPUT_JSON = "new.json"
OUTPUT_CSV = "output.csv"

# Check file exists
if not os.path.exists(INPUT_JSON):
    raise FileNotFoundError(f"{INPUT_JSON} not found")

with open(INPUT_JSON, "r", encoding="utf-8-sig") as f:
    content = f.read().strip()

# Empty file check
if not content:
    raise ValueError("❌ JSON file is empty")

try:
    data = json.loads(content)
except json.JSONDecodeError as e:
    raise ValueError(f"❌ Invalid JSON format: {e}")

# Validate structure
if not isinstance(data, list) or not data:
    raise ValueError("❌ JSON must be a non-empty list of objects")

headers = data[0].keys()

with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=headers)
    writer.writeheader()
    writer.writerows(data)

print(f"✅ Success: {len(data)} rows written to {OUTPUT_CSV}")
