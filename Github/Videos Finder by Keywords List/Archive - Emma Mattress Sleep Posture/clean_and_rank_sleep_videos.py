import pandas as pd

# Load the raw scraped data
input_file = 'sleep_posture_all_videos.csv'
output_full = 'sleep_videos_unique.csv'
output_top = 'sleep_videos_top_200_candidates.csv'

print(f"Reading {input_file}...")
try:
    df = pd.read_csv(input_file)
except Exception as e:
    print(f"Error reading CSV: {e}")
    exit()

# Normalize columns
df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]

# Deduplicate by 'video_link'
initial_count = len(df)
df_unique = df.drop_duplicates(subset=['video_link'])
dedup_count = len(df_unique)

print(f"Original rows: {initial_count}")
print(f"Unique videos: {dedup_count}")

# Ensure 'views' is numeric
# Some views might be 'N/A' or strings.
def clean_views(x):
    try:
        return int(float(str(x).replace(',', '')))
    except:
        return 0

df_unique['views_clean'] = df_unique['views'].apply(clean_views)

# Filter out non-niche content (Music, Lullabies, Rain sounds)
exclude_terms = ['music', 'lullaby', 'rain', 'sound', 'song', 'meditation', 'frequency', 'binaural', 'asmr', 'white noise', 'relaxing', 'chanting', 'lofi', 'ambient', 'piano', 'mozart', 'brahms', 'disney', 'nursery', 'rhyme']

def is_relevant(row):
    title = str(row['video_title']).lower()
    for term in exclude_terms:
        if term in title:
            return False
    return True

df_clean = df_unique[df_unique.apply(is_relevant, axis=1)]
clean_count = len(df_clean)
print(f"Relevant videos (no music/lullaby): {clean_count}")

# Sort by Views Descending
df_sorted = df_clean.sort_values(by='views_clean', ascending=False)

# Save full unique list
df_sorted.to_csv(output_full, index=False)
print(f"Saved all relevant unique videos to {output_full}")

# Save Top 200 candidates
top_200 = df_sorted.head(200)
top_200.to_csv(output_top, index=False)
print(f"Saved top 200 relevant by views to {output_top}")
