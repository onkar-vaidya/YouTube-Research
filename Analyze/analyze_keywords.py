import pandas as pd
import difflib
import sys

import re

def calculate_similarity(keyword, title):
    """
    Calculates similarity based on how many words from the keyword 
    are present in the title (fuzzy match), ignoring order and extra title words.
    """
    if not isinstance(keyword, str) or not isinstance(title, str):
        return 0.0
        
    # Tokenize using regex to handle punctuation/special chars
    # Filter out empty strings
    keyword_words = [w for w in re.split(r'\W+', keyword.lower()) if w]
    title_words = [w for w in re.split(r'\W+', title.lower()) if w]
    
    if not keyword_words:
        return 0.0
        
    if not title_words:
        return 0.0
    
    total_score = 0
    for kw in keyword_words:
        best_word_score = 0
        for tw in title_words:
            # Calculate fuzzy match for this word pair
            score = difflib.SequenceMatcher(None, kw, tw).ratio()
            if score > best_word_score:
                best_word_score = score
        
        # Add the best match score for this keyword word
        total_score += best_word_score
        
    # Average score across all keyword words
    return total_score / len(keyword_words)

def analyze_csv(input_file, output_file):
    """Reads CSV, calculates match percentage, and saves to new CSV."""
    try:
        df = pd.read_csv(input_file)
    except Exception as e:
        print(f"Error reading CSV file: {e}")
        sys.exit(1)

    # Ensure required columns exist
    if 'Keyword' not in df.columns or 'Video Title' not in df.columns:
        print("Error: CSV must contain 'Keyword' and 'Video Title' columns.")
        sys.exit(1)

    match_percentages = []

    for index, row in df.iterrows():
        keyword = row['Keyword']
        title = row['Video Title']
        
        similarity = calculate_similarity(keyword, title)
        percentage = similarity * 100
        
        match_percentages.append(f"{percentage:.2f}")

    df['Match Percentage'] = match_percentages

    try:
        df.to_csv(output_file, index=False, encoding='utf-8-sig') # utf-8-sig for Excel compatibility with special chars
        print(f"Analysis complete. Saved to {output_file}")
    except Exception as e:
        print(f"Error saving CSV file: {e}")
        sys.exit(1)

if __name__ == "__main__":
    input_csv = "Savta Wakefit Analysis - Videos.csv"
    output_csv = "Savta Wakefit Analysis - Videos - Analyzed.csv"
    analyze_csv(input_csv, output_csv)
