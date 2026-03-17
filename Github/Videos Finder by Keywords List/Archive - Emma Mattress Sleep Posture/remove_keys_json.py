import json

input_file = 'sleep_posture_all_videos.json'
output_file = 'sleep_posture_all_videos.json' # Overwrite

try:
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    videos = data.get('videos', [])
    print(f"Processing {len(videos)} videos...")
    
    count = 0
    for v in videos:
        if 'Keyword' in v:
            del v['Keyword']
            count += 1
        if 'Rank' in v:
            del v['Rank']
        if 'Channel' in v:
            del v['Channel']
        if 'Channel URL' in v:
            del v['Channel URL']
            
    # Update summary if needed, but primarily saving the cleaned list
    data['videos'] = videos
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
        
    print(f"✅ Removed 'Keyword' and 'Rank' from {count} videos.")

except Exception as e:
    print(f"Error: {e}")
