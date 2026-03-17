import json
import csv
import os

batch_dir = 'Transcript_Analysis'

# Process both original batches (1N-6N) and retry batches (1R-3R)
txt_files = [f'{batch_dir}/{i}N.txt' for i in range(1, 7)]
txt_files += [f'{batch_dir}/{i}R.txt' for i in range(1, 4)]

# Collectors for different data types
all_segments = []
all_hook_patterns = []
all_hook_examples = []
all_power_phrases = []
all_sales_techniques = []
seen_video_ids = set()  # Track to avoid duplicates

for txt_file in txt_files:
    if not os.path.exists(txt_file):
        print(f'⚠️  {txt_file} not found. Skipping.')
        continue
        
    try:
        with open(txt_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            
            # Handle markdown wrapping
            if '```json' in content:
                content = content.split('```json')[1].split('```')[0]
            elif '```' in content:
                content = content.split('```')[1].split('```')[0]
            
            content = content.strip()
            
            # Parse JSON
            try:
                data = json.loads(content)
            except json.JSONDecodeError as je:
                print(f'❌ JSON error in {txt_file} at line {je.lineno}: {je.msg}')
                continue
            
            batch_num = txt_file.split('/')[-1].replace('.txt', '')
            
            # 1. Extract video segments (avoid duplicates)
            for video in data.get('universal_structure_analysis', {}).get('video_breakdowns', []):
                video_id = video.get('video_id', '')
                video_title = video.get('video_title', '')
                insufficient_data = video.get('insufficient_data', False)
                
                # Skip if we already processed this video
                if video_id in seen_video_ids:
                    continue
                seen_video_ids.add(video_id)
                
                if insufficient_data:
                    all_segments.append({
                        'Video ID': video_id,
                        'Video Title': video_title,
                        'Has Transcript': 'No',
                        'Segment Number': '',
                        'Segment Name': '',
                        'Timestamp': '',
                        'What Happens': video.get('inferred_structure', 'No data available')
                    })
                else:
                    segments = video.get('segments', [])
                    for idx, seg in enumerate(segments, 1):
                        all_segments.append({
                            'Video ID': video_id,
                            'Video Title': video_title,
                            'Has Transcript': 'Yes',
                            'Segment Number': idx,
                            'Segment Name': seg.get('segment_name', ''),
                            'Timestamp': seg.get('timestamp_start', ''),
                            'What Happens': seg.get('what_happens_exact', '')
                        })
            
            # 2. Extract hook patterns
            hook_analysis = data.get('hook_analysis', {})
            patterns = hook_analysis.get('winning_patterns', [])
            for pattern in patterns:
                all_hook_patterns.append({
                    'Batch': batch_num,
                    'Hook Pattern': pattern
                })
            
            # 3. Extract hook examples
            hook_examples = hook_analysis.get('exact_hook_examples', [])
            for example in hook_examples:
                all_hook_examples.append({
                    'Batch': batch_num,
                    'Hook Example': example
                })
            
            # 4. Extract power phrases
            for phrase_obj in data.get('power_phrases', []):
                all_power_phrases.append({
                    'Batch': batch_num,
                    'Phrase': phrase_obj.get('phrase', ''),
                    'Context': phrase_obj.get('context', '')
                })
            
            # 5. Extract sales techniques
            technique = data.get('product_pitch_technique', '')
            if technique:
                all_sales_techniques.append({
                    'Batch': batch_num,
                    'Sales Technique': technique
                })
            
            # 6. Extract universal pattern
            pattern = data.get('universal_structure_analysis', {}).get('identified_pattern', '')
            if pattern:
                all_hook_patterns.append({
                    'Batch': batch_num,
                    'Hook Pattern': f'UNIVERSAL STRUCTURE: {pattern}'
                })
                
        print(f'✅ Processed {txt_file}')
    except Exception as e:
        print(f'❌ Error processing {txt_file}: {e}')

# Write all CSVs
print(f'\n📊 Creating comprehensive final exports...\n')

# 1. Video Segments CSV
with open('transcript_video_segments.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['Video ID', 'Video Title', 'Has Transcript', 'Segment Number', 'Segment Name', 'Timestamp', 'What Happens'])
    writer.writeheader()
    writer.writerows(all_segments)
print(f'✅ transcript_video_segments.csv: {len(all_segments)} rows')

# 2. Hook Patterns CSV
with open('transcript_hook_patterns.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['Batch', 'Hook Pattern'])
    writer.writeheader()
    writer.writerows(all_hook_patterns)
print(f'✅ transcript_hook_patterns.csv: {len(all_hook_patterns)} patterns')

# 3. Hook Examples CSV
with open('transcript_hook_examples.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['Batch', 'Hook Example'])
    writer.writeheader()
    writer.writerows(all_hook_examples)
print(f'✅ transcript_hook_examples.csv: {len(all_hook_examples)} examples')

# 4. Power Phrases CSV
with open('transcript_power_phrases.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['Batch', 'Phrase', 'Context'])
    writer.writeheader()
    writer.writerows(all_power_phrases)
print(f'✅ transcript_power_phrases.csv: {len(all_power_phrases)} phrases')

# 5. Sales Techniques CSV
with open('transcript_sales_techniques.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['Batch', 'Sales Technique'])
    writer.writeheader()
    writer.writerows(all_sales_techniques)
print(f'✅ transcript_sales_techniques.csv: {len(all_sales_techniques)} techniques')

unique_videos = len(seen_video_ids)
print(f'\n🎯 FINAL COMPLETE EXPORT!')
print(f'   Videos analyzed: {unique_videos} out of 180 expected')
print(f'   Coverage: {unique_videos/180*100:.1f}%')
print(f'   Total segment rows: {len(all_segments)}')
