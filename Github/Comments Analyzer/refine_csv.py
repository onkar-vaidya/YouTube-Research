
import csv
import os

input_file = "video_data_with_keywords_report.csv"
output_file = "video_data_with_keywords_report_final.csv"

# The user wants:
# 1. Video Link
# 2. Search Queries ("add new column for search query")
# 3. Title
# 4. Comment Count
# 5. Repetitive Content (The main merged column)
# 6. Exact Examples (The main merged column)
# Dropping granular columns: Themes, Questions, Feedback, Complaints

target_fieldnames = ['Video Link', 'Search Queries', 'Title', 'Comment Count', 'Repetitive Content', 'Exact Examples']

print(f"Refining CSV to match user preference: {target_fieldnames}")

with open(input_file, 'r', encoding='utf-8', errors='replace') as infile, \
     open(output_file, 'w', newline='', encoding='utf-8') as outfile:
    
    # Read as DictReader to easily access columns by name (assuming header is fixed now)
    reader = csv.DictReader(infile)
    
    # Verify we have the source data we need
    # We need 'Video Link', 'Search Queries', 'Title', 'Comment Count', 'Repetitive Content', 'Exact Examples'.
    # My previous fix ensured these exist.
    
    writer = csv.DictWriter(outfile, fieldnames=target_fieldnames)
    writer.writeheader()
    
    count = 0
    for row in reader:
        new_row = {
            'Video Link': row.get('Video Link', ''),
            'Search Queries': row.get('Search Queries', ''),
            'Title': row.get('Title', ''),
            'Comment Count': row.get('Comment Count', ''),
            'Repetitive Content': row.get('Repetitive Content', ''),
            'Exact Examples': row.get('Exact Examples', '')
        }
        writer.writerow(new_row)
        count += 1

print(f"Processed {count} rows. Saved to {output_file}")
