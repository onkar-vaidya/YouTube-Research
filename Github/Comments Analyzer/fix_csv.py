
import csv
import os

input_file = "video_data_with_keywords_report.csv"
output_file = "video_data_with_keywords_report_fixed.csv"

# New desired header
new_fieldnames = ['Video Link', 'Search Queries', 'Title', 'Comment Count', 'Themes', 'Questions', 'Feedback', 'Complaints', 'Repetitive Content', 'Exact Examples']

print("Fixing CSV...")

with open(input_file, 'r', encoding='utf-8', errors='replace') as infile, \
     open(output_file, 'w', newline='', encoding='utf-8') as outfile:
    
    # We will read line by line or use csv.reader
    # Since the file is a mix of CSV structures, csv.DictReader might fail or behave weirdly if we don't guide it.
    # Let's use csv.reader to handle rows as lists.
    
    reader = csv.reader(infile)
    writer = csv.DictWriter(outfile, fieldnames=new_fieldnames)
    writer.writeheader()
    
    try:
        header = next(reader)
    except StopIteration:
        print("Empty file")
        exit()
        
    # Check if header matches old or new
    # Old: ['Video Link', 'Search Queries', 'Title', 'Comment Count', 'Repetitive Content', 'Exact Examples']
    
    processed_count = 0
    for row in reader:
        if not row: continue
        
        # Create a dict for the new schema
        new_row = {k: '' for k in new_fieldnames}
        
        # Common fields (Indices 0-3)
        # Video Link, Search Queries, Title, Comment Count
        if len(row) >= 4:
            new_row['Video Link'] = row[0]
            new_row['Search Queries'] = row[1]
            new_row['Title'] = row[2]
            new_row['Comment Count'] = row[3]
        
        # Check if this is an OLD row (Length approx 6) or NEW row (Length approx 10)
        # Note: Length might vary if fields contained newlines and were split incorrectly, but assuming csv.reader handles quotes correctly:
        
        if len(row) == 6:
            # OLD ROW format
            # row[4] = Repetitive Content
            # row[5] = Exact Examples
            new_row['Repetitive Content'] = row[4]
            new_row['Exact Examples'] = row[5]
            
        elif len(row) >= 10:
            # NEW ROW format
            # row[4] = Themes
            # row[5] = Questions
            # row[6] = Feedback
            # row[7] = Complaints
            # row[8] = Repetitive Content
            # row[9] = Exact Examples
            new_row['Themes'] = row[4]
            new_row['Questions'] = row[5]
            new_row['Feedback'] = row[6]
            new_row['Complaints'] = row[7]
            new_row['Repetitive Content'] = row[8]
            new_row['Exact Examples'] = row[9]
            
        else:
            # Weird row, maybe just map what we can?
            # Or assume it follows the structure of whichever created it.
            # If length is between 6 and 10, it's ambiguous. But most likely it's 6 or 10.
            # Let's try to map 4 and 5 to Rep/Exact if len < 8
            if len(row) < 8:
                 if len(row) > 4: new_row['Repetitive Content'] = row[4]
                 if len(row) > 5: new_row['Exact Examples'] = row[5]
            else:
                 # Assume new format key positions
                 if len(row) > 4: new_row['Themes'] = row[4]
                 if len(row) > 5: new_row['Questions'] = row[5]
                 if len(row) > 6: new_row['Feedback'] = row[6]
                 if len(row) > 7: new_row['Complaints'] = row[7]
                 if len(row) > 8: new_row['Repetitive Content'] = row[8]
                 if len(row) > 9: new_row['Exact Examples'] = row[9]

        writer.writerow(new_row)
        processed_count += 1

print(f"Fixed {processed_count} rows. Saved to {output_file}")
