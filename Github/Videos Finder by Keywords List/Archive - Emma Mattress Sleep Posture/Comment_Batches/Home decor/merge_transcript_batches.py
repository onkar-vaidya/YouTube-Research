import json
import csv
import os

output_file = 'transcript_analysis_final.csv'
batch_dir = 'Transcript_Analysis'

# Find all numbered .txt files
txt_files = sorted([f'{batch_dir}/{i}.txt' for i in range(1, 7)])

# Collect all segments - ONE ROW PER SEGMENT
all_rows = []

for txt_file in txt_files:
    if not os.path.exists(txt_file):
        continue
        
    try:
        with open(txt_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            
            # Handle potential markdown wrapping
            if '```json' in content:
                content = content.split('```json')[1].split('```')[0]
            elif '```' in content:
                content = content.split('```')[1].split('```')[0]
            
            content = content.strip()
            
            # Try to parse JSON with error handling
            try:
                data = json.loads(content)
            except json.JSONDecodeError as je:
                print(f'Skipping {txt_file} due to JSON error at line {je.lineno}')
                continue
            
            # Extract video breakdowns
            for video in data.get('universal_structure_analysis', {}).get('video_breakdowns', []):
                video_id = video.get('video_id', '')
                video_title = video.get('video_title', '')
                insufficient_data = video.get('insufficient_data', False)
                
                if insufficient_data:
                    # One row for videos with no transcript
                    all_rows.append({
                        'Video ID': video_id,
                        'Video Title': video_title,
                        'Has Transcript': 'No',
                        'Segment Number': '',
                        'Segment Name': '',
                        'Timestamp': '',
                        'What Happens': video.get('inferred_structure', 'No data available')
                    })
                else:
                    # Multiple rows - one per segment
                    segments = video.get('segments', [])
                    for idx, seg in enumerate(segments, 1):
                        all_rows.append({
                            'Video ID': video_id,
                            'Video Title': video_title,
                            'Has Transcript': 'Yes',
                            'Segment Number': idx,
                            'Segment Name': seg.get('segment_name', ''),
                            'Timestamp': seg.get('timestamp_start', ''),
                            'What Happens': seg.get('what_happens_exact', '')
                        })
                
        print(f'Processed {txt_file}')
    except Exception as e:
        print(f'Error processing {txt_file}: {e}')

# Write to CSV - one segment per row
fieldnames = ['Video ID', 'Video Title', 'Has Transcript', 'Segment Number', 'Segment Name', 'Timestamp', 'What Happens']

with open(output_file, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(all_rows)

print(f'\nCreated {output_file} with {len(all_rows)} rows ({len(set([r["Video ID"] for r in all_rows]))} unique videos).')
