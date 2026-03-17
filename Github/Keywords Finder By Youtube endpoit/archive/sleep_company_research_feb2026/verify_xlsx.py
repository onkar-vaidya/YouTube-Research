
import pandas as pd

xlsx_file = "high_impact_sleep_company_keywords.xlsx"

print(f"📊 Loading {xlsx_file}...")
try:
    df = pd.read_excel(xlsx_file)
    print(f"✅ Loaded {len(df)} rows.")
    
    # Check for "Unknown" in Channel
    unknowns = df[df['Channel'].astype(str).str.contains("Unknown", case=False, na=False)]
    
    if len(unknowns) > 0:
        print(f"❌ Found {len(unknowns)} rows with 'Unknown' channel.")
        print(unknowns[['Video URL', 'Channel']].head())
    else:
        print("✅ No 'Unknown' channels found in the Excel file!")

except Exception as e:
    print(f"❌ Error reading Excel: {e}")
