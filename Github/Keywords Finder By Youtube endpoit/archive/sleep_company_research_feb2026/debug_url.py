
import json
import pandas as pd

metrics_file = "video_metrics.json"
url = "https://www.youtube.com/shorts/i2Wjr_r9uf4"
target_id = "i2Wjr_r9uf4"

with open(metrics_file, "r") as f:
    data = json.load(f)

print(f"Key in JSON: '{target_id}' exists? {target_id in data}")
if target_id in data:
    print(f"Data: {data[target_id]}")

def get_id(url):
    if "v=" in url: return url.split("v=")[1].split("&")[0]
    if "/shorts/" in url: return url.split("/shorts/")[1].split("?")[0]
    return ""

extracted = get_id(url)
print(f"Extracted ID: '{extracted}'")
print(f"Match? {extracted == target_id}")

# Simulate DataFrame apply
df = pd.DataFrame({"Video URL": ["https://www.youtube.com/shorts/i2Wjr_r9uf4"]})
df['temp_id'] = df['Video URL'].apply(get_id)
print(f"DataFrame Extracted: '{df['temp_id'].iloc[0]}'")

val = data.get(df['temp_id'].iloc[0])
print(f"Lookup Result: {val}")
