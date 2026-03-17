import csv
import pandas as pd

# Load all datasets
transcripts = pd.read_csv('transcript_analysis_master.csv')
comments = pd.read_csv('Comment_Batches/comments_analysis_final.csv')
market = pd.read_csv('home_decor_top_200.csv')

print(f'📊 Data loaded:')
print(f'   Transcripts: {len(transcripts)} videos')
print(f'   Comments: {len(comments)} videos')
print(f'   Market data: {len(market)} videos')

# Extract video IDs from market data video_link column
market['Video ID'] = market['video_link'].str.extract(r'[?&]v=([^&]+)')

# Find all videos that have comment analysis (our base truth for audience needs)
# We prioritize audience needs (comments) over video structure (transcripts)
all_ids = set(comments['Video ID'].unique())

print(f'\n✅ Total distinct videos with data: {len(all_ids)}')

# Build unified database
unified_data = []

for video_id in all_ids:
    # Get transcript data (if available)
    transcript_rows = transcripts[transcripts['Video ID'] == video_id]
    if len(transcript_rows) > 0:
        video_structure = transcript_rows.iloc[0]['Video Structure']
        video_title = transcript_rows.iloc[0]['Video Title']
        has_transcript = True
    else:
        video_structure = "N/A - Transcript not analyzed"
        has_transcript = False
        # Try to get title from market data fallback
        market_rows = market[market['Video ID'] == video_id]
        if len(market_rows) > 0:
            video_title = market_rows.iloc[0]['video_title']
        else:
            video_title = "Unknown Title"
    
    # Get comment data (aggregate all comments for this video)
    video_comments = comments[comments['Video ID'] == video_id]
    
    # Get market data if available
    market_row = market[market['Video ID'] == video_id]
    
    # Combine data
    unified_row = {
        'Video ID': video_id,
        'Video Title': video_title,
        
        # Market metrics
        'Views': market_row['views'].iloc[0] if len(market_row) > 0 else 'N/A',
        'Duration': market_row['duration'].iloc[0] if len(market_row) > 0 else 'N/A',
        'Channel': market_row['channel_name'].iloc[0] if len(market_row) > 0 else 'N/A',
        'Category': market_row['content_category'].iloc[0] if len(market_row) > 0 else 'N/A',
        
        # Transcript analysis
        'Video Structure': video_structure,
        'Has Transcript': has_transcript,
        
        # Comment analysis (aggregate)
        'Comments Count': len(video_comments),
        'One Phrase Review': video_comments['One Phrase Review'].iloc[0] if len(video_comments) > 0 else '',
        'Repetitive Questions': '\n'.join(video_comments['Repetitive Questions'].dropna().unique()),
        'Pain Points': '\n'.join(video_comments['Pain Points'].dropna().unique()),
        'Exact Quotes': '\n'.join(video_comments['Exact Quotes'].dropna().unique()[:5]),  # Top 5 quotes
        'Other Insights': '\n'.join(video_comments['Other Insights'].dropna().unique())
    }
    
    unified_data.append(unified_row)

# Create DataFrame and save
df_unified = pd.DataFrame(unified_data)

# Sort by views (descending) if available
df_unified['Views_Numeric'] = pd.to_numeric(df_unified['Views'], errors='coerce')
df_unified = df_unified.sort_values('Views_Numeric', ascending=False, na_position='last')
df_unified = df_unified.drop('Views_Numeric', axis=1)

# Save to CSV
df_unified.to_csv('master_database_unified.csv', index=False, encoding='utf-8')

print(f'\n🎯 Created master_database_unified.csv')
print(f'   {len(df_unified)} videos total (Comments + Transcript + Market)')
print(f'     - Videos with structure analysis: {df_unified["Has Transcript"].sum()}')
print(f'     - Videos with ONLY comment insights: {len(df_unified) - df_unified["Has Transcript"].sum()}')
print(f'   Columns: Video details, Market metrics, Transcript structure, Comment insights')
