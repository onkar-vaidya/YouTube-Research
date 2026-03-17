import json
import os

batch_dir = 'Transcript_Analysis/Batches_Small'
output_dir = 'Transcript_Analysis/Batches_Retry'

if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# Get videos from batches 3 and 5 (the ones with poor coverage)
retry_videos = []

for batch_num in [3, 5]:
    batch_file = f'{batch_dir}/transcripts_batch_{batch_num}.json'
    if os.path.exists(batch_file):
        with open(batch_file, 'r') as f:
            data = json.load(f)
            retry_videos.extend(data)
            print(f'Loaded {len(data)} videos from batch {batch_num}')

print(f'\nTotal videos for retry: {len(retry_videos)}')

# Split into 3 batches of ~20 videos each
batch_size = 20
num_batches = 3

for i in range(num_batches):
    start = i * batch_size
    end = start + batch_size
    batch = retry_videos[start:end]
    
    if batch:  # Only create if there are videos
        output_file = f'{output_dir}/transcripts_retry_{i+1}.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(batch, f, indent=2, ensure_ascii=False)
        
        print(f'Created {output_file} with {len(batch)} videos')

print(f'\n✅ Created {num_batches} retry batches in {output_dir}')
print(f'   Upload these to AI Studio and save outputs as 3R.txt, 4R.txt, 5R.txt')
