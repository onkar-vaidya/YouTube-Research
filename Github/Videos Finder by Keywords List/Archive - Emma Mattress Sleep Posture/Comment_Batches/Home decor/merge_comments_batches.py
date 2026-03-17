import json
import csv
import os
import glob

output_file = 'comments_analysis_final.csv'
batch_dir = 'Comment_Batches'

rows = []

# Find all .txt files (assuming they contain the JSON output)
txt_files = sorted(glob.glob(os.path.join(batch_dir, '[0-9]*.txt')))

if not txt_files:
    print('No result files found in Comment_Batches/')
    exit(1)

for txt_file in txt_files:
    try:
        with open(txt_file, 'r', encoding='utf-8') as f:
            content = f.read()
            # Try to handle potential markdown block wrapping
            if '```json' in content:
                content = content.split('```json')[1].split('```')[0]
            elif '```' in content:
                 content = content.split('```')[1].split('```')[0]
            
            # Clean up any leading/trailing whitespace
            content = content.strip()
            
            data = json.loads(content)
            
            for video in data.get('video_analyses', []):
                # Join lists into readable bullet strings
                questions = '\n'.join(video.get('repetitive_questions', []))
                pain_points = '\n'.join(video.get('pain_points', []))
                quotes = '\n'.join(video.get('exact_quote_examples', []))
                
                rows.append({
                    'Video ID': video.get('video_id', ''),
                    'Comments Count': video.get('comments_count', 0),
                    'One Phrase Review': video.get('one_phrase_review', ''),
                    'Repetitive Questions': questions,
                    'Pain Points': pain_points,
                    'Exact Quotes': quotes,
                    'Other Insights': video.get('other_insights', '')
                })
                
        print(f'Processed {txt_file}')
    except Exception as e:
        print(f'Error processing {txt_file}: {e}')

fieldnames = ['Video ID', 'Comments Count', 'One Phrase Review', 'Repetitive Questions', 'Pain Points', 'Exact Quotes', 'Other Insights']

with open(output_file, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print(f'\nCreated {output_file} with {len(rows)} video analyses.')
