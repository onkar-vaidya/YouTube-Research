import json
import csv
import os

batch_dir = 'Transcript_Analysis'
txt_files = [f'{batch_dir}/{i}N.txt' for i in range(1, 7)]
txt_files += [f'{batch_dir}/{i}R.txt' for i in range(1, 4)]

# Collect data organized by video
videos_data = {}

for txt_file in txt_files:
    if not os.path.exists(txt_file):
        continue
        
    try:
        with open(txt_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            if '```json' in content:
                content = content.split('```json')[1].split('```')[0]
            elif '```' in content:
                content = content.split('```')[1].split('```')[0]
            content = content.strip()
            data = json.loads(content)
            
            # Extract videos
            for video in data.get('universal_structure_analysis', {}).get('video_breakdowns', []):
                video_id = video.get('video_id', '')
                if not video_id or video_id in videos_data:
                    continue
                    
                # Build segment description
                if video.get('insufficient_data', False):
                    segments_text = video.get('inferred_structure', 'No data')
                else:
                    segments = video.get('segments', [])
                    segments_text = ' | '.join([
                        f"{seg.get('segment_name', '')} ({seg.get('timestamp_start', '')}): {seg.get('what_happens_exact', '')}"
                        for seg in segments
                    ])
                
                videos_data[video_id] = {
                    'Video ID': video_id,
                    'Video Title': video.get('video_title', ''),
                    'Has Transcript': 'No' if video.get('insufficient_data', False) else 'Yes',
                    'Video Structure': segments_text
                }
    except:
        continue

# Create single master CSV
rows = list(videos_data.values())

with open('transcript_analysis_master.csv', 'w', newline='', encoding='utf-8') as f:
    fieldnames = ['Video ID', 'Video Title', 'Has Transcript', 'Video Structure']
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print(f'✅ Created transcript_analysis_master.csv')
print(f'   {len(rows)} videos with complete structure analysis')
