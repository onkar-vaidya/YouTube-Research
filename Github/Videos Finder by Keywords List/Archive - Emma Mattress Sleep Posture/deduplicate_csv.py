import csv
import shutil

input_csv = 'sleep_content_opportunities.csv'
output_csv = 'sleep_content_opportunities.csv' # Overwrite

unique_links = set()
cleaned_rows = []

try:
    with open(input_csv, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames
        
        for row in reader:
            link = row.get('video_link', '').strip()
            
            if link and link not in unique_links:
                unique_links.add(link)
                # Re-rank based on new order
                row['rank'] = len(unique_links)
                cleaned_rows.append(row)
                
    # Write back to CSV
    with open(output_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        writer.writerows(cleaned_rows)
        
    print(f"✅ Deduplicated CSV. Kept {len(cleaned_rows)} unique videos.")

except Exception as e:
    print(f"Error deduplicating CSV: {e}")
