#!/usr/bin/env python3
import pandas as pd
import os

def count_words(text):
    if pd.isna(text):
        return 0
    return len(str(text).split())

def batch_csv(input_file, output_prefix, num_batches=10):
    print(f"📖 Reading {input_file}...")
    df = pd.read_csv(input_file)
    
    # Calculate total words
    print("⚖️ Calculating total weight...")
    df['row_word_count'] = df.apply(lambda row: sum(count_words(val) for val in row), axis=1)
    total_words = df['row_word_count'].sum()
    word_cap = total_words / num_batches
    print(f"Total Words: {total_words:,}")
    print(f"Target per batch: {word_cap:,.0f} words")
    
    current_batch = []
    current_word_count = 0
    batch_index = 1
    
    print(f"🚀 Starting batching process (Target: 10 batches)...")
    
    for idx, row in df.iterrows():
        # Get pre-calculated row word count
        row_word_count = row['row_word_count']
        
        # If adding this row exceeds the cap, save current batch and start new one
        # Exception for the very last batch to ensure we handle rounding correctly
        if current_word_count + row_word_count > word_cap and current_batch and batch_index < num_batches:
            output_file = f"{output_prefix}_v2_part_{batch_index}.csv"
            # Drop the helper column before saving
            pd.DataFrame(current_batch).drop(columns=['row_word_count']).to_csv(output_file, index=False)
            print(f"  ✅ Saved {output_file} ({len(current_batch)} videos, {current_word_count:,} words)")
            
            # Reset for next batch
            current_batch = []
            current_word_count = 0
            batch_index += 1
            
        current_batch.append(row)
        current_word_count += row_word_count
        
    # Save the last batch
    if current_batch:
        output_file = f"{output_prefix}_v2_part_{batch_index}.csv"
        pd.DataFrame(current_batch).drop(columns=['row_word_count']).to_csv(output_file, index=False)
        print(f"  ✅ Saved {output_file} ({len(current_batch)} videos, {current_word_count:,} words)")

if __name__ == "__main__":
    batch_csv('emma_unique_videos_expanded.csv', 'emma_videos_batch', num_batches=10)
    print("\n✨ All 10 batches created successfully!")
