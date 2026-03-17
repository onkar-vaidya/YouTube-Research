import json
import os

batch_dir = 'Transcript_Analysis/Batches'
output_dir = 'Transcript_Analysis/Batches_Small'

if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# Read all original batches
all_transcripts = []
for i in range(1, 7):
    batch_file = f'{batch_dir}/transcripts_batch_{i}.json'
    if os.path.exists(batch_file):
        with open(batch_file, 'r') as f:
            data = json.load(f)
            all_transcripts.extend(data)

print(f'Total videos across all batches: {len(all_transcripts)}')

# Deduplicate by video_id (keep first occurrence)
seen_ids = set()
unique_transcripts = []
for item in all_transcripts:
    vid = item.get('video_id')
    if vid not in seen_ids:
        seen_ids.add(vid)
        unique_transcripts.append(item)

print(f'Unique videos: {len(unique_transcripts)}')

# Split into smaller batches of 30 videos each
batch_size = 30
num_batches = (len(unique_transcripts) + batch_size - 1) // batch_size

for i in range(num_batches):
    start = i * batch_size
    end = start + batch_size
    batch = unique_transcripts[start:end]
    
    output_file = f'{output_dir}/transcripts_batch_{i+1}.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(batch, f, indent=2, ensure_ascii=False)
    
    print(f'Created {output_file} with {len(batch)} videos')

print(f'\n✅ Created {num_batches} smaller batches in {output_dir}')
print(f'   Each batch has ~30 videos for manageable AI Studio processing')
